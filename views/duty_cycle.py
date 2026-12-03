"""Duty Cycle — annual throughput.  Views: Visual insights | Excel (replica of the DutyCycle sheet)."""
import streamlit as st

from core import be_dc_excel, state, ui
from core import be_dc_views as B
from core.frames import grid, show

ui.header('Duty Cycle', 'Annual throughput view — same calculations as the DutyCycle sheet.')
r = state.result()
if r is None:
    st.stop()
du = r.duty.dropna(subset=['Net_POI_after_safety'])
if du.empty:
    st.error('No valid years — check the SOH curve and efficiencies on the Input tab.')
    st.stop()
years = du['Year'].astype(int).tolist()

tab_vi, tab_x = st.tabs(['Visual insights', 'Excel'])

with tab_vi:
    a, c = st.columns([1, 4])
    y_sel = a.selectbox('Cascade year', years, index=0, key='dc_year')
    c.caption('Hover any chart for values · each chart has a table view with CSV / SVG downloads.')
    kpi, cards = B.duty_visual(r, y_sel)
    show(kpi, height=110)
    st.warning(B.duty_warning(r).replace('<b>', '**').replace('</b>', '**'))
    grid(cards)

with tab_x:
    a, b, c = st.columns([3, 1, 1.6])
    a.caption(f'Same columns, headers and formulas as the DutyCycle sheet · column letters shown · rows follow the project life ({len(r.duty)} rows).')
    b.download_button('⤓ CSV', r.duty.to_csv(index=False), file_name='DutyCycle.csv', use_container_width=True)
    c.download_button('⤓ DutyCycle as Excel (live formulas)', be_dc_excel.duty_workbook(r), file_name=f'{r.inp["project_name"]}_DutyCycle.xlsx',
                      type='primary', use_container_width=True, help='Same formulas as the validation workbook; edit the yellow Input cells and Excel recalculates.')
    show(B.duty_excel_html(r), height=min(1100, 170 + 24 * (len(r.duty) + 1)), scrolling=True)
