"""Summary — project summary (Excel 'Summary')."""
import pandas as pd
import streamlit as st

from core import export, state, ui

ui.header('Project Summary', 'One-page result matching the Summary sheet. Export every tab to Excel or send it to the Report Generator.')
r = state.result()
if r is None:
    st.stop()
inp, h, sm = r.inp, r.header, r.summary
req = inp['energy_mwh']
last = sm.dropna(subset=['With_safety_margin']).iloc[-1] if sm['With_safety_margin'].notna().any() else None
k = st.columns(5)
ui.kpi(k[0], 'Power / energy at POI', f'{inp["power_mw"]:g} MW / {req:g} MWh', f'{r.d["hours"]:.2f} h · {r.d["c_rate"]:.3f} C · {inp["cycles_per_day"]:g} cyc/d')
ui.kpi(k[1], 'Installed (BoL)', f'{inp["bol_mwh"]:,.2f} MWh', f'{r.d["n_containers"]} × {r.res.container_name} {r.res.container_mwh:.3f} MWh')
ui.kpi(k[2], 'Over-capacity ratio', f'{r.d["oversize_ratio"]:.4f}', 'BoL ÷ POI energy')
ui.kpi(k[3], f'Usable at POI · Yr 0 / Yr {int(last["Year"]) if last is not None else "—"}',
       f'{ui.f2(h["Usable Capacity (MWh)"], 1)} / {ui.f2(last["With_safety_margin"] if last is not None else None, 1)}', 'MWh after aux & safety')
dc = r.design_check()
ui.kpi(k[4], 'Design check', 'PASS' if dc['ok'] else 'FAIL',
       f"{dc['label']}" + (f" · below {req:g} MWh from Year {dc['first_below']}" if dc['first_below'] is not None else f' · ≥ {req:g} MWh every year'),
       'ok' if dc['ok'] else 'bad')
st.write('')
c1, c2 = st.columns([1.1, 1], gap='medium')
with c1.container(border=True):
    st.markdown('**Usable energy at POI over life**')
    ui.line_chart(sm, 'Year', ['With_safety_margin', 'MWh_include_aux', 'MWh_exclude_aux'],
                  names=['With safety margin', 'Include aux (net POI)', 'Exclude aux (gross POI)'], colors=[ui.RED, ui.GREY, ui.INK],
                  rule=req, rule_label=f'{req:g} MWh')
with c2.container(border=True):
    st.markdown('**SOH — vendor vs effective at POI**')
    ui.line_chart(sm, 'Year', ['Vendor_SOH', 'SOH_include_aux'], names=['Vendor SOH', 'SOH incl. aux (net POI ÷ Yr 0)'],
                  colors=[ui.INK, ui.RED], pct_axis=True, y_title='SOH')
c1, c2 = st.columns([1, 2.4], gap='medium')
with c1.container(border=True):
    st.markdown('**Project summary** (Summary!E5:F20)')
    hd = pd.DataFrame([(k_, v) for k_, v in h.items()], columns=['Item', 'Value'])
    hd['Value'] = hd['Value'].map(lambda v: f'{v:,.4f}'.rstrip('0').rstrip('.') if isinstance(v, float) else v)
    st.dataframe(hd, hide_index=True, use_container_width=True)
    st.caption('“Total AC Power” = container MWh ÷ hours × containers (workbook definition) — not the installed PCS MVA.')
with c2.container(border=True):
    a, b = st.columns([3, 1.2])
    a.markdown('**Summary table** (Summary!I5:U26)')
    b.download_button('⤓ Excel — all tabs', export.to_excel(r, st.session_state.get('sizing')),
                      file_name=f'{inp["project_name"]}_BESS_calculation.xlsx', use_container_width=True, type='primary')
    ui.table(sm, pct_cols=('Vendor_SOH', 'SOH_exclude_aux', 'SOH_include_aux', 'SOH_with_safety_margin', 'Site_SOH_with_safety_margin', 'Site_SOH_with_aux'))
st.page_link('views/report_generator.py', label='Send to Report Generator', icon=':material/description:')
