"""BirdsEye — per-cycle energy cascade.  Views: Visual insights | Excel (replica of the BirdsEye sheet)."""
import pandas as pd
import streamlit as st

from core import be_dc_excel, state, ui
from core import be_dc_views as B
from core.frames import grid, show

ui.header('BirdsEye', 'Per-cycle energy cascade from the battery terminals to the POI, year by year.')
r = state.result()
if r is None:
    st.stop()
be = r.birdseye.dropna(subset=['Net_POI_after_safety'])
if be.empty:
    st.error('No valid years — check the SOH curve and efficiencies on the Input tab.')
    st.stop()
years = be['Year'].astype(int).tolist()
life = int(r.inp['years'])

tab_vi, tab_x = st.tabs(['Visual insights', 'Excel'])

with tab_vi:
    a, b, c = st.columns([1, 1.3, 3])
    y_sel = a.selectbox('Cascade year', years, index=0, key='be_year')
    opts = ['Off'] + [y for y in years if y != y_sel]
    y_cmp = b.selectbox('Compare with', opts, index=0, format_func=lambda v: 'Off' if v == 'Off' else f'Year {v}', key='be_cmp')
    c.caption('Hover any chart for values · each chart has a table view with CSV / SVG downloads.')
    y_cmp = None if y_cmp == 'Off' else y_cmp
    kpi, cards, cmp_df = B.birdseye_visual(r, y_sel, y_cmp)
    show(kpi, height=110)
    st.write('')
    if y_cmp is None:
        grid(cards)
    else:  # cascade comparison full width first
        grid([cards[1]] + [cards[0]] + cards[2:], full_first=True)
        with st.container(border=True):
            st.markdown(f'**7 · Year {y_sel} vs Year {y_cmp} at a glance** — same numbers as the Excel view (Excel rows {y_sel + 2} and {y_cmp + 2})')
            st.dataframe(cmp_df, hide_index=True, use_container_width=True,
                         column_config={k: st.column_config.NumberColumn(k, format='%.2f') for k in cmp_df.columns[1:]})

with tab_x:
    a, b, c = st.columns([3, 1, 1.6])
    a.caption(f'Same columns, headers and formulas as the BirdsEye sheet · column letters shown · rows follow the project life ({life} years → {life + 1} rows).')
    b.download_button('⤓ CSV', pd.concat([r.birdseye, r.site.add_prefix('Site_')], axis=1).to_csv(index=False), file_name='BirdsEye.csv', use_container_width=True)
    c.download_button('⤓ BirdsEye as Excel (live formulas)', be_dc_excel.birdseye_workbook(r), file_name=f'{r.inp["project_name"]}_BirdsEye.xlsx',
                      type='primary', use_container_width=True, help='Same formulas as the validation workbook; edit the yellow Input cells and Excel recalculates.')
    show(B.birdseye_excel_html(r), height=min(1400, 190 + 2 * 24 * (life + 2)), scrolling=True)
