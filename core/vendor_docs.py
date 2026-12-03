"""Read vendor documents (PDF / DOCX / TXT) by text search — no AI.

Each document type has a list of fields; each field is found with regular expressions on the page text.
Values that are not found are returned blank so the user can type them in. Scanned (image-only) PDFs have no
text layer and cannot be read.
"""
import io
import re
import zipfile

TYPES = ['Battery', 'PCS', 'MV transformer', 'Other']

NUM = r'(\d{1,3}(?:[,\s]\d{3})+|\d+(?:\.\d+)?)'
RANGE = NUM + r'\s*(?:-|–|—|~|to)\s*' + NUM

CERTS = [r'UL\s*9540A', r'UL\s*9540(?!A)', r'UL\s*1973', r'UL\s*1741(?:\s*S[AB])?', r'IEC\s*62619', r'IEC\s*62933[-\d]*', r'IEC\s*62477[-\d]*',
         r'IEC\s*62109[-\d]*', r'IEC\s*61000[-\d]*', r'IEC\s*60076[-\d]*', r'IEEE\s*1547(?:\.1)?', r'IEEE\s*2800', r'IEEE\s*C57[.\d]*', r'UN\s*38\.3',
         r'NFPA\s*855', r'NFPA\s*68', r'NFPA\s*69', r'CSA\s*C22\.2', r'CE\b', r'GB/T\s*36276']


def _n(s):
    return float(str(s).replace(',', '').replace(' ', ''))


def _fmt(v):
    return f'{v:,.0f}' if abs(v) >= 100 else f'{v:g}'


def _energy(t):
    m = re.search(r'(?:rated|nominal|usable|total)?\s*(?:energy|capacity)[^\n\d]{0,40}?' + NUM + r'\s*(MWh|kWh)', t, re.I)
    if not m:
        m = re.search(NUM + r'\s*(MWh|kWh)', t)
    if not m: return None
    v = _n(m.group(1)); u = m.group(2)
    kwh = v * 1000 if u.lower() == 'mwh' else v
    return f'{_fmt(kwh)} kWh' if kwh >= 50 else None


def _kva(t, words=r'(?:rated|nominal|max(?:imum)?|continuous)?\s*(?:ac\s*)?(?:output\s*)?(?:power|capacity|rating)'):
    m = re.search(words + r'[^\n\d]{0,40}?' + NUM + r'\s*(MVA|kVA|MW|kW)\b', t, re.I)
    if not m:
        m = re.search(NUM + r'\s*(MVA|kVA)\b', t)
    if not m: return None
    v = _n(m.group(1)); u = m.group(2)
    return f'{_fmt(v * 1000 if u.upper().startswith("M") else v)} {"kVA" if "VA" in u.upper() else "kW"}'


def _vrange(t, ctx=r'dc'):
    m = re.search(ctx + r'[^\n]{0,60}?' + RANGE + r'\s*V\b', t, re.I)
    return f'{_fmt(_n(m.group(1)))} – {_fmt(_n(m.group(2)))} V' if m else None


def _pct(t, ctx):
    m = re.search(ctx + r'[^\n\d]{0,40}?' + NUM + r'\s*%', t, re.I)
    return f'{_n(m.group(1)):g} %' if m else None


def _temp(t):
    m = re.search(r'(?:operating|ambient)[^\n]{0,40}?(-?\d+)\s*(?:°?C)?\s*(?:-|–|~|to)\s*\+?(\d+)\s*°?\s*C', t, re.I)
    return f'{m.group(1)} °C to {m.group(2)} °C' if m else None


def _ip(t):
    m = re.search(r'\bIP\s?(\d{2})\b', t); return f'IP{m.group(1)}' if m else None


def _dims(t):
    m = re.search(NUM + r'\s*[x×*]\s*' + NUM + r'\s*[x×*]\s*' + NUM + r'\s*(mm|m)\b', t, re.I)
    return f'{m.group(1)} × {m.group(2)} × {m.group(3)} {m.group(4)}' if m else None


def _weight(t):
    m = re.search(r'weight[^\n\d]{0,30}?' + NUM + r'\s*(kg|t|tons?|lbs?)\b', t, re.I)
    return f'{m.group(1)} {m.group(2)}' if m else None


def _certs(t):
    out = []
    for p in CERTS:
        for m in re.finditer(p, t):
            v = re.sub(r'\s+', ' ', m.group(0)).strip()
            if v not in out: out.append(v)
    return ', '.join(out) or None


def _re(p, flags=re.I, grp=0, fmt=None):
    def f(t):
        m = re.search(p, t, flags)
        if not m: return None
        v = m.group(grp).strip()
        return fmt(v) if fmt else v
    return f


FIELDS = {
    'Battery': [
        ('Container energy', _energy),
        ('Cell chemistry', _re(r'\b(LFP|LiFePO4|lithium iron phosphate|NMC|NCA|sodium[- ]ion)\b', fmt=lambda v: 'LFP' if 'phos' in v.lower() or 'fepo' in v.lower() else v.upper())),
        ('Cell capacity', _re(NUM + r'\s*Ah\b', fmt=lambda v: v)),
        ('DC voltage range', lambda t: _vrange(t, r'(?:dc|voltage|operating)')),
        ('Rated power', lambda t: _kva(t, r'(?:rated|nominal|max(?:imum)?)\s*(?:dc\s*)?(?:charge/discharge\s*)?power')),
        ('Cooling', _re(r'\b(liquid[- ]cool(?:ed|ing)|air[- ]cool(?:ed|ing)|forced air)\b')),
        ('Enclosure / IP rating', _ip),
        ('Operating temperature', _temp),
        ('Dimensions', _dims),
        ('Weight', _weight),
        ('Auxiliary consumption', lambda t: (lambda m: f'{m.group(1)} {m.group(2)}' if m else None)(re.search(r'aux(?:iliary)?[^\n\d]{0,40}?' + NUM + r'\s*(kW|kWh/day|kWh)', t, re.I))),
        ('Certifications', _certs)],
    'PCS': [
        ('Rated power', _kva),
        ('AC voltage', _re(r'(?:ac|grid|output)[^\n]{0,40}?(\d{3,4})\s*V(?:ac)?\b', grp=1, fmt=lambda v: f'{v} V')),
        ('DC voltage range', _vrange),
        ('Max DC current', _re(r'(?:max(?:imum)?\.?\s*)?dc\s*(?:input\s*)?current[^\n\d]{0,20}?' + NUM + r'\s*A\b', grp=1, fmt=lambda v: f'{v} A')),
        ('Max efficiency', lambda t: _pct(t, r'max(?:imum)?\.?\s*efficiency')),
        ('Frequency', _re(r'\b(50\s*/\s*60|50|60)\s*Hz\b', fmt=lambda v: v.replace(' ', ''))),
        ('Power factor range', _re(r'(?:power factor|pf)[^\n]{0,30}?((?:0\.\d+|1)\s*(?:leading|lagging|ind\.?|cap\.?)?\s*(?:-|–|~|to)\s*(?:0\.\d+|1)\s*(?:leading|lagging|ind\.?|cap\.?)?)', grp=1)),
        ('Enclosure / IP rating', _ip),
        ('Operating temperature', _temp),
        ('Certifications', _certs)],
    'MV transformer': [
        ('Rated power', _kva),
        ('Voltage ratio', _re(r'(\d{1,3}(?:\.\d+)?\s*kV\s*/\s*\d{3,4}(?:\.\d+)?\s*V|\d{1,3}(?:\.\d+)?\s*/\s*0?\.\d+\s*kV)')),
        ('Vector group', _re(r'\b(D[yY]n?\d{1,2}|Y[NnDd]?y?n?d?\d{1,2})\b', flags=0)),
        ('Impedance', lambda t: _pct(t, r'(?:impedance|uk|z\s*%)')),
        ('Cooling', _re(r'\b(ONAN|ONAF|KNAN|KNAF|AN|AF)\b', flags=0)),
        ('No-load / load losses', _re(r'(?:no[- ]load)\s*loss(?:es)?[^\n\d]{0,20}?' + NUM + r'\s*kW', grp=0)),
        ('Standard', _re(r'(IEC\s*60076[-\d]*|IEEE\s*C57[.\d]*)', flags=0))],
    'Other': [('Certifications', _certs)],
}


def read_text(name, data):
    """Return [(page_no, text)]."""
    n = name.lower()
    if n.endswith('.pdf'):
        try:
            from pypdf import PdfReader
        except ImportError:
            raise RuntimeError('pypdf is not installed — add "pypdf" to requirements.txt')
        rd = PdfReader(io.BytesIO(data))
        return [(i + 1, (p.extract_text() or '')) for i, p in enumerate(rd.pages)]
    if n.endswith('.docx'):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read('word/document.xml').decode('utf8', 'ignore')
        xml = re.sub(r'</w:p>', '\n', xml); xml = re.sub(r'<w:tab/>', ' ', xml)
        return [(1, re.sub(r'<[^>]+>', '', xml))]
    return [(1, data.decode('utf8', 'ignore'))]


def extract(name, data, kind):
    """Return dict(name, type, pages, chars, fields=[{label, value, page}], note)."""
    pages = read_text(name, data)
    chars = sum(len(t.strip()) for _, t in pages)
    fields = []
    for label, fn in FIELDS.get(kind, FIELDS['Other']):
        val, pg = None, None
        for p, t in pages:
            t2 = t.replace('–', '–')
            try:
                v = fn(t2)
            except Exception:
                v = None
            if v:
                val, pg = v, p; break
        fields.append({'label': label, 'value': val or '', 'page': pg})
    note = '' if chars > 40 else 'No text found — the file may be a scanned image. Enter the values manually.'
    return {'name': name, 'type': kind, 'pages': len(pages), 'chars': chars, 'fields': fields, 'note': note}


def guess_type(name, text=''):
    n = (name + ' ' + text[:3000]).lower().replace('_', ' ').replace('-', ' ')
    if re.search(r'transformer|\btx\b|mvtx|mv skid', n) and not re.search(r'\bpcs\b|inverter', n): return 'MV transformer'
    if re.search(r'\bpcs\b|inverter|power conversion|converter', n): return 'PCS'
    if re.search(r'battery|bess|\bcell|lfp|container|kwh|storage', n): return 'Battery'
    return 'Other'
