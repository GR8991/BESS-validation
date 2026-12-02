"""Design Sizing — Overbuild (v1). Augmentation planned for v2."""
import pandas as pd
import streamlit as st

from core import engine, sizing, state, ui

ui.header('Design Sizing', 'Find the BOL energy that meets the POI requirement in the design year — replaces the manual '
                           'BOL step-up loop.')
inp = state.inputs()
res = engine.resolve(inp)
life = int(inp['years'])

c1, c2 = st.columns([1, 1.3], gap='medium')
with c1.container(border=True):
    st.markdown('**1 · Design approach**')
    mode = st.radio('Approach', ['Overbuild', 'Augmentation (v2)'], horizontal=True, label_visibility='collapsed')
    if mode != 'Overbuild':
        st.info('Augmentation (adding containers in later years) is planned for version 2 of the tool.')
        st.stop()
    st.caption('Install enough BOL energy on day 1 to meet the POI energy requirement up to design year N.')
    st.markdown('**2 · Overbuild settings**')
    a, b = st.columns(2)
    N = a.number_input('Design year N', min_value=0, max_value=life, value=life, step=1,
                       help='Year counted from 0 (Year 0 = BOL), as on the Summary and RTE sheets.')
    ui.readonly('Required energy at POI', f'{inp["energy_mwh"]:.2f}', 'MWh', container=b)
    step = st.selectbox('Search step', [sizing.STEP_CONTAINER, sizing.STEP_1MWH, sizing.STEP_EXACT],
                        format_func={sizing.STEP_CONTAINER: f'One whole container ({res.container_mwh:.3f} MWh) — recommended',
                                     sizing.STEP_1MWH: '1 MWh steps (manual method)',
                                     sizing.STEP_EXACT: 'Exact minimum BOL'}.get)
    a, b = st.columns(2)
    start = a.number_input('Start BOL (MWh)', min_value=0.0, value=0.0, step=1.0)
    stop = b.number_input('Max BOL — stop (MWh)', min_value=1.0, value=max(500.0, inp['energy_mwh'] * 5), step=10.0)
    blockers = list(res.issues)
    if not inp['energy_mwh']:
        blockers.append('Energy at POI is 0')
    for x in blockers:
        st.error(x)
    if st.button('⟳ Run overbuild sizing', type='primary', disabled=bool(blockers)):
        st.session_state['sizing'] = sizing.overbuild(inp, res, int(N), step, start, stop)
        st.session_state['sizing_hash'] = state.ihash()

with c2.container(border=True):
    st.markdown('**How the loop works**')
    st.markdown(f"""
1. Set BOL = start value; containers = ROUNDUP(BOL ÷ {res.container_mwh:.3f})
2. Run the BirdsEye chain for year N: BOL × SOH(N) × DoD × DC RTE × losses − aux × containers, then × safety margin
3. Compare with the required energy: net POI (year N) ≥ {inp['energy_mwh']:g} MWh?
4. If not met → add one step and repeat; stop at the first BOL that passes
5. Check every year 0…N
6. **Apply to Input** writes the BOL into the Input tab and re-runs BirdsEye, Duty Cycle, RTE and Summary
""")

S = st.session_state.get('sizing')
if not S:
    st.stop()
if st.session_state.get('sizing_hash') != state.ihash():
    st.warning('Inputs changed after this sizing run — run the sizing again.')
if not S['ok']:
    st.error(S['message'])
    if S.get('log'):
        ui.table(pd.DataFrame(S['log']))
    st.stop()

N = S['design_year']
k = st.columns(5)
ui.kpi(k[0], 'Containers required', S['containers'], f'× {res.container_mwh:.3f} MWh {res.container_name}')
ui.kpi(k[1], 'BOL to install', f'{S["bol"]:,.3f} MWh', {'container': 'whole containers', '1mwh': '1 MWh steps', 'exact': 'exact minimum'}[S['step']])
ui.kpi(k[2], f'Year-{N} net at POI', f'{S["net_design_year"]:,.2f} MWh',
       f'<span class="ss-good">+{S["margin"]:,.2f} MWh margin · PASS</span>', 'ok')
ui.kpi(k[3], 'All years 0…N', 'PASS' if S['all_years_pass'] else 'CHECK',
       'every year ≥ requirement' if S['all_years_pass'] else 'an earlier year is below requirement', 'ok' if S['all_years_pass'] else 'bad')
ui.kpi(k[4], 'Iterations', S['iterations'], 'automatic (was manual)')

st.write('')
c1, c2 = st.columns([1, 1.1], gap='medium')
log = pd.DataFrame(S['log'])
ycol = f'Net_POI_year_{N}'
with c1.container(border=True):
    st.markdown(f'**Iterations — year-{N} net energy vs BOL**')
    ui.line_chart(log.rename(columns={ycol: f'Year-{N} net POI'}), 'BOL_MWh', [f'Year-{N} net POI'], y_title='MWh',
                  rule=inp['energy_mwh'], rule_label=f'Required {inp["energy_mwh"]:g} MWh', height=280)
    with st.expander('Iteration log', expanded=False):
        ui.table(log, dec=3)
with c2.container(border=True):
    st.markdown(f'**Year-by-year check at {S["bol"]:,.3f} MWh**')
    yr = pd.DataFrame(S['yearly'])
    ui.line_chart(yr, 'Year', ['Net_POI_after_safety'], names=['Net POI after safety'], rule=inp['energy_mwh'],
                  rule_label=f'{inp["energy_mwh"]:g} MWh', height=280)
    if st.button('✓ Apply to Input & run all tabs', type='primary'):
        inp['bol_mwh'] = float(S['bol'])
        st.session_state.pop('w_bol_mwh', None)
        st.session_state['confirmed_hash'] = state.ihash()
        state.run()
        st.session_state['sizing_hash'] = state.ihash()
        st.success(f'BOL set to {S["bol"]:,.3f} MWh and all tabs recalculated.')
