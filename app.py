"""SunStripe BESS Sizing & Validation Tool — Streamlit entry point.

Run locally:   streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title='SunStripe BESS Sizing Tool', page_icon='🔋', layout='wide', initial_sidebar_state='expanded')

from core import auth, state, ui  # noqa: E402

ui.inject_css()
user = auth.current_user()
if not user:
    auth.login_page()
    st.stop()

state.init()
lock = ':material/lock:'
pages = {
    'Calculation': [
        st.Page('views/input.py', title='Input', icon=':material/tune:', default=True),
        st.Page('views/design_sizing.py', title='Design Sizing', icon=':material/autorenew:'),
        st.Page('views/dropdown_data.py', title='Dropdown Data', icon=':material/list:'),
        st.Page('views/data_collection.py', title='Data Collection', icon=lock),
        st.Page('views/birdseye.py', title='BirdsEye', icon=':material/visibility:'),
        st.Page('views/duty_cycle.py', title='Duty Cycle', icon=':material/sync:'),
        st.Page('views/rte.py', title='RTE', icon=':material/swap_horiz:'),
        st.Page('views/summary.py', title='Summary', icon=':material/table_chart:'),
    ],
    'Outputs': [st.Page('views/report_generator.py', title='Report Generator', icon=':material/description:')],
}
ui.sidebar(user)
pg = st.navigation(pages)
ui.sidebar_footer(user)
pg.run()
