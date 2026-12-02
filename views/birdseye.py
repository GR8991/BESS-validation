"""BirdsEye — per-cycle energy cascade (Excel 'BirdsEye')."""
import streamlit as st

from core import state, ui

ui.header('BirdsEye', 'Per-cycle energy cascade from the battery terminals to the POI, year by year.')
r = state.result()
if r is None:
    st.stop()
be, inp, req = r.birdseye, r.inp, r.inp['energy_mwh']
y0 = be.iloc[0]
yN = be.iloc[-1]
N = int(yN['Year'])
k = st.columns(4)
ui.kpi(k[0], 'BoL nameplate', f'{inp["bol_mwh"]:,.2f} MWh', f'{r.d["n_containers"]} × {r.res.container_mwh:.3f} MWh')
ui.kpi(k[1], 'Year-0 net POI (after safety)', f'{ui.f2(y0.get("Net_POI_after_safety"))} MWh',
       f'{"+" if y0.get("Net_POI_after_safety", 0) >= req else ""}{ui.f2(y0.get("Net_POI_after_safety", 0) - req)} MWh vs {req:g}')
ok = (yN.get('Net_POI_after_safety') or 0) >= req
ui.kpi(k[2], f'Year-{N} net POI (after safety)', f'{ui.f2(yN.get("Net_POI_after_safety"))} MWh',
       f'<span class="{"ss-good" if ok else "ss-bad"}">{"+" if ok else ""}{ui.f2((yN.get("Net_POI_after_safety") or 0) - req)} MWh vs {req:g}</span>',
       'ok' if ok else 'bad')
ui.kpi(k[3], 'EoL threshold (BoL POI × EoL)', f'{ui.f2(y0.get("EoL_threshold"))} MWh',
       'Reached in year ' + str(int(be[be['Reached_EOL'] == True]['Year'].min())) if (be.get('Reached_EOL') == True).any() else 'Not reached')

st.write('')
c1, c2 = st.columns([1.3, 1], gap='medium')
with c1.container(border=True):
    st.markdown('**Net energy at POI vs requirement**')
    ui.line_chart(be, 'Year', ['Net_POI_after_safety', 'Net_POI_per_cycle'], names=['Net POI after safety', 'Net POI per cycle'],
                  colors=[ui.RED, ui.GREY], rule=req, rule_label=f'Requirement {req:g} MWh')
with c2.container(border=True):
    yr = st.slider('Loss waterfall — year', 0, N, 0)
    row = be[be['Year'] == yr].iloc[0]
    if row.get('SoH') is None or row.isna().get('E_batt_term_MWh', True):
        st.warning('SOH not provided for this year.')
    else:
        ui.bar_waterfall([('Battery × SOH', row['E_batt_term_MWh']), ('× DoD × DC RTE', row['After_DC_RTE']), ('DC cable', row['After_DC_Cable']),
                          ('PCS', row['After_PCS']), ('MV TX', row['After_TR']), ('AC cable', row['After_AC']), ('GSU', row['After_GSU']),
                          ('HV line', row['After_HVLine']), ('− Aux', row['Net_POI_per_cycle']), ('× Safety', row['Net_POI_after_safety'])], height=310)

with st.container(border=True):
    a, b = st.columns([4, 1])
    a.markdown('**Cascade table** (BirdsEye A:R — Year 0 = BOL)')
    b.download_button('⤓ CSV', be.to_csv(index=False), file_name='BirdsEye.csv', use_container_width=True)
    ui.table(be, pct_cols=('SoH',))
with st.expander('Site-level aux block (BirdsEye L29:R55)'):
    st.caption('Replicated as in the workbook. Note: the workbook compares Net POI (which includes container aux) with a BoL '
               'threshold that excludes it, so “Reached EOL” can show TRUE early — review before relying on it.')
    ui.table(r.site)
