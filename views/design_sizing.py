"""Design Sizing — BOL design | Overbuild | Augmentation (v2)."""
import pandas as pd
import streamlit as st

from core import chart_svg as C
from core import engine, sizing, state, ui
from core.frames import downloads, show
from core.rte_views import card, kpis, legend


# ---- self-contained fallbacks: work even if core/sizing.py in the repo is an older version
def _life_profile(inp, res, bol):
    req = float(inp['energy_mwh'])
    rows = []
    for y in range(0, int(inp['years']) + 1):
        v, _ = engine.net_poi_year(inp, res, bol, y)
        rows.append({'Year': y, 'Net_POI_after_safety': v, 'Vs_requirement': None if v is None else v - req,
                     'Pass': v is not None and v >= req - 1e-9})
    first = next((x['Year'] for x in rows if not x['Pass']), None)
    return {'life': rows, 'first_below': first, 'years_meeting': sum(x['Pass'] for x in rows),
            'net_last_year': rows[-1]['Net_POI_after_safety'], 'shortfall_last_year': rows[-1]['Vs_requirement']}


def _bol_design(inp, res, step, start, stop):
    out = sizing.overbuild(inp, res, 0, step, start, stop)
    if out.get('ok'):
        out.update(_life_profile(inp, res, out['bol']), basis='bol')
    return out


life_profile = getattr(sizing, 'life_profile', _life_profile)
bol_design = getattr(sizing, 'bol_design', _bol_design)
_old = [f for f, ok in (('core/sizing.py', hasattr(sizing, 'life_profile')),
                        ('core/engine.py', hasattr(engine.Result, 'design_check'))) if not ok]

ui.header('Design Sizing', 'Find the BOL energy for the chosen design approach — replaces the manual BOL step-up loop.')
if _old:
    st.warning('Out-of-date file(s) in the GitHub repo: **' + ', '.join(_old) + '** — upload the new version into that folder, '
               'then Reboot the app. This page still works; Summary/BirdsEye need the new core/engine.py.')
inp = state.inputs()
res = engine.resolve(inp)
life = int(inp['years'])
req = float(inp['energy_mwh'] or 0)
APPROACHES = ['BOL design', 'Overbuild', 'Augmentation (v2)']
DESC = {'BOL design': 'Meet the required energy in **Year 0**. Later years follow the SOH curve and may fall below.',
        'Overbuild': 'Install enough on day 1 to meet the required energy up to **design year N**.',
        'Augmentation (v2)': 'Add containers in later years. Logic to be defined in version 2.'}
STEP_LABEL = {sizing.STEP_CONTAINER: f'One whole container ({res.container_mwh:.3f} MWh) — recommended',
              sizing.STEP_1MWH: '1 MWh steps (manual method)', sizing.STEP_EXACT: 'Exact minimum BOL'}

c1, c2 = st.columns([1.1, 1], gap='medium')
with c1.container(border=True):
    st.markdown('**1 · Design approach**')
    saved = {'bol': 'BOL design', 'overbuild': 'Overbuild'}.get(inp.get('design_basis'), 'BOL design')
    mode = st.radio('Design approach', APPROACHES, index=APPROACHES.index(saved), horizontal=True, label_visibility='collapsed',
                    key='ds_mode')
    st.caption(DESC[mode].replace('**', ''))
    if mode == 'Augmentation (v2)':
        st.info('Augmentation (adding containers in later years) is planned for version 2 of the tool.')
        st.stop()
    st.markdown(f'**2 · {mode} settings**')
    a, b = st.columns(2)
    if mode == 'BOL design':
        N = 0
        ui.readonly('Design year', 'Year 0 (BOL) — fixed', kind='auto', container=a)
    else:
        N = int(a.number_input('Design year N', min_value=0, max_value=life, value=int(inp.get('design_year') or life), step=1,
                               help='Year counted from 0 (Year 0 = BOL), as on the Summary and RTE sheets.'))
    ui.readonly('Required energy at POI', f'{req:.2f}', 'MWh', kind='user', container=b)
    step = st.selectbox('Search step', list(STEP_LABEL), format_func=STEP_LABEL.get)
    a, b = st.columns(2)
    start = a.number_input('Start BOL (MWh)', min_value=0.0, value=0.0, step=1.0)
    stop = b.number_input('Max BOL — stop (MWh)', min_value=1.0, value=float(max(500.0, req * 5)), step=10.0)
    blockers = list(res.issues) + (['Energy at POI is 0'] if not req else [])
    for x in blockers:
        st.error(x)
    if st.button(f'⟳ Run {mode} sizing', type='primary', disabled=bool(blockers)):
        if mode == 'BOL design':
            S = bol_design(inp, res, step, start, stop)
        else:
            S = sizing.overbuild(inp, res, N, step, start, stop)
            if S.get('ok'):
                S.update(life_profile(inp, res, S["bol"]), basis="overbuild")
        if S.get('ok'):  # reference: the other approach for the same project
            ref = sizing.overbuild(inp, res, life, step, start, stop) if mode == 'BOL design' else bol_design(inp, res, step, start, stop)
            if ref.get('ok') and 'life' not in ref:
                ref.update(life_profile(inp, res, ref["bol"]))
            S['ref'] = ref if ref.get('ok') else None
        S['mode'] = mode
        st.session_state['sizing'] = S
        st.session_state['sizing_hash'] = state.ihash()

with c2.container(border=True):
    st.markdown(f'**How the {mode} loop works**')
    yr = 'Year 0' if mode == 'BOL design' else 'design year N'
    st.markdown(f"""
1. Set BOL = start; containers = ROUNDUP(BOL ÷ {res.container_mwh:.3f})
2. Run the BirdsEye chain for **{yr}**: BOL × SOH × DoD × DC RTE × losses − aux × containers, then × safety margin
3. Compare: net POI ({yr}) ≥ {req:g} MWh?
4. If not met → add one step and repeat; stop at the first BOL that passes
5. {'Show the life profile: first year below the requirement and the Year-' + str(life) + ' shortfall (information — not a failure for this approach)' if mode == 'BOL design' else 'Check every year 0…N'}
6. **Apply to Input** writes the BOL and the design basis (“{mode}”) → BirdsEye, Summary and the Report judge PASS on {'Year 0' if mode == 'BOL design' else 'Years 0…N'}
""")
    S0 = st.session_state.get('sizing')
    if mode == 'BOL design' and S0 and S0.get('mode') == mode and S0.get('ok') and S0.get('first_below') is not None:
        st.warning(f"BOL design: the plant is below {req:g} MWh from **Year {S0['first_below']}**. Use Overbuild (or Augmentation in v2) "
                   'if the requirement must hold over the life.')

S = st.session_state.get('sizing')
if not S or S.get('mode') != mode:
    st.stop()
if st.session_state.get('sizing_hash') != state.ihash():
    st.warning('Inputs changed after this sizing run — run the sizing again.')
if not S['ok']:
    st.error(S['message'])
    if S.get('log'):
        ui.table(pd.DataFrame(S['log']), dec=3)
    st.stop()

N = S['design_year']; L = S['life']; xs = [x['Year'] for x in L]; net = [x['Net_POI_after_safety'] for x in L]
diff = [x['Vs_requirement'] for x in L]; first = S.get('first_below')
step_txt = {'container': 'whole containers', '1mwh': '1 MWh steps', 'exact': 'exact minimum'}[S['step']]
last_col = '#1B7F4B' if net[-1] >= req - 1e-9 else '#b26a00'
tiles = [('Containers required', f"{S['containers']}", f'× {res.container_mwh:.3f} MWh {res.container_name}'),
         ('BOL to install', f"{S['bol']:,.2f} MWh", f"{step_txt} · {'Year 0' if mode == 'BOL design' else f'Year {N}'} sized"),
         (f"Year {N} net at POI (design year)", f"{S['net_design_year']:,.2f} MWh",
          f"<span style='color:#1B7F4B'>{S['margin']:+.2f} MWh · PASS (design basis)</span>"),
         (f'Year {life} net at POI', f'{net[-1]:,.2f} MWh',
          f"<span style='color:{last_col}'>{diff[-1]:+.2f} MWh ({(net[-1] / req - 1) * 100:+.1f}%)"
          + (f' · below from Year {first}' if first is not None else ' · meets every year') + '</span>')]
show(kpis(tiles), height=110)

g1, g2 = st.columns(2, gap='medium')
svg1 = C.lines_ref(xs, [('Net POI after safety', net, C.NET)], 'MWh per cycle', lambda v, d=0: f'{v:,.{d}f}',
                   refs=[(f'Required {req:g}', req, C.ELEC)], mark=(N,) if mode == 'Overbuild' else ())
take1 = (f"Year 0 meets {req:g} MWh ({diff[0]:+.2f}); degradation takes the plant below the requirement from Year {first}, ending at {net[-1]:.2f} MWh in Year {life}."
         if mode == 'BOL design' and first is not None else
         f"Net POI after safety meets {req:g} MWh in {S['years_meeting']} of {life + 1} years" + (f'; below from Year {first}.' if first is not None else '.'))
with g1:
    show(card(f'Energy at the POI over life — {mode}', f'Net POI after safety per cycle at BOL {S["bol"]:,.2f} MWh, Years 0–{life}', svg1,
              legend([('Net POI after safety', C.NET, 1), ('Required energy', C.ELEC, 1)]), take1))
    downloads('Sizing_life_profile', pd.DataFrame(L), svg1)
svg2 = C.bars(xs, diff, lambda v, d=1: f'{v:+,.{d}f}', 'MWh vs requirement', mark=(N,) if mode == 'Overbuild' else ())
with g2:
    show(card('Headroom / shortfall per year', f'Net POI after safety − {req:g} MWh · red = below requirement' + (' (expected for a BOL design)' if mode == 'BOL design' else ''),
              svg2, legend([('Headroom', C.GREEN, 0), ('Shortfall', C.ELEC, 0)]),
              (f"Largest shortfall {min(diff):.2f} MWh ({min(diff) / req * 100:.1f}% of the requirement). Augmentation (v2) would add containers to close it."
               if min(diff) < 0 else f"Smallest headroom {min(diff):+.2f} MWh — this year sets the sizing.")))
    downloads('Sizing_headroom', pd.DataFrame({'Year': xs, 'Vs requirement (MWh)': diff}), svg2)

h1, h2 = st.columns(2, gap='medium')
ref = S.get('ref')
with h1.container(border=True):
    other = 'Overbuild (Year ' + str(life) + ')' if mode == 'BOL design' else 'BOL design (Year 0)'
    this = 'BOL design (Year 0)' if mode == 'BOL design' else f'Overbuild (Year {N})'
    st.markdown(f'**{this} vs {other}** — same project, same assumptions')
    if ref:
        cmp_df = pd.DataFrame([
            ('Containers', S['containers'], ref['containers']), ('BOL (MWh)', S['bol'], ref['bol']),
            ('Year 0 net POI (MWh)', net[0], ref['life'][0]['Net_POI_after_safety']),
            (f'Year {life} net POI (MWh)', net[-1], ref['life'][-1]['Net_POI_after_safety']),
            ('Years meeting requirement', S['years_meeting'], ref['years_meeting']),
            ('Over-capacity ratio (BOL ÷ requirement)', S['bol'] / req, ref['bol'] / req)], columns=['Metric', this, other])
        st.dataframe(cmp_df, hide_index=True, use_container_width=True,
                     column_config={this: st.column_config.NumberColumn(this, format='%.2f'), other: st.column_config.NumberColumn(other, format='%.2f')})
        st.caption('Reference only — switch the approach above to size it.')
    else:
        st.caption('The other approach could not be sized within the stop value.')
with h2.container(border=True):
    st.markdown('**Iteration log**')
    log = pd.DataFrame(S['log'])
    ui.table(log.tail(8), dec=3)
    a, b = st.columns(2)
    if a.button('✓ Apply to Input & run all tabs', type='primary', use_container_width=True):
        inp['bol_mwh'] = float(S['bol'])
        inp['design_basis'] = 'bol' if mode == 'BOL design' else 'overbuild'
        inp['design_year'] = int(N)
        st.session_state.pop('w_bol_mwh', None)
        st.session_state['confirmed_hash'] = state.ihash()
        state.run()
        st.session_state['sizing_hash'] = state.ihash()
        st.success(f'BOL set to {S["bol"]:,.3f} MWh · design basis “{mode}” saved · all tabs recalculated.')
    b.download_button('⤓ Export sizing log', log.to_csv(index=False), file_name='Sizing_log.csv', use_container_width=True)
