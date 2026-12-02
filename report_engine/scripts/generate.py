"""Generate the SunStripe BESS sizing report + SLD package from the input workbook.

Usage:  python generate.py INPUT.xlsx OUTPUT_DIR [--no-pdf]
Outputs: <Project>_BESS_Sizing_Report_Rev<r>.docx/.pdf, <SLD no>_R<r>.pdf/.svg/.dxf, <SLD no>_R<r>_Schedules.xlsx, run_summary.txt
"""
import json, os, re, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ASSETS = os.path.join(os.path.dirname(HERE), 'assets')
import calc, figures, sld_package, texts, report


def extract_fonts(template, dest):
    """De-obfuscate the fonts embedded in the template so charts use the report font."""
    os.makedirs(dest, exist_ok=True)
    with zipfile.ZipFile(template) as z:
        if 'word/fontTable.xml' not in z.namelist(): return
        ft = z.read('word/fontTable.xml').decode('utf8'); rels = z.read('word/_rels/fontTable.xml.rels').decode('utf8') if 'word/_rels/fontTable.xml.rels' in z.namelist() else ''
        rmap = {}
        for m in re.finditer(r'<Relationship [^>]*>', rels):
            i = re.search(r'Id="([^"]+)"', m.group(0)); t = re.search(r'Target="([^"]+)"', m.group(0))
            if i and t: rmap[i.group(1)] = t.group(1)
        for name, body in re.findall(r'<w:font w:name="([^"]+)">(.*?)</w:font>', ft, re.S):
            for kind, rid, key in re.findall(r'<w:embed(\w+) r:id="([^"]+)" w:fontKey="\{([^}]+)\}"', body):
                if rid not in rmap: continue
                data = bytearray(z.read('word/' + rmap[rid])); kb = bytes.fromhex(key.replace('-', ''))[::-1]
                for i in range(32): data[i] ^= kb[i % 16]
                open(os.path.join(dest, f'{name.replace(" ", "")}-{kind}.ttf'), 'wb').write(data)


def soffice_pdf(docx, outdir):
    exe = shutil.which('soffice') or shutil.which('libreoffice')
    helper = '/mnt/skills/public/docx/scripts/office/soffice.py'
    if os.path.exists(helper): cmd = [sys.executable, helper, '--headless', '--convert-to', 'pdf', '--outdir', outdir, docx]
    elif exe: cmd = [exe, '--headless', '--convert-to', 'pdf', '--outdir', outdir, docx]
    else: return None
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(docx))[0] + '.pdf')
    return pdf if os.path.exists(pdf) else None


def page_numbers(pdf, toc):
    if not shutil.which('pdfinfo'):
        return {}
    n = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout).group(1))
    pages = [subprocess.run(['pdftotext', '-layout', '-f', str(i), '-l', str(i), pdf, '-'], capture_output=True, text=True).stdout for i in range(1, n + 1)]
    tp = next((i for i, t in enumerate(pages) if re.search(r'^\s*Contents\s*$', t, re.M)), 3)
    out = {}
    for t in toc:
        key = re.sub(r'\s+', ' ', t).strip()
        for i, pg in enumerate(pages):
            if i <= tp and key not in ('Document Control', 'Disclaimer & Limitations'): continue
            lines = [re.sub(r'\s+', ' ', l).strip() for l in pg.splitlines()]
            if key in lines or any(l.startswith(key) and len(l) < len(key) + 6 for l in lines): out[t] = i + 1; break
    return out


def main(inp, outdir, make_pdf=True):
    os.makedirs(outdir, exist_ok=True)
    c = calc.Config(inp)
    template = os.path.join(ASSETS, 'SunStripe_Report_Template.docx')
    work = tempfile.mkdtemp()
    extract_fonts(template, os.path.join(work, 'fonts'))
    figs = figures.make_all(c, work, os.path.join(work, 'fonts'))
    stem = f'{c.P["sld_number"]}_R{c.P["sld_rev"]}'
    sld_pdf = sld_package.build(c, outdir, stem)
    sld_png = os.path.join(work, 'sld.png')
    if sld_pdf and shutil.which('pdftoppm'):
        subprocess.run(['pdftoppm', '-r', '200', '-png', '-f', '1', '-l', '1', '-singlefile', sld_pdf, os.path.join(work, 'sld')], check=True)
    elif shutil.which('rsvg-convert'):
        subprocess.run(['rsvg-convert', '-z', '2.2', '-b', 'white', '-o', sld_png, os.path.join(outdir, f'{stem}_Sheet1.svg')], check=True)
    else:  # pure-Python fallback rendered by sld_package (no system tools needed)
        shutil.move(os.path.join(outdir, f'_{stem}_sld.png'), sld_png)
    for f in os.listdir(outdir):
        if f.startswith('_') and f.endswith('_sld.png'):
            os.remove(os.path.join(outdir, f))
    D = texts.texts(c)
    name = re.sub(r'[^A-Za-z0-9]+', '_', c.P['project_name']).strip('_')
    docx = os.path.join(outdir, f'SunStripe_{name}_Sizing_Report_Rev{c.P["report_rev"]}.docx')
    toc = report.build(c, D, figs, sld_png, template, docx, {}, os.path.join(ASSETS, 'datasheets'))
    pdf = None
    if make_pdf:
        pdf = soffice_pdf(docx, work)
        if pdf:
            pages = page_numbers(pdf, toc)
            report.build(c, D, figs, sld_png, template, docx, pages, os.path.join(ASSETS, 'datasheets'))
            pdf = soffice_pdf(docx, work)
            if pdf: shutil.copy(pdf, os.path.join(outdir, os.path.basename(pdf)))
    summ = [f'Project: {c.P["project_name"]}', f'Architecture: {c.arch}  ({c.n_blocks} blocks × {c.upb} units, {c.n_feeders} feeder(s))',
            f'Installed: {c.e_total:,.2f} MWh / {c.s_total:,.2f} MVA', f'POI: {c.poi_mw:g} MW / {c.poi_mwh:g} MWh at {c.poi_kv:g} kV',
            f'Year {c.bol["year"]} net POI (with margin): {c.bol["netm"]:.2f} MWh', f'Year {c.life} net POI (with margin): {c.eol["netm"]:.2f} MWh  -> {"MEETS" if c.meets else "DOES NOT MEET"} requirement',
            'Warnings:'] + ([f'  - {w}' for w in c.warn] or ['  none'])
    open(os.path.join(outdir, 'run_summary.txt'), 'w').write('\n'.join(summ) + '\n')
    print('\n'.join(summ)); print('Report:', docx)
    return docx


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0], a[1] if len(a) > 1 else 'output', '--no-pdf' not in sys.argv)
