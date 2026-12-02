"""Data Collection — restricted to data administrators (re-authentication required)."""
import time

import altair as alt
import streamlit as st

from core import auth
from core import data as lib
from core import ui

ui.header('Data Collection', 'Container, PCS and SOH-curve libraries (Excel “Data_collection”). Maintained in GitHub by the '
                             'data administrators; read-only here.')
user = st.session_state['user']

if not auth.is_data_admin(user['email']):
    with st.container(border=True):
        st.markdown('### ⛔ Access denied')
        st.markdown(f'**{user["email"]}** is not authorised to view or change the container, PCS or SOH-curve libraries.')
        st.success('You can still run every calculation: select the container, PCS and SOH curve by name on the **Input** tab. '
                   'The tool uses the library values in the background.')
        st.caption('Need a new vendor or curve? Send the datasheet to a data administrator.')
        st.page_link('views/input.py', label='Back to Input', icon=':material/arrow_back:')
    st.stop()

if not auth.admin_unlocked():
    auth.admin_unlock_form(user)
    st.stop()

left = int((st.session_state['admin_unlock_until'] - time.time()) / 60) + 1
a, b = st.columns([5, 1])
a.success(f'🔓 Admin view unlocked for {user["email"]} · auto-locks in {left} min · data source: {lib.data_version()}')
if b.button('🔒 Lock now', use_container_width=True):
    auth.lock_admin(); st.rerun()

c1, c2, c3 = st.columns([1, 1, 1.6], gap='medium')
with c1.container(border=True):
    st.markdown('**Container library** · `data/containers.csv`')
    st.dataframe(lib.containers(), hide_index=True, use_container_width=True,
                 column_config={'mwh': st.column_config.NumberColumn('MWh', format='%.3f')})
with c2.container(border=True):
    st.markdown('**PCS library** · `data/pcs.csv`')
    st.dataframe(lib.pcs(), hide_index=True, use_container_width=True,
                 column_config={'mva': st.column_config.NumberColumn('MVA', format='%.2f')})
curves = lib.soh_curves()
with c3.container(border=True):
    st.markdown('**SOH curve explorer** · `data/soh_curves.csv`')
    heads = curves.drop_duplicates('curve_id')
    x, y = st.columns(2)
    g = x.selectbox('Cycles/day', sorted(heads['cycles_per_day'].unique()), format_func=lambda v: f'{v:g}')
    crs = sorted(heads[heads['cycles_per_day'] == g]['c_rate'].unique())
    cr = y.multiselect('C-rate', crs, default=crs, format_func=lambda v: f'{v:g}')
    sub = curves[(curves['cycles_per_day'] == g) & (curves['c_rate'].isin(cr))].copy()
    sub['Curve'] = sub['vendor'] + ' · C ' + sub['c_rate'].map(lambda v: f'{v:g}')
    ch = alt.Chart(sub).mark_line(point=True).encode(
        x=alt.X('year:Q', title='Year'), y=alt.Y('soh:Q', title='State of health', axis=alt.Axis(format='.0%'), scale=alt.Scale(zero=False)),
        color=alt.Color('Curve:N', legend=alt.Legend(orient='bottom', title=None)), tooltip=['Curve', 'year', alt.Tooltip('soh:Q', format='.4f')])
    st.altair_chart(ch.properties(height=300), use_container_width=True)

with st.container(border=True):
    st.markdown('**SOH curve table** (all curves, read-only)')
    st.dataframe(lib.soh_matrix(curves).map(lambda v: None if v != v else round(v * 100, 4)), use_container_width=True)
    st.caption('Values in %. Blank = not provided by the vendor (the tool flags “SOH NOT PROVIDED” instead of #VALUE!).')

with st.expander('How to update the libraries (GitHub)'):
    st.markdown("""
1. In the private GitHub repo, edit `data/containers.csv`, `data/pcs.csv` or `data/soh_curves.csv`
   (or run `python tools/import_workbook.py <validation.xlsx>` locally and commit the result).
2. Commit with a clear message, e.g. *“Add Trina Elementa 2 V9.0 SOH curve”* — the commit is the change record.
3. The test workflow checks the files; Streamlit redeploys automatically (about 1–2 min).
4. Only you and your manager should have write access (GitHub → Settings → Collaborators).
""")
