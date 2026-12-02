"""Extract the Data_collection libraries and the Input defaults from a validation workbook.

Usage (data admins only):
    python tools/import_workbook.py PATH/TO/validation.xlsx [--defaults]

Writes data/containers.csv, data/pcs.csv, data/soh_curves.csv
(and data/defaults.json with --defaults). Review the diff, then commit to GitHub.
"""
import csv, json, os, re, sys
from openpyxl import load_workbook

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _cycles(h):
    """Data_collection row 3 header -> cycles per day ('1 cycle', '1.5 cycle', '2 cycles' or a number)."""
    if isinstance(h, (int, float)):
        return float(h)
    m = re.match(r'\s*([0-9.]+)', str(h or ''))
    return float(m.group(1)) if m else None


def extract(path, with_defaults=False):
    wb = load_workbook(path, data_only=True)
    ws = wb['Data_collection']
    # containers B6:C41, PCS F6:G41 (same ranges as the Input-sheet drop-downs)
    cont, pcs = [], []
    for r in range(6, 42):
        n, v = ws.cell(r, 2).value, _num(ws.cell(r, 3).value)
        if n and v is not None:
            cont.append({'model': str(n).strip(), 'mwh': v, 'note': ''})
        n, v = ws.cell(r, 6).value, _num(ws.cell(r, 7).value)
        if n and v is not None:
            pcs.append({'model': str(n).strip(), 'mva': v, 'note': ''})
    # SOH curves K..BR, years J7:J32 (same logic as the Input!O7 LET/SCAN formula)
    years = [int(ws.cell(r, 10).value) for r in range(7, 33)]
    group = None
    rows = []
    for c in range(11, 71):
        h = ws.cell(3, c).value
        if h not in (None, ''):
            group = _cycles(h)
        crate, vendor = _num(ws.cell(5, c).value), ws.cell(6, c).value
        if group is None or crate is None or not vendor:
            continue
        vals = [_num(ws.cell(r, c).value) for r in range(7, 33)]
        if not any(v for v in vals):
            continue
        cid = f'C{c:02d}'
        note = str(ws.cell(33, c).value or '').strip()
        for y, v in zip(years, vals):
            if v:  # Excel treats blank / 0 as not provided
                rows.append({'curve_id': cid, 'cycles_per_day': group, 'c_rate': crate, 'vendor': str(vendor).strip(),
                             'note': note, 'year': y, 'soh': v})
    os.makedirs(DATA, exist_ok=True)
    _write(os.path.join(DATA, 'containers.csv'), ['model', 'mwh', 'note'], cont)
    _write(os.path.join(DATA, 'pcs.csv'), ['model', 'mva', 'note'], pcs)
    _write(os.path.join(DATA, 'soh_curves.csv'), ['curve_id', 'cycles_per_day', 'c_rate', 'vendor', 'note', 'year', 'soh'], rows)
    print(f'{len(cont)} containers, {len(pcs)} PCS, {len({r["curve_id"] for r in rows})} SOH curves written to {DATA}')
    if with_defaults:
        wi = wb['Input']
        d = lambda a: wi[a].value
        D = dict(project_name=d('D7'), years=int(d('D8')), days_per_year=int(d('D9')), power_mw=d('D10'), energy_mwh=d('D11'),
                 bol_mwh=d('D12'), poi_kv=d('D15'), cycles_per_day=d('D16'),
                 eff_dc_cable=d('D18'), eff_pcs=d('D19'), eff_mv_tx=d('D20'), eff_lv_cable=d('D21'), eff_mv_cable=d('D22'),
                 eff_mv_busbar=d('D24'), eff_hv_tx=d('D25'), eff_hv_line=d('D27'),
                 aux_kwh_per_day=d('D29'), site_aux_kwh_per_day=d('D30'), safety_margin=d('D32'), eol_fraction=d('D33'),
                 dod=d('D35'), dc_rte=d('D36'),
                 container_source='library', container_model=d('J8'), container_custom_name='', container_custom_mwh=None,
                 pcs_source='library', pcs_model=d('J14'), pcs_custom_name='', pcs_custom_mva=None,
                 soh_source='library', soh_c_rate=d('J11'), soh_vendor=d('K11'), soh_custom=None)
        json.dump(D, open(os.path.join(DATA, 'defaults.json'), 'w'), indent=2)
        print('defaults.json written')


def _write(path, cols, rows):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if not a:
        sys.exit(__doc__)
    extract(a[0], '--defaults' in sys.argv)
