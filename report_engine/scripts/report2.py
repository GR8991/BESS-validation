"""Report v2 — same SunStripe template (styles, cover, header/footer, tables), new section plan:

Exec summary · Abbreviations · 1 Introduction · 2 Basis & methodology · [3 Technology basis — only with vendor documents]
· 4 Sizing & degradation · [5 Power conversion — only with a PCS document] · 6 System configuration (6.1–6.3)
· 7 Compliance · 8 Conclusion · Appendix A.  Removed: 6.4, 6.5 SLD, Recommendations, Appendix C.
"""
import copy
import re

from lxml import etree

import report as R
from report import (I_APPHDR, I_APPTBL, I_BLANK, I_COVER_TBL, I_DOCSUB, I_DOCTBL, I_H1, I_KP, I_LI_F, I_LI_T, I_LOGO, I_PB, I_REVHDR,
                    I_REVTBL, I_RULE, I_SUB, I_T1, I_T7, I_T8, I_TAG, I_TITLE, I_TOC, I_TOCHDR, Builder, kv, ns, q)
from texts2 import abbreviations

HL, HL0 = 'FFE3DB', 'E8EEF9'


def shade_row(bd, tr, fill, bold=True):
    for tc in tr.findall('w:tc', ns):
        pr = tc.find('w:tcPr', ns)
        if pr is None:
            pr = etree.SubElement(tc, q('tcPr')); tc.insert(0, pr)
        old = pr.find('w:shd', ns)
        if old is not None: pr.remove(old)
        shd = etree.Element(q('shd')); shd.set(q('val'), 'clear'); shd.set(q('color'), 'auto'); shd.set(q('fill'), fill)
        after = None
        for tag in ('tcBorders', 'vMerge', 'gridSpan', 'tcW'):
            after = pr.find(f'w:{tag}', ns)
            if after is not None: break
        (after.addnext(shd) if after is not None else pr.insert(0, shd))
        if bold:
            for rp in tc.iter(q('rPr')):
                if rp.find('w:b', ns) is None:
                    f = rp.find('w:rFonts', ns); rp.insert(list(rp).index(f) + 1 if f is not None else 0, etree.Element(q('b')))


def fill(bd, tbl, rows, keep_header=1):
    """Like Builder.regrid but every data row uses the first data-row style (highlighting is added by shade_row)."""
    trs = tbl.findall('w:tr', ns); first = trs[keep_header]
    for tr in trs[keep_header:]: tbl.remove(tr)
    for r in rows:
        tr = bd.strip(copy.deepcopy(first))
        for tc, t in zip(tr.findall('w:tc', ns), r): bd.cell(tc, t)
        tbl.append(tr)
    return tbl


def drop_col(tbl, idx):
    grid = tbl.find('w:tblGrid', ns); cols = grid.findall('w:gridCol', ns)
    wdel = int(cols[idx].get(q('w'))); grid.remove(cols[idx]); rest = grid.findall('w:gridCol', ns)
    tot = sum(int(c.get(q('w'))) for c in rest); new = []
    for c in rest:
        w = int(c.get(q('w'))); w2 = w + round(wdel * w / tot); c.set(q('w'), str(w2)); new.append(w2)
    for tr in tbl.findall('w:tr', ns):
        tcs = tr.findall('w:tc', ns)
        if len(tcs) > idx: tr.remove(tcs[idx])
        for tc, w in zip(tr.findall('w:tc', ns), new):
            tw = tc.find('w:tcPr/w:tcW', ns)
            if tw is not None: tw.set(q('w'), str(w))
    return tbl


class Doc:
    """Numbering + placeholder handling on top of report.Builder."""
    def __init__(self, bd, nums=None):
        self.bd, self.B = bd, []
        self.t = 0; self.f = 0; self.tables, self.figs = [], []
        self.nums = nums or {}; self.seen = {}

    def add(self, el): self.B.append(el); return el
    def fmt(self, t):
        return re.sub(r'\{(\w+)\}', lambda m: str(self.nums.get(m.group(1), '?')), t)
    def P(self, t): return self.add(self.bd.P(self.fmt(t)))
    def BUL(self, t): return self.add(self.bd.BUL(self.fmt(t)))

    def TCAP(self, key, text):
        self.t += 1; self.seen[key] = self.t; self.tables.append(f'Table {self.t}.  {text}')
        return self.add(self.bd.TCAP(self.t, text))

    def FIG(self, key, path, cap, width=6305550):
        self.f += 1; self.seen[key] = self.f; self.figs.append(f'Figure {self.f}.  {cap}')
        self.add(self.bd.FIG(path, width)); return self.add(self.bd.FCAP(self.f, cap))


def body(d, sp, D, figs):
    """Everything after the front matter. Returns the section numbers used."""
    bd = d.bd; add = d.add
    has3 = bool(D['t_bat'] or D['t_tx'] or D['t_other']); has5 = bool(D['t_pcs'])
    secs = ['intro', 'basis'] + (['tech'] if has3 else []) + ['sizing'] + (['pcs'] if has5 else []) + ['config', 'std', 'concl']
    S = {k: i + 1 for i, k in enumerate(secs)}
    d.nums.update({'S7': S['std']})
    H1 = lambda key, title: add(bd.H1(f"{S[key]}   {title}"))
    H2 = lambda key, k, title: add(bd.H2(f"{S[key]}.{k}   {title}"))
    life = int(sp['project']['years'])
    # executive summary
    add(bd.H1('Executive Summary')); [d.P(t) for t in D['exec']]
    add(bd.SUB('Key Project Parameters')); add(kv(bd, I_KP, D['keyparams']))
    add(bd.SUB('Summary of Findings')); [d.BUL(t) for t in D['findings']]
    add(bd.H1('Abbreviations & Definitions')); add(bd.TABLE(['Term', 'Definition'], D['abbrev'], [2000, 8080]))
    # 1
    H1('intro', 'Introduction')
    H2('intro', 1, 'Purpose & Scope'); [d.P(t) for t in D['s11']]
    H2('intro', 2, 'Basis of Design & Technology Selection'); [d.P(t) for t in D['s12']]
    H2('intro', 3, 'Project Overview'); d.TCAP('T1', 'Project information and site design conditions'); add(kv(bd, I_T1, D['table1'])); d.P(D['s13_after'])
    H2('intro', 4, 'System Description'); [d.P(t) for t in D['s14']]
    d.FIG('F_arch', figs['arch'], D['fig1_cap'])
    # 2
    H1('basis', 'Basis of Design & Methodology')
    H2('basis', 1, 'Design Assumptions'); d.P(D['s21']); d.TCAP('T2', 'Efficiency, loss and auxiliary-consumption assumptions')
    add(bd.TABLE(['Parameter', 'Value', 'Note'], D['table2'], [3600, 3000, 3480], align=['left', 'c', 'left'])); add(bd.clone(I_BLANK)); [d.P(t) for t in D['s21_after']]
    H2('basis', 2, 'Methodology'); [d.P(t) for t in D['s22']]
    H2('basis', 3, 'Reference Standards'); [d.P(t) for t in D['s23']]
    # 3 (documents only)
    if has3:
        H1('tech', 'Technology Basis'); [d.P(t) for t in D['s3']]
        k = 1
        if D['t_bat']:
            H2('tech', k, 'Battery Ratings'); k += 1; d.TCAP('T_bat', 'Battery data from the vendor documents')
            add(bd.TABLE(['Specification', 'Value', 'Source'], D['t_bat'], [3200, 3700, 3180]))
        if D['t_tx']:
            H2('tech', k, 'MV Transformer Ratings'); k += 1; d.TCAP('T_tx', 'MV transformer data from the vendor documents')
            add(bd.TABLE(['Specification', 'Value', 'Source'], D['t_tx'], [3200, 3700, 3180]))
        if D['t_other']:
            H2('tech', k, 'Other Equipment Data'); d.TCAP('T_oth', 'Other data from the vendor documents')
            add(bd.TABLE(['Specification', 'Value', 'Source'], D['t_other'], [3200, 3700, 3180]))
    # 4
    H1('sizing', 'BESS Sizing & Degradation Analysis')
    H2('sizing', 1, 'Battery Degradation Profile'); d.P(D['s41'])
    d.TCAP('T7', 'Annual state-of-health and usable-energy-at-POI schedule')
    t7 = fill(bd, drop_col(bd.strip(copy.deepcopy(bd.T[I_T7])), 2), D['t7'])
    hdr = t7.findall('w:tr', ns)[0].findall('w:tc', ns)
    for tc, h in zip(hdr, ['Year', 'Vendor SOH (%)', 'Usable energy at POI excl. aux (MWh)', 'Usable energy at POI incl. aux (MWh)',
                           'Usable energy at POI after safety margin (MWh)']):
        bd.cell(tc, h)
    rows = t7.findall('w:tr', ns)[1:]
    for i in D['t7_hl']:
        shade_row(bd, rows[i], HL)
    add(t7); add(bd.restyle(bd.P(D['t7_note']), sz=16, after=120))
    d.FIG('F_soh', figs['soh'], D['figsoh_cap']); d.FIG('F_en', figs['energy'], D['figen_cap'])
    H2('sizing', 2, 'Energy-Delivery Cascade')
    d.nums.setdefault('F_flow', '?'); d.nums.setdefault('T8', '?')
    [d.P(t) for t in D['s42']]
    d.FIG('F_flow', figs['flow'], D['flow_cap'], 5600000)
    add(bd.clone(I_PB)); d.TCAP('T8', 'Battery-to-POI energy cascade per cycle (BirdsEye) (MWh)')
    t8 = fill(bd, bd.strip(copy.deepcopy(bd.T[I_T8])), D['t8']); r8 = t8.findall('w:tr', ns)[1:]
    for i in D['t7_hl']: shade_row(bd, r8[i], HL)
    add(t8); add(bd.clone(I_BLANK)); [d.P(t) for t in D['s42_after']]
    # 5 (PCS document only)
    if has5:
        H1('pcs', 'Power Conversion & Interconnection'); d.P(D['s5']); d.TCAP('T_pcs', 'PCS data from the vendor documents and plant loading')
        add(bd.TABLE(['Specification', 'Value', 'Source'], D['t_pcs'] + D['t9_calc'], [3600, 3000, 3480]))
    # 6
    H1('config', 'System Configuration')
    H2('config', 1, 'Modular Component Overview'); [d.P(t) for t in D['s61']]; d.TCAP('T10', 'Modular system architecture')
    add(bd.TABLE(['Level', 'Description', 'Rating', 'Per block', 'Plant total'], D['t10'], [2300, 3300, 1900, 1200, 1380], align=['left', 'left', 'c', 'c', 'c']))
    H2('config', 2, 'Block Configuration'); d.P(D['s62']); d.TCAP('T11', 'BESS block configuration and component quantities')
    add(bd.TABLE(['Block element', 'Value'], D['t11'], [3800, 6280], align=['left', 'c']))
    H2('config', 3, 'MV Collection & Interconnection'); [d.P(t) for t in D['s63']]
    d.TCAP('T12', 'MV feeder schedule')
    add(bd.TABLE(['Feeder', 'Blocks', 'Containers', 'MWh', 'MVA', 'Current (A)', 'Cable loading'], D['t12'], [1300, 1200, 1400, 1500, 1300, 1600, 1780],
                 align=['left'] + ['c'] * 6, bold_last=True))
    if D.get('t13'):
        add(bd.clone(I_BLANK)); d.TCAP('T13', 'BESS project substation (above the MV collector bus)')
        add(bd.TABLE(['Item', 'Preliminary design'], D['t13'], [2600, 7480]))
    # 7, 8, appendix
    H1('std', 'Compliance with Standards'); d.P(D['s7']); d.TCAP('T_std', 'Applicable standards and compliance status')
    add(bd.TABLE(['Standard / Code', 'Scope', 'Status'], D['t_std'], [2200, 3700, 4180]))
    H1('concl', 'Conclusion'); [d.P(t) for t in D['s8']]
    add(bd.H1('Appendix A   Equipment Datasheets')); d.P(D['appA_text'])
    if D['appA']:
        add(bd.TABLE(['Document', 'Type'], D['appA'], [6500, 3580]))
    return S


def build(sp, D, figs, template, out, pages, nums=None):
    bd = Builder(template); T = bd.T
    d = Doc(bd, dict(nums or {}))
    add = d.add; P = sp['project']; doc = sp['doc']
    # cover
    add(bd.clone(I_LOGO)); add(bd.clone(I_TAG))
    rule = bd.clone(I_RULE)
    for b in rule.iter(q('bottom')): b.set(q('color'), 'FF0000'); b.set(q('sz'), '12')
    add(rule)
    add(bd.restyle(bd.FIG(figs['cover'], 6192520), after=320, before=280))
    add(bd.clone(I_TITLE))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), D['title_line'], md=False), after=60))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), D['cover_sub2'], md=False), color='6E6466', sz=20, after=300))
    add(kv(bd, I_COVER_TBL, D['cover']))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), D['rev_line'], md=False), color='6E6466', sz=18, after=0, before=360))
    # document control
    add(bd.H1('Document Control', pb=False)); add(bd.clone(I_DOCSUB)); add(kv(bd, I_DOCTBL, D['docctl'])); add(bd.clone(I_REVHDR))
    rev = bd.strip(copy.deepcopy(T[I_REVTBL])); trs = rev.findall('w:tr', ns); tpl = trs[1]
    for tr in trs[1:]: rev.remove(tr)
    for rv in D['revs']:
        tr = bd.strip(copy.deepcopy(tpl)); cells = tr.findall('w:tc', ns)
        vals = [rv[0], rv[1], rv[2], rv[3], rv[5] if len(rv) > 5 and rv[5] else (rv[4] if len(rv) > 4 else '')]
        if len(cells) >= 6: vals = rv[:6]
        for tc, v in zip(cells, vals): bd.cell(tc, v or '')
        rev.append(tr)
    add(rev); add(bd.clone(I_APPHDR))
    app = bd.strip(copy.deepcopy(T[I_APPTBL]))
    for tr, name in zip(app.findall('w:tr', ns)[1:], D['approvals']): bd.cell(tr.findall('w:tc', ns)[1], name)
    add(app)
    add(bd.H1('Disclaimer & Limitations'))
    for i in range(24, 28):
        p = bd.clone(i); txt = ''.join(p.itertext()).replace('independent engineering and technical advisor', 'engineering and technical advisor')
        add(bd.setp(p, txt, md=False))
    add(bd.clone(I_PB)); add(bd.clone(I_TOCHDR))
    sdt = bd.strip(copy.deepcopy(T[I_TOC])); sc = sdt.find('w:sdtContent', ns)
    for p in sc.findall('w:p', ns): sc.remove(p)
    bd.toc_slot = len(d.B); add(sdt)
    add(bd.H1('List of Tables')); add(bd.clone(I_BLANK))
    for t in D.get('_tables', []): add(bd.LI(t, I_LI_T))
    add(bd.clone(I_BLANK)); add(bd.H1('List of Figures', pb=False))
    for t in D.get('_figs', []): add(bd.LI(t, I_LI_F))
    body(d, sp, D, figs)
    fs = T[-1]
    fin = bd.strip(copy.deepcopy(fs))
    for e in list(fin):
        if e.tag in (q('titlePg'), q('pgNumType')) or (e.tag in (q('headerReference'), q('footerReference')) and e.get(q('type')) == 'first'): fin.remove(e)
    bd.final_sect = fin
    toc = bd.save(d.B, out, pages, f"Preliminary BESS Sizing Report — {P['name']} (Rev {doc['report_rev']})")
    return toc, d


def build_all(sp, D, figs, template, out, pages):
    """Dry run to learn table / figure numbers and captions, then the real build."""
    import os, tempfile
    tmp = os.path.join(tempfile.mkdtemp(), 'dry.docx')
    D['abbrev'] = abbreviations(' '.join(str(v) for v in _walk(D)))
    _, d0 = build(sp, D, figs, template, tmp, {})
    D['_tables'], D['_figs'] = d0.tables, d0.figs
    toc, d = build(sp, D, figs, template, out, pages, nums=d0.seen)
    return toc


def _walk(x):
    if isinstance(x, dict):
        for v in x.values(): yield from _walk(v)
    elif isinstance(x, (list, tuple)):
        for v in x: yield from _walk(v)
    else:
        yield x
