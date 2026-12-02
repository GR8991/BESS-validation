"""Dropdown Data — the controlled lists behind every selector (Excel 'Dropdown_Data')."""
import pandas as pd
import streamlit as st

from core import data as lib
from core import state, ui

ui.header('Dropdown Data', 'Lists that feed the selectors on the Input tab. They are generated from the Data Collection '
                           'libraries, exactly like the Dropdown_Data sheet formulas.')
inp = state.inputs()
c1, c2, c3 = st.columns(3, gap='medium')
with c1.container(border=True):
    st.markdown(f'**C-rate list** for {inp["cycles_per_day"]:g} cycles/day  \n<small>Dropdown_Data!A1</small>', unsafe_allow_html=True)
    cr = lib.c_rate_options(inp['cycles_per_day'])
    st.dataframe(pd.DataFrame({'C-rate': cr}), hide_index=True, use_container_width=True)
    if not cr:
        st.warning('No curves for this cycles-per-day value.')
with c2.container(border=True):
    st.markdown(f'**Vendor list** for C-rate {inp.get("soh_c_rate")}  \n<small>Dropdown_Data!B1</small>', unsafe_allow_html=True)
    vs = lib.vendor_options(inp['cycles_per_day'], inp['soh_c_rate']) if inp.get('soh_c_rate') is not None else []
    st.dataframe(pd.DataFrame({'Vendor key': vs}), hide_index=True, use_container_width=True)
with c3.container(border=True):
    st.markdown('**Cycle groups available in the SOH library**')
    st.dataframe(pd.DataFrame({'Cycles per day': lib.cycle_groups()}), hide_index=True, use_container_width=True)
c1, c2 = st.columns(2, gap='medium')
with c1.container(border=True):
    st.markdown('**Container list** (Input → Container)')
    st.dataframe(lib.containers()[['model']].rename(columns={'model': 'Container'}), hide_index=True, use_container_width=True)
with c2.container(border=True):
    st.markdown('**PCS list** (Input → PCS)')
    st.dataframe(lib.pcs()[['model']].rename(columns={'model': 'PCS'}), hide_index=True, use_container_width=True)
st.caption('Values are not shown here — only names. Library values are visible to data administrators on the Data Collection tab.')
