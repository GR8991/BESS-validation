"""Bridge between the web tool and the SunStripe report generator (report_engine/).

The tool's validated results (BOL, containers, SOH, efficiencies, aux, safety
margin, AC RTE) are written into the report input workbook, then the report
engine builds the Word report, PDF (when LibreOffice is installed) and the SLD.
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENGINE = os.path.join(ROOT, 'report_engine')
SCRIPTS = os.path.join(ENGINE, 'scripts')
TEMPLATE = os.path.join(ENGINE, 'assets', 'BESS_Report_Input_TEMPLATE.xlsx')
TOOL_KEYS = {'project_name', 'poi_kv', 'poi_mw', 'poi_mwh', 'design_life'}


def _kv_rows(ws):
    return {str(ws.cell(r, 1).value).strip(): r for r in range(4, ws.max_row + 1) if ws.cell(r, 1).value}


def project_fields():
    """Editable document / site fields from the template (1_Project)."""
    ws = load_workbook(TEMPLATE)['1_Project']
    out = []
    for r in range(4, ws.max_row + 1):
        k = ws.cell(r, 1).value
        if k and str(k).strip() not in TOOL_KEYS:
            out.append({'key': str(k).strip(), 'description': ws.cell(r, 2).value or '', 'value': '' if ws.cell(r, 3).value is None else str(ws.cell(r, 3).value)})
    return out


def design_defaults():
    ws = load_workbook(TEMPLATE)['2_Design']
    rows = _kv_rows(ws)
    return {k: ws.cell(r, 3).value for k, r in rows.items()}


def libraries():
    wb = load_workbook(TEMPLATE, data_only=True)

    def lib(name):
        ws = wb[name]
        hdr = [c.value for c in ws[3]]
        out = []
        for row in ws.iter_rows(min_row=4, values_only=True):
            if row and row[0]:
                out.append(dict(zip(hdr, row)))
        return out
    return lib('4_Battery_Library'), lib('5_PCS_Library')


def tools_available():
    return {'pdf': bool(shutil.which('soffice') or shutil.which('libreoffice')),
            'sld_png': bool(shutil.which('pdftoppm') or shutil.which('rsvg-convert'))}


def build_input(result, fields, design, out_path):
    """Write the report-engine input workbook from the tool result."""
    r = result; inp = r.inp; d = r.d
    wb = load_workbook(TEMPLATE)
    P = wb['1_Project']; rows = _kv_rows(P)
    vals = {f['key']: f['value'] for f in fields}
    vals.update(project_name=inp['project_name'], poi_kv=inp['poi_kv'], poi_mw=inp['power_mw'], poi_mwh=inp['energy_mwh'],
                design_life=int(inp['years']))
    for k, v in vals.items():
        if k in rows:
            cell = P.cell(rows[k], 3)
            try:
                cell.value = float(v) if k in ('pf', 'collector_kv', 'frequency', 'poi_kv', 'poi_mw', 'poi_mwh') else v
            except (TypeError, ValueError):
                cell.value = v
    D = wb['2_Design']; rows = _kv_rows(D)
    dv = dict(design)
    dv.update(n_battery_units=int(d['n_containers']), eff_dc_cable=inp['eff_dc_cable'], eff_pcs=inp['eff_pcs'],
              eff_mvtx=inp['eff_mv_tx'], eff_mv_cable=d['eff_ac_cable'], eff_gsu=d['eff_gsu'], eff_hv_line=inp['eff_hv_line'],
              aux_text=f'{inp["aux_kwh_per_day"]:g} kWh/day', aux_per_cycle_mwh=d['aux_per_cycle'],
              safety_margin=round(1 - inp['safety_margin'], 6))
    for k, v in dv.items():
        if k in rows:
            D.cell(rows[k], 3).value = v
    G = wb['3_Degradation']
    for row in G.iter_rows(min_row=4, max_row=max(G.max_row, 60)):
        for c in row[:3]:
            c.value = None
    rte = r.rte.set_index('Year')['Net_RTE_POI'] if 'Net_RTE_POI' in r.rte else {}
    i = 4
    for y in range(0, int(inp['years']) + 1):
        s = r.res.soh.get(y)
        if s is None:
            continue
        G.cell(i, 1).value = y; G.cell(i, 2).value = round(s * 100, 4)
        try:
            v = rte.get(y)
            G.cell(i, 3).value = None if v is None or v != v else round(float(v) * 100, 2)
        except Exception:
            pass
        i += 1
    wb.save(out_path)
    return out_path


def generate(result, fields, design, make_pdf=True):
    """Run the report engine. Returns dict(files=[paths], summary=str, zip=path, workdir=path)."""
    work = tempfile.mkdtemp(prefix='bess_report_')
    out = os.path.join(work, 'out'); os.makedirs(out)
    inp_xlsx = build_input(result, fields, design, os.path.join(out, 'Report_Input.xlsx'))
    code = ('import sys; sys.path.insert(0, sys.argv[1]); import generate; '
            'generate.main(sys.argv[2], sys.argv[3], sys.argv[4] == "1")')
    p = subprocess.run([sys.executable, '-c', code, SCRIPTS, inp_xlsx, out, '1' if make_pdf else '0'],
                       capture_output=True, text=True, timeout=900)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout)[-3000:])
    summary = open(os.path.join(out, 'run_summary.txt')).read() if os.path.exists(os.path.join(out, 'run_summary.txt')) else p.stdout
    files = sorted(f for f in glob.glob(os.path.join(out, '*')) if not os.path.basename(f).startswith('_'))
    zp = os.path.join(work, 'BESS_report_package.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, os.path.basename(f))
    return {'files': files, 'summary': summary, 'zip': zp, 'workdir': work}
