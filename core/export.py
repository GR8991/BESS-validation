"""Excel export of every calculation tab (Input, BirdsEye, DutyCycle, RTE, Summary, Sizing)."""
import io

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill

INPUT_LABELS = [
    ('project_name', 'Project name'), ('years', 'Years'), ('days_per_year', 'Days per year'), ('power_mw', 'Power MW'),
    ('energy_mwh', 'Energy MWh'), ('bol_mwh', 'BOL MWh'), ('poi_kv', 'POI kV'), ('cycles_per_day', 'Cycles per day'),
    ('eff_dc_cable', 'DC cable'), ('eff_pcs', 'PCS'), ('eff_mv_tx', 'MV transformer'), ('eff_lv_cable', 'LV cable'),
    ('eff_mv_cable', 'MV cable'), ('eff_mv_busbar', 'MV busbar'), ('eff_hv_tx', 'HV transformer'), ('eff_hv_line', 'HV line'),
    ('aux_kwh_per_day', 'Aux kWh per day'), ('site_aux_kwh_per_day', 'Site level aux kWh/day'), ('safety_margin', 'Safety margin'),
    ('eol_fraction', 'EoL fraction of BoL POI'), ('dod', 'DOD'), ('dc_rte', 'DC RTE')]


def to_excel(result, sizing=None):
    r = result
    rows = [(lab, r.inp.get(k)) for k, lab in INPUT_LABELS]
    rows += [('Hours (calc)', r.d['hours']), ('C-rate (calc)', r.d['c_rate']), ('AC cable losses (calc)', r.d['eff_ac_cable']),
             ('GSU (calc)', r.d['eff_gsu']), ('Container', r.res.container_name), ('Container MWh', r.res.container_mwh),
             ('No. of containers (calc)', r.d['n_containers']), ('PCS', r.res.pcs_name), ('PCS MVA', r.res.pcs_mva),
             ('SOH curve', r.res.soh_label), ('Aux per cycle MWh (calc)', r.d['aux_per_cycle'])]
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as xw:
        pd.DataFrame(rows, columns=['Parameter', 'Value']).to_excel(xw, sheet_name='Input', index=False)
        r.birdseye.to_excel(xw, sheet_name='BirdsEye', index=False)
        r.site.to_excel(xw, sheet_name='BirdsEye_SiteAux', index=False)
        r.duty.to_excel(xw, sheet_name='DutyCycle', index=False)
        r.rte.to_excel(xw, sheet_name='RTE', index=False)
        pd.DataFrame(list(r.header.items()), columns=['Item', 'Value']).to_excel(xw, sheet_name='Summary', index=False)
        r.summary.to_excel(xw, sheet_name='Summary', index=False, startcol=3)
        if sizing and sizing.get('log'):
            pd.DataFrame(sizing['log']).to_excel(xw, sheet_name='Sizing_log', index=False)
        for ws in xw.book.worksheets:
            for row in ws.iter_rows(min_row=1, max_row=1):
                for c in row:
                    if c.value is not None:
                        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor='FF0000')
                        c.alignment = Alignment(wrap_text=True, vertical='center')
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = 16
    return buf.getvalue()
