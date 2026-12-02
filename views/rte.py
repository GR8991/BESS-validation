"""RTE — round-trip efficiency, discharge vs charge (Excel 'RTE')."""
import pandas as pd
import streamlit as st

from core import state, ui

ui.header('Round-Trip Efficiency', 'Discharge (battery → grid) vs charge (grid → battery), side by side, with the full loss trace.')
r = state.result()
if r is None:
    st.stop()
rt, inp, d = r.rte, r.inp, r.d
v = rt[rt['Status'] == 'VALID']
if v.empty:
    st.error('No valid rows — check SOH values and efficiencies (status column below).')
    ui.table(rt)
    st.stop()
f, l = v.iloc[0], v.iloc[-1]
gross_poi = f['Gross_POI_out_MWh'] / f['Gross_POI_in_MWh']
k = st.columns(4)
ui.kpi(k[0], 'Gross RTE @ PCS boundary', ui.pct(f['Gross_RTE_PCS']), 'battery-to-PCS-boundary system RTE')
ui.kpi(k[1], 'Gross RTE @ POI (no aux)', ui.pct(gross_poi))
ui.kpi(k[2], f'Net RTE @ POI · Year {int(f["Year"])}', ui.pct(f['Net_RTE_POI']), 'aux added once to charge import')
ui.kpi(k[3], f'Net RTE @ POI · Year {int(l["Year"])}', ui.pct(l['Net_RTE_POI']),
       f'<span class="ss-warn">−{(f["Net_RTE_POI"] - l["Net_RTE_POI"]) * 100:.2f} pts over life</span>')
st.info('Boundary rule (RTE!A12–A14): PCS-terminal MWh includes DC cable + PCS; POI MWh adds MV TX × AC collection × GSU × '
        f'HV line once each. Aux ({d["aux_per_cycle"]:.2f} MWh/cycle) is added once to POI charge import, not subtracted from discharge.')
c1, c2 = st.columns(2, gap='medium')
with c1.container(border=True):
    st.markdown('**Discharge │ Battery → Grid**')
    ui.table(rt[['Year', 'SOH', 'Status', 'Usable_DC_MWh', 'PCS_AC_out_MWh', 'Gross_POI_out_MWh', 'Gross_RTE_PCS', 'Net_RTE_POI', 'Aux_reference_MWh']],
             pct_cols=('SOH', 'Gross_RTE_PCS', 'Net_RTE_POI'))
with c2.container(border=True):
    st.markdown('**Charge │ Grid → Battery**')
    ui.table(rt[['Year', 'Status', 'Usable_DC_target_MWh', 'PCS_AC_input_MWh', 'Gross_POI_in_MWh', 'Aux_added_MWh', 'Total_POI_in_MWh', 'DC_RTE_input']])
c1, c2 = st.columns(2, gap='medium')
with c1.container(border=True):
    st.markdown('**RTE over life**')
    tmp = v.assign(Gross_RTE_POI=v['Gross_POI_out_MWh'] / v['Gross_POI_in_MWh'])
    ui.line_chart(tmp, 'Year', ['Gross_RTE_PCS', 'Gross_RTE_POI', 'Net_RTE_POI'], names=['Gross RTE @ PCS', 'Gross RTE @ POI', 'Net RTE @ POI'],
                  colors=[ui.INK, ui.SALMON, ui.RED], pct_axis=True, y_title='RTE')
with c2.container(border=True):
    yr = st.selectbox('Loss trace — year', v['Year'].tolist())
    x = v[v['Year'] == yr].iloc[0]
    D = x['Usable_DC_MWh']; i = inp
    dc_ = D * i['eff_dc_cable']; pc_ = dc_ * i['eff_pcs']; tx_ = pc_ * i['eff_mv_tx']; ac_ = tx_ * d['eff_ac_cable']; gs_ = ac_ * d['eff_gsu']; hv_ = gs_ * i['eff_hv_line']
    cdc = D / i['dc_rte']; cdc2 = cdc / i['eff_dc_cable']; cpc = cdc2 / i['eff_pcs']; ctx = cpc / i['eff_mv_tx']; cac = ctx / d['eff_ac_cable']; cgs = cac / d['eff_gsu']; chv = cgs / i['eff_hv_line']
    trace = pd.DataFrame([('Battery DC (usable)', None, D, D), ('DC RTE (charge side)', i['dc_rte'], None, cdc),
                          ('DC cable', i['eff_dc_cable'], dc_, cdc2), ('PCS', i['eff_pcs'], pc_, cpc), ('MV transformer', i['eff_mv_tx'], tx_, ctx),
                          ('AC cable', d['eff_ac_cable'], ac_, cac), ('GSU', d['eff_gsu'], gs_, cgs), ('HV line', i['eff_hv_line'], hv_, chv),
                          ('Aux (charge side)', None, None, d['aux_per_cycle']), ('POI total', None, x['Gross_POI_out_MWh'], x['Total_POI_in_MWh'])],
                         columns=['Stage', 'Efficiency', 'Discharge_MWh', 'Charge_MWh'])
    ui.table(trace, dec=4)
