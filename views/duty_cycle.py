"""Duty Cycle — annual throughput (Excel 'DutyCycle')."""
import streamlit as st

from core import state, ui

ui.header('Duty Cycle', 'Annual throughput view, replicated cell-for-cell from the DutyCycle sheet.')
r = state.result()
if r is None:
    st.stop()
du, inp = r.duty, r.inp
st.warning(f'**Workbook check:** Annual cycles = days per year ({inp["days_per_year"]}) in DutyCycle!D, while the BoL capacity '
           f'and EoL threshold use {inp["cycles_per_day"]:g} cycles/day; annual aux uses one container. '
           'Replicated exactly as in the workbook — confirm before using these annual figures.')
k = st.columns(4)
first = du.iloc[0] if len(du) else {}
ui.kpi(k[0], 'Annual cycles (workbook)', f'{inp["days_per_year"]}', f'{inp["cycles_per_day"]:g} × {inp["days_per_year"]} = '
       f'{inp["cycles_per_day"] * inp["days_per_year"]:.2f} if corrected')
ui.kpi(k[1], 'Year-1 DC throughput', f'{ui.f2(first.get("Annual_throughput_DC"), 0)} MWh')
ui.kpi(k[2], 'Year-1 net POI after safety', f'{ui.f2(first.get("Net_POI_after_safety"), 0)} MWh')
tot = du['Net_POI_after_safety'].sum() if 'Net_POI_after_safety' in du else 0
ui.kpi(k[3], f'Lifetime net POI ({len(du)} yr)', f'{tot / 1000:,.1f} GWh')
st.write('')
with st.container(border=True):
    st.markdown('**Annual energy (MWh)**')
    ui.line_chart(du, 'Year', ['Annual_throughput_DC', 'Gross_POI_Annual', 'Net_POI_after_safety'],
                  names=['DC throughput', 'Gross POI', 'Net POI after safety'], colors=[ui.INK, ui.SALMON, ui.RED], y_title='MWh / year')
with st.container(border=True):
    a, b = st.columns([4, 1])
    a.markdown('**Duty-cycle table** (DutyCycle A:S — Year 1 uses the Year-0 SOH, as in the workbook)')
    b.download_button('⤓ CSV', du.to_csv(index=False), file_name='DutyCycle.csv', use_container_width=True)
    ui.table(du, pct_cols=('SoH',), dec=2)
