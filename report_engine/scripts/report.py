"""Build the SunStripe-format Word report from the template .docx (styles, fonts, header/footer and table looks are cloned from it)."""
import copy, os, re, shutil, struct, zipfile, tempfile
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
WP = 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'
PKG = 'http://schemas.openxmlformats.org/package/2006/relationships'
ns = {'w': W, 'r': R, 'wp': WP, 'a': A}
q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'

# Template element indices (SunStripe V0 report template)
I_LOGO, I_TAG, I_RULE, I_TITLE, I_SUB, I_COVER_TBL = 0, 1, 2, 5, 6, 7
I_H1, I_DOCSUB, I_DOCTBL, I_REVHDR, I_REVTBL, I_APPHDR, I_APPTBL, I_PB = 15, 16, 17, 18, 19, 20, 21, 22
I_BODY, I_TOCHDR, I_TOC, I_LI_T, I_LI_F, I_BLANK = 24, 29, 30, 45, 59, 104
I_SUBH, I_KP, I_BUL, I_H2, I_TCAP, I_FIG, I_FCAP = 86, 87, 89, 98, 103, 110, 111
I_T1, I_T2, I_T7, I_T8, I_T9 = 105, 118, 148, 187, 195


class Builder:
    def __init__(self, template):
        self.tmp = tempfile.mkdtemp()
        with zipfile.ZipFile(template) as z: z.extractall(self.tmp)
        self.tree = etree.parse(f'{self.tmp}/word/document.xml'); self.body = self.tree.getroot().find('w:body', ns)
        self.T = list(self.body)
        self.rels = etree.parse(f'{self.tmp}/word/_rels/document.xml.rels'); self.img = 300; self.bm = 1000; self.toc = []

    # ---------------------------------------------------------- primitives
    @staticmethod
    def strip(el):
        for e in el.iter():
            for a in list(e.attrib):
                if a.endswith('}paraId') or a.endswith('}textId'): del e.attrib[a]
        return el

    def clone(self, i): return self.strip(copy.deepcopy(self.T[i]))

    @staticmethod
    def rpr(p):
        r = p.find('.//w:r/w:rPr', ns); return copy.deepcopy(r) if r is not None else etree.Element(q('rPr'))

    @staticmethod
    def run(rpr, text, bold=None):
        r = etree.Element(q('r')); rp = copy.deepcopy(rpr)
        if bold is not None:
            for t in ('b', 'bCs'):
                e = rp.find(f'w:{t}', ns)
                if bold and e is None:
                    f = rp.find('w:rFonts', ns); rp.insert((list(rp).index(f) + 1 if f is not None else 0) + (0 if t == 'b' else 1), etree.Element(q(t)))
                if not bold and e is not None: rp.remove(e)
        r.append(rp); t = etree.SubElement(r, q('t')); t.text = text; t.set(XS, 'preserve'); return r

    def setp(self, p, text, rpr=None, md=True):
        rpr = rpr if rpr is not None else self.rpr(p)
        for ch in list(p):
            if ch.tag != q('pPr'): p.remove(ch)
        for part in (re.split(r'(\*\*[^*]+\*\*)', str(text)) if md else [str(text)]):
            if not part: continue
            p.append(self.run(rpr, part[2:-2], True) if (md and part.startswith('**')) else self.run(rpr, part))
        return p

    def heading(self, i, text, lvl, pb=True):
        a = f'_Toc_ss{len(self.toc)}'; self.toc.append((text, lvl, a))
        p = self.clone(i); rp = self.rpr(p)
        for ch in list(p):
            if ch.tag != q('pPr'): p.remove(ch)
        bs = etree.SubElement(p, q('bookmarkStart')); bs.set(q('id'), str(self.bm)); bs.set(q('name'), a)
        be = etree.SubElement(p, q('bookmarkEnd')); be.set(q('id'), str(self.bm)); self.bm += 1
        p.append(self.run(rp, text))
        if lvl == 0 and pb: p.find('w:pPr', ns).insert(1, etree.Element(q('pageBreakBefore')))
        return p

    def H1(self, t, pb=True): return self.heading(I_H1, t, 0, pb)
    def H2(self, t): return self.heading(I_H2, t, 1)
    def P(self, t): return self.setp(self.clone(I_BODY + 75), t)       # justified body paragraph (template #99)
    def SUB(self, t): return self.setp(self.clone(I_SUBH), t)
    def BUL(self, t): return self.setp(self.clone(I_BUL), t)
    def LI(self, t, i): return self.setp(self.clone(i), t, md=False)

    def cap(self, i, label, sep, text):
        p = self.clone(i); runs = p.findall('w:r', ns); r1, r2, r3 = [copy.deepcopy(r.find('w:rPr', ns)) for r in runs[:3]]
        for ch in list(p):
            if ch.tag != q('pPr'): p.remove(ch)
        p.append(self.run(r1, label)); p.append(self.run(r2, sep)); p.append(self.run(r3, text)); return p

    def TCAP(self, n, t): return self.cap(I_TCAP, f'Table {n}', '.  ', t)
    def FCAP(self, n, t): return self.cap(I_FCAP, f'Figure {n}.', '  ', t)

    def FIG(self, path, width=6305550):
        rid = f'rIdSS{self.img}'; self.img += 1; name = f'ss{self.img}_{os.path.basename(path)}'
        shutil.copy(path, f'{self.tmp}/word/media/{name}')
        rel = etree.SubElement(self.rels.getroot(), f'{{{PKG}}}Relationship'); rel.set('Id', rid)
        rel.set('Type', 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/image'); rel.set('Target', f'media/{name}')
        w, h = struct.unpack('>II', open(path, 'rb').read(24)[16:24]); cy = int(width * h / w)
        p = self.clone(I_FIG)
        for e in p.iter(f'{{{WP}}}extent'): e.set('cx', str(width)); e.set('cy', str(cy))
        for e in p.iter(f'{{{A}}}ext'): e.set('cx', str(width)); e.set('cy', str(cy))
        for e in p.iter(f'{{{A}}}blip'): e.set(f'{{{R}}}embed', rid)
        d = p.find('.//wp:docPr', ns); d.set('id', str(self.img + 50)); d.set('name', name)
        return p

    # ---------------------------------------------------------- tables
    def cell(self, tc, text, width=None, jc='keep', bold=None):
        if width: tc.find('w:tcPr/w:tcW', ns).set(q('w'), str(width))
        ps = tc.findall('w:p', ns)
        for x in ps[1:]: tc.remove(x)
        p = ps[0]; ppr = p.find('w:pPr', ns)
        if jc != 'keep':
            j = ppr.find('w:jc', ns)
            if jc is None and j is not None: ppr.remove(j)
            elif jc:
                if j is None:
                    j = etree.Element(q('jc')); rp = ppr.find('w:rPr', ns); (rp.addprevious(j) if rp is not None else ppr.append(j))
                j.set(q('val'), jc)
        rp = self.rpr(p); self.setp(p, text, rp)
        if bold is not None:
            for r in p.findall('w:r', ns):
                x = r.find('w:rPr', ns)
                for t in ('b', 'bCs'):
                    e = x.find(f'w:{t}', ns)
                    if not bold and e is not None: x.remove(e)
                    if bold and e is None:
                        f = x.find('w:rFonts', ns); x.insert(list(x).index(f) + 1 if f is not None else 0, etree.Element(q(t)))
        return tc

    def TABLE(self, head, rows, widths, align=None, total=10080, bold_last=False):
        s = sum(widths); widths = [round(w * total / s) for w in widths]; widths[-1] += total - sum(widths)
        tpl = self.T[I_T9]; tbl = self.strip(copy.deepcopy(tpl))
        for tr in tbl.findall('w:tr', ns): tbl.remove(tr)
        grid = tbl.find('w:tblGrid', ns)
        for x in list(grid): grid.remove(x)
        for w in widths: etree.SubElement(grid, q('gridCol')).set(q('w'), str(w))
        tbl.find('w:tblPr/w:tblW', ns).set(q('w'), str(total))
        trs = tpl.findall('w:tr', ns); hc = trs[0].findall('w:tc', ns)[0]; b0 = trs[1].findall('w:tc', ns)[0]; b1 = trs[1].findall('w:tc', ns)[2]
        align = align or ['left'] * len(widths)

        def row(src, cells, header=False, br=False):
            tr = self.strip(copy.deepcopy(src))
            for tc in tr.findall('w:tc', ns): tr.remove(tc)
            for i, t in enumerate(cells):
                tc = self.strip(copy.deepcopy(hc if header else (b0 if i == 0 else b1)))
                self.cell(tc, t, widths[i], 'center' if header else (None if align[i] == 'left' else 'center'), True if (header or br or i == 0) else False)
                tr.append(tc)
            return tr
        tbl.append(row(trs[0], head, True))
        for k, r in enumerate(rows): tbl.append(row(trs[1], r, br=bold_last and k == len(rows) - 1))
        return tbl

    def regrid(self, i, rows, keep_header=1):
        """Re-populate a template table keeping its header row(s) and per-row formatting (first & last row templates)."""
        tbl = self.strip(copy.deepcopy(self.T[i])); trs = tbl.findall('w:tr', ns)
        first, last = trs[keep_header], trs[-1]
        for tr in trs[keep_header:]: tbl.remove(tr)
        for k, r in enumerate(rows):
            tr = self.strip(copy.deepcopy(last if k == len(rows) - 1 else first))
            for tc, t in zip(tr.findall('w:tc', ns), r): self.cell(tc, t)
            tbl.append(tr)
        return tbl

    def restyle(self, p, color=None, sz=None, after=None, before=None):
        for rp in p.iter(q('rPr')):
            if color:
                c = rp.find('w:color', ns)
                if c is None: c = etree.SubElement(rp, q('color'))
                c.set(q('val'), color)
            if sz:
                for t in ('sz', 'szCs'):
                    e = rp.find(f'w:{t}', ns)
                    if e is None: e = etree.SubElement(rp, q(t))
                    e.set(q('val'), str(sz))
        sp = p.find('w:pPr/w:spacing', ns)
        if sp is not None:
            if after is not None: sp.set(q('after'), str(after))
            if before is not None: sp.set(q('before'), str(before))
        return p

    # ---------------------------------------------------------- write
    def save(self, B, out, pages, title):
        T = self.T
        sdt = B[self.toc_slot]; sc = sdt.find('w:sdtContent', ns)
        tps = self.T[I_TOC].findall('.//w:sdtContent/w:p', ns); t1, t2 = tps[0], tps[7]
        for k, (text, lvl, anchor) in enumerate(self.toc):
            src = t1 if lvl == 0 else t2; p = self.strip(copy.deepcopy(src))
            for ch in list(p):
                if ch.tag != q('pPr'): p.remove(ch)
            tab = p.find('w:pPr/w:tabs/w:tab', ns); tab.set(q('pos'), '9752'); tab.set(q('leader'), 'dot')
            rp = copy.deepcopy(src.find('.//w:hyperlink/w:r/w:rPr', ns))
            if k == 0:
                for typ in ('begin', None, 'separate'):
                    r = etree.SubElement(p, q('r'))
                    if typ: etree.SubElement(r, q('fldChar')).set(q('fldCharType'), typ)
                    else:
                        it = etree.SubElement(r, q('instrText')); it.set(XS, 'preserve'); it.text = ' TOC \\h \\u \\z \\t "Heading 1,1,Heading 2,2" '
            hl = etree.SubElement(p, q('hyperlink')); hl.set(q('anchor'), anchor); hl.append(self.run(rp, text))
            r = etree.SubElement(hl, q('r')); r.append(copy.deepcopy(rp)); etree.SubElement(r, q('tab')); etree.SubElement(r, q('t')).text = str(pages.get(text, ''))
            if k == len(self.toc) - 1: etree.SubElement(etree.SubElement(p, q('r')), q('fldChar')).set(q('fldCharType'), 'end')
            sc.append(p)
        for el in list(self.body): self.body.remove(el)
        for el in B: self.body.append(el)
        self.body.append(self.final_sect)
        self.tree.write(f'{self.tmp}/word/document.xml', xml_declaration=True, encoding='UTF-8', standalone=True)
        used = set(re.findall(r'r:embed="([^"]+)"', open(f'{self.tmp}/word/document.xml').read()))
        rr = self.rels.getroot()
        for rel in list(rr):
            if rel.get('Type', '').endswith('/image') and rel.get('Id') not in used:
                tgt = rel.get('Target'); rr.remove(rel)
                if os.path.exists(f'{self.tmp}/word/{tgt}'): os.remove(f'{self.tmp}/word/{tgt}')
        self.rels.write(f'{self.tmp}/word/_rels/document.xml.rels', xml_declaration=True, encoding='UTF-8', standalone=True)
        cp = f'{self.tmp}/docProps/core.xml'; s = open(cp).read()
        s = re.sub(r'<dc:title>.*?</dc:title>', f'<dc:title>{title}</dc:title>', s) if '<dc:title>' in s else s
        open(cp, 'w').write(s)
        if os.path.exists(out): os.remove(out)
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(f'{self.tmp}/[Content_Types].xml', '[Content_Types].xml')
            for dp, dn, fn in os.walk(self.tmp):
                for f in fn:
                    full = os.path.join(dp, f); arc = os.path.relpath(full, self.tmp)
                    if arc != '[Content_Types].xml': z.write(full, arc)
        return [t[0] for t in self.toc]


def build(c, D, figs, sld_png, template, out, pages, datasheet_dir):
    bd = Builder(template); B = []; add = B.append; T = bd.T
    # cover
    add(bd.clone(I_LOGO)); add(bd.clone(I_TAG))
    rule = bd.clone(I_RULE)
    for b in rule.iter(q('bottom')): b.set(q('color'), 'FF0000'); b.set(q('sz'), '12')
    add(rule)
    add(bd.restyle(bd.FIG(figs['cover'], 6192520), after=320, before=280))
    add(bd.clone(I_TITLE))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), c.P['project_title_line'], md=False), after=60))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), D['cover_sub2'], md=False), color='6E6466', sz=20, after=300))
    add(kv(bd, I_COVER_TBL, D['cover']))
    add(bd.restyle(bd.setp(bd.clone(I_SUB), f'Rev {c.P["report_rev"]}  ·  {c.P["report_date"]}  ·  {c.P["classification"]}', md=False), color='6E6466', sz=18, after=0, before=360))
    # document control
    add(bd.H1('Document Control', pb=False)); add(bd.clone(I_DOCSUB)); add(kv(bd, I_DOCTBL, D['docctl'])); add(bd.clone(I_REVHDR))
    rev = bd.strip(copy.deepcopy(T[I_REVTBL])); cells = rev.findall('w:tr', ns)[1].findall('w:tc', ns)
    for tc, v in zip(cells, D['rev']): bd.cell(tc, v)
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
    bd.toc_slot = len(B); add(sdt)
    add(bd.H1('List of Tables')); add(bd.clone(I_BLANK))
    for t in D['tables']: add(bd.LI(t, I_LI_T))
    add(bd.clone(I_BLANK)); add(bd.H1('List of Figures', pb=False))
    for t in D['figs']: add(bd.LI(t, I_LI_F))
    # executive summary
    add(bd.H1('Executive Summary')); [add(bd.P(t)) for t in D['exec_intro']]
    add(bd.SUB('Key Project Parameters')); add(kv(bd, I_KP, D['keyparams']))
    add(bd.SUB('Summary of Findings')); [add(bd.BUL(t)) for t in D['findings']]
    add(bd.H1('Abbreviations & Definitions')); add(bd.TABLE(['Term', 'Definition'], ABBREV, [2000, 8080]))
    # 1
    add(bd.H1('1   Introduction'))
    add(bd.H2('1.1   Purpose & Scope')); [add(bd.P(t)) for t in D['s11']]
    add(bd.H2('1.2   Basis of Design & Technology Selection')); [add(bd.P(t)) for t in D['s12']]
    add(bd.H2('1.3   Project Overview')); add(bd.TCAP(1, 'Project information and site design conditions')); add(kv(bd, I_T1, D['table1'])); add(bd.P(D['s13_after']))
    add(bd.H2('1.4   System Description')); [add(bd.P(t)) for t in D['s14']]
    add(bd.FIG(figs['fig1'])); add(bd.FCAP(1, D['fig1_cap']))
    # 2
    add(bd.H1('2   Basis of Design & Methodology'))
    add(bd.H2('2.1   Design Assumptions')); add(bd.P(D['s21'])); add(bd.TCAP(2, 'Efficiency, loss, and auxiliary-consumption assumptions'))
    add(bd.regrid(I_T2, D['table2'])); add(bd.clone(I_BLANK)); [add(bd.P(t)) for t in D['s21_after']]
    add(bd.H2('2.2   Methodology')); [add(bd.P(t)) for t in D['s22']]
    add(bd.H2('2.3   Reference Standards')); [add(bd.P(t)) for t in D['s23']]
    # 3
    add(bd.H1(D['s3_title'])); [add(bd.P(t)) for t in D['s3']]
    add(bd.FIG(figs['fig2'], 5900000)); add(bd.FCAP(2, f'Single-line energy path from the battery units to the {c.poi_kv:g} kV Point of Interconnection.'))
    add(bd.H2('3.1   Battery Unit Ratings')); add(bd.TCAP(3, D['table3_title'])); add(bd.TABLE(['Specification', 'Value', 'Source / status'], D['table3'], [3200, 3900, 2980]))
    add(bd.H2('3.2   Converter / MV Equipment Ratings')); add(bd.TCAP(4, D['table4_title'])); add(bd.TABLE(['Specification', 'Value', 'Source / status'], D['table4'], [3200, 3900, 2980]))
    add(bd.H2('3.3   Enclosure, Environmental & Physical')); add(bd.TCAP(5, 'Enclosure, environmental and physical data'))
    add(bd.TABLE(D['table5_h'], D['table5'], [2600, 3740, 3740])); add(bd.clone(I_BLANK)); add(bd.P(D['s33_after']))
    add(bd.H2(D['s34_title'])); add(bd.P(D['s34'])); add(bd.TCAP(6, D['tables'][5].split('. ', 1)[1]))
    add(bd.TABLE(['Item', 'Battery / design value', 'Equipment value', 'Assessment'], D['table6'], [2300, 2600, 2100, 3080])); add(bd.clone(I_BLANK)); add(bd.P(D['s34_after']))
    # 4
    add(bd.H1('4   BESS Sizing & Degradation Analysis'))
    add(bd.H2('4.1   Battery Degradation Profile')); add(bd.P(D['s41'])); add(bd.TCAP(7, 'Annual state-of-health and usable-energy-at-POI schedule')); add(bd.regrid(I_T7, D['t7']))
    add(bd.FIG(figs['fig3'])); add(bd.FCAP(3, D['fig3_cap']))
    add(bd.FIG(figs['fig4'])); add(bd.FCAP(4, D['fig4_cap']))
    add(bd.H2('4.2   Energy-Delivery Cascade')); [add(bd.P(t)) for t in D['s42']]
    add(bd.FIG(figs['fig5'], 5600000)); add(bd.FCAP(5, D['fig5_cap']))
    add(bd.clone(I_PB)); add(bd.TCAP(8, 'Battery energy flow and system-efficiency degradation schedule (MWh)')); add(bd.regrid(I_T8, D['t8']))
    add(bd.clone(I_BLANK)); [add(bd.P(t)) for t in D['s42_after']]
    # 5
    add(bd.H1('5   Power Conversion & Interconnection')); add(bd.P(D['s5'])); add(bd.TCAP(9, 'System power ratings and interconnection requirements'))
    add(bd.TABLE(['Description', 'Unit', 'Value'], D['table9'], [5600, 1300, 3180], align=['left', 'c', 'c'])); add(bd.clone(I_BLANK)); [add(bd.P(t)) for t in D['s5_after']]
    # 6
    add(bd.H1('6   System Configuration'))
    add(bd.H2('6.1   Modular Component Overview')); [add(bd.P(t)) for t in D['s61']]; add(bd.TCAP(10, 'Modular system architecture'))
    add(bd.TABLE(['Component', 'Quantity / Rating'], D['table10'], [3600, 6480]))
    add(bd.H2('6.2   Block Configuration')); add(bd.P(D['s62'])); add(bd.TCAP(11, 'BESS block configuration and component quantities'))
    add(bd.TABLE(['Item', 'Per block', f'Plant total ({c.n_blocks} blocks)'], D['table11'], [4400, 2840, 2840], align=['left', 'c', 'c'], bold_last=True))
    add(bd.H2('6.3   MV Collection & Interconnection')); [add(bd.P(t)) for t in D['s63']]; add(bd.TCAP(12, D['tables'][11].split('. ', 1)[1]))
    add(bd.TABLE(['Feeder / cable', 'Section', 'Blocks downstream', 'S (MVA)', f'I at {c.kv:g} kV (A)'], D['table12'], [1700, 3000, 1800, 1500, 1880], align=['left', 'c', 'c', 'c', 'c']))
    add(bd.clone(I_BLANK)); add(bd.P(D['s63_after']))
    add(bd.H2('6.4   Control, Communication & Auxiliary Systems')); [add(bd.BUL(t)) for t in D['s64']]
    add(bd.H2('6.5   Single-Line Diagram')); add(bd.P(D['s65']))
    fs = T[-1]
    s1 = bd.strip(copy.deepcopy(fs)); p1 = etree.Element(q('p')); etree.SubElement(p1, q('pPr')).append(s1); add(p1)
    add(bd.FIG(sld_png, 6950000)); add(bd.FCAP(6, D['fig6_cap']))
    s2 = bd.strip(copy.deepcopy(fs))
    for e in list(s2):
        if e.tag in (q('titlePg'), q('pgNumType')) or (e.tag in (q('headerReference'), q('footerReference')) and e.get(q('type')) == 'first'): s2.remove(e)
    pg = s2.find('w:pgSz', ns); pg.set(q('w'), '16838'); pg.set(q('h'), '11906'); pg.set(q('orient'), 'landscape')
    m = s2.find('w:pgMar', ns); [m.set(q(k), v) for k, v in (('top', '1077'), ('bottom', '1077'), ('left', '1440'), ('right', '1440'))]
    p2 = etree.Element(q('p')); etree.SubElement(p2, q('pPr')).append(s2); add(p2)
    # 7, 8, appendices
    add(bd.H1('7   Compliance with Standards', pb=False)); add(bd.P(D['s7'])); add(bd.TCAP(13, 'Applicable standards and compliance status'))
    add(bd.TABLE(['Standard / Code', 'Scope', 'Status'], D['table13'], [2000, 3500, 4580]))
    add(bd.H1('8   Conclusions & Recommendations')); [add(bd.P(t)) for t in D['s8']]
    add(bd.SUB('Recommendations')); [add(bd.BUL(t)) for t in D['s8_rec']]
    add(bd.H1(D['appA_title']))
    img = c.bat.get('datasheet_image')
    ip = os.path.join(datasheet_dir, str(img)) if img else ''
    if ip and os.path.exists(ip): add(bd.FIG(ip, 5200000))
    else: [add(bd.P(t)) for t in D['appA']]
    add(bd.H1(D['appB_title']))
    ipb = os.path.join(datasheet_dir, str(D.get('appB_image') or '')) if D.get('appB_image') else ''
    if ipb and os.path.exists(ipb): add(bd.FIG(ipb, 5600000))
    else: [add(bd.P(t)) for t in D['appB']]
    add(bd.H1('Appendix C   SLD Hold Points')); add(bd.P(D['appC_intro']))
    add(bd.TABLE(['Hold', 'Item', 'Required input / responsible'], D['appC'], [900, 3700, 5480]))
    fin = bd.strip(copy.deepcopy(fs))
    for e in list(fin):
        if e.tag in (q('titlePg'), q('pgNumType')) or (e.tag in (q('headerReference'), q('footerReference')) and e.get(q('type')) == 'first'): fin.remove(e)
    bd.final_sect = fin
    return bd.save(B, out, pages, f'Preliminary BESS Sizing Report — {c.P["project_name"]} (Rev {c.P["report_rev"]})')


def kv(bd, i, rows):
    tbl = bd.strip(copy.deepcopy(bd.T[i])); trs = tbl.findall('w:tr', ns); tpl = trs[1]
    for tr in trs[1:]: tbl.remove(tr)
    for k, v in rows:
        tr = bd.strip(copy.deepcopy(tpl)); tcs = tr.findall('w:tc', ns)
        bd.cell(tcs[0], k); bd.cell(tcs[1], v); tbl.append(tr)
    return tbl


ABBREV = [['AC / DC', 'Alternating Current / Direct Current'], ['BESS', 'Battery Energy Storage System'], ['BIC', 'Battery Interface Cabinet (DC collection)'],
          ['BMS', 'Battery Management System'], ['BoL / EoL', 'Beginning of Life / End of Life'], ['BoP', 'Balance of Plant'], ['DoD', 'Depth of Discharge'],
          ['EMS', 'Energy Management System'], ['GSU', 'Generator Step-Up (transformer)'], ['HV / MV / LV', 'High / Medium / Low Voltage'], ['LFP', 'Lithium Iron Phosphate'],
          ['N.O.', 'Normally Open'], ['OEM', 'Original Equipment Manufacturer'], ['PCS', 'Power Conversion System'], ['POI', 'Point of Interconnection'],
          ['PF', 'Power Factor'], ['PPC', 'Power Plant Controller'], ['RMU', 'Ring Main Unit (MV switchgear)'], ['RTE', 'Round-Trip Efficiency'],
          ['SCADA', 'Supervisory Control and Data Acquisition'], ['SLD', 'Single-Line Diagram'], ['SOH / SOE', 'State of Health / State of Energy'],
          ['TBC', 'To Be Confirmed'], ['THD', 'Total Harmonic Distortion'], ['WTG', 'Wind Turbine Generator']]
