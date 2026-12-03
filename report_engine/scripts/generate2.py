"""Report Generator v2 — spec.json → Word/PDF report + 2-sheet SLD (PDF/SVG/DXF) + schedules.

Usage:  python generate2.py SPEC.json OUTPUT_DIR [--no-pdf]
"""
import json, os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ASSETS = os.path.join(os.path.dirname(HERE), 'assets')
import figures2, report2, sld2, texts2
from generate import extract_fonts, page_numbers, soffice_pdf


def schedules(sp, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    D = sp['design']; B, F, S = D['blocks'], D['feeders'], D['substation']
    wb = Workbook(); hdr = Font(bold=True, color='FFFFFF'); fill = PatternFill('solid', fgColor='FF0000')

    def sheet(ws, head, rows, widths):
        ws.append(head)
        for c in ws[1]: c.font = hdr; c.fill = fill
        for r in rows: ws.append(r)
        for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i)].width = w
    ws = wb.active; ws.title = 'Feeders'
    rows, b0 = [], 0
    for k, n in enumerate(F['loops']):
        bc = B['block_containers'][b0:b0 + n]
        rows.append([f'F{k + 1}', n, f"BLK-{b0 + 1:02d} … BLK-{b0 + n:02d}", sum(bc), round(sum(bc) * D['cont_mwh'], 3), n * D['tx_mva'],
                     round(n * F['i_block'], 1), round(n * F['i_block'] / F['ampacity'], 3), f"{F['cable']} {F['metal']}", F['breaker_a']]); b0 += n
    sheet(ws, ['Feeder', 'Blocks', 'Block IDs', 'Containers', 'MWh', 'MVA', 'Current A', 'Cable loading', 'Cable', 'Breaker A'], rows, [9, 8, 22, 11, 10, 8, 11, 13, 18, 10])
    ws = wb.create_sheet('Blocks')
    rows, b0 = [], 0
    for k, n in enumerate(F['loops']):
        for j in range(n):
            i = b0 + j
            rows.append([f'BLK-{i + 1:02d}', f'F{k + 1}', j + 1, B['block_containers'][i], round(B['block_containers'][i] * D['cont_mwh'], 3),
                         B['pcs_per_block'], D['pcs_mva'] * 1000, D['tx_mva'] * 1000, f"{D['mv_kv']:g}/{D['lv_kv']:g} kV"])
        b0 += n
    sheet(ws, ['Block', 'Feeder', 'Position from far end', 'Containers', 'MWh', 'PCS', 'PCS kVA', 'TX kVA', 'TX voltage'], rows, [10, 8, 20, 11, 10, 6, 9, 9, 14])
    ws = wb.create_sheet('Equipment')
    eq = [['Battery container', sp['equipment']['battery'], f"{D['cont_mwh']} MWh", B['n_cont_final']],
          ['PCS', f"{D['pcs_mva'] * 1000:,.0f} kVA", '', B['n_pcs']], ['MV transformer', f"{D['tx_mva'] * 1000:,.0f} kVA", f"{D['mv_kv']:g}/{D['lv_kv']:g} kV", B['n_blocks']],
          ['RMU', f"{D['mv_kv']:g} kV loop-in / loop-out + T-off breaker", '', B['n_blocks']],
          ['MV feeder breaker', f"{F['breaker_a']} A", '50/51, 50N/51N, 27/59, 81', F['n_feeders']],
          ['MV cable', f"3×1C {F['cable']} {F['metal']} 35 kV", f"{F['ampacity']} A typical", F['n_feeders']]]
    if sp['interconnection']['mode'] != 'existing':
        eq += [['MV main breaker', f"{S['main_breaker_a']} A", '87B, 50/51, 51N', S['mv_sections']],
               ['GSU', S['gsu_rating'], S['gsu_kv'], S['n_gsu']], ['HV breaker', f"{S['hv_breaker_a']} A", S['hv_arrangement'], S['n_gsu']]]
    sheet(ws, ['Item', 'Rating', 'Detail', 'Quantity'], eq, [20, 40, 34, 10])
    wb.save(path); return path


def main(spec_path, outdir, make_pdf=True):
    os.makedirs(outdir, exist_ok=True)
    sp = json.load(open(spec_path))
    template = os.path.join(ASSETS, 'SunStripe_Report_Template.docx')
    work = tempfile.mkdtemp()
    extract_fonts(template, os.path.join(work, 'fonts'))
    figs = figures2.make_all(sp, work, os.path.join(work, 'fonts'))
    doc = sp['doc']
    stem = re.sub(r'[^A-Za-z0-9_.-]+', '_', f"{doc['sld_number']}_R{doc['sld_rev']}")
    sld = sld2.build(sp, outdir, stem)
    schedules(sp, os.path.join(outdir, f'{stem}_Schedules.xlsx'))
    D = texts2.texts(sp)
    name = re.sub(r'[^A-Za-z0-9]+', '_', sp['project']['name']).strip('_')
    docx = os.path.join(outdir, f"SunStripe_{name}_Sizing_Report_Rev{doc['report_rev']}.docx")
    toc = report2.build_all(sp, D, figs, template, docx, {})
    if make_pdf:
        pdf = soffice_pdf(docx, work)
        if pdf:
            pages = page_numbers(pdf, toc)
            report2.build_all(sp, D, figs, template, docx, pages)
            pdf = soffice_pdf(docx, work)
            if pdf: shutil.copy(pdf, os.path.join(outdir, os.path.basename(pdf)))
    P, Dz, db = sp['project'], sp['design'], sp['design_basis']
    B, F, S = Dz['blocks'], Dz['feeders'], Dz['substation']
    summ = [f"Project: {P['name']} — {P['power_mw']:g} MW / {P['energy_mwh']:g} MWh at {P['poi_kv']:g} kV",
            f"Interconnection: {sp['interconnection']['short']}",
            f"Design basis: {db['label']} -> {'PASS' if db['ok'] else 'FAIL'}",
            f"Battery: {B['n_cont_final']} containers = {B['n_cont_final'] * Dz['cont_mwh']:,.2f} MWh",
            f"Blocks: {B['n_blocks']} x {B['block_mwh']:.2f} MWh ({B['pcs_per_block']} PCS + {B['cont_per_block']} containers on {Dz['tx_mva']:g} MVA TX)",
            f"Feeders: {F['n_feeders']} ({'-'.join(map(str, F['loops']))}) on {F['cable']} {F['metal']}, max loading {F['loading'] * 100:.0f} %",
            ('Substation: existing' if sp['interconnection']['mode'] == 'existing' else f"Substation: {S['n_gsu']} x {S['gsu_rating']}, {S['hv_arrangement']}"),
            f"Vendor documents: {len(sp.get('vendor_docs') or [])}",
            'Warnings:'] + ([f'  - {w}' for w in B.get('issues', [])] or ['  none'])
    open(os.path.join(outdir, 'run_summary.txt'), 'w').write('\n'.join(summ) + '\n')
    print('\n'.join(summ))
    return docx


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0], a[1] if len(a) > 1 else 'output', '--no-pdf' not in sys.argv)
