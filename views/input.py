"""Input tab — Excel 'Input' sheet."""
import math

import pandas as pd
import streamlit as st

from core import data as lib
from core import engine, state, ui

ui.header('Input', 'Project, equipment, loss and safety assumptions. Equipment lists come from the Data Collection '
                   'libraries; choose “Custom” to enter your own values.')
inp = state.inputs()
CUSTOM_C = '➕ Custom container'
CUSTOM_P = '➕ Custom PCS'
conts, pcss = lib.containers(), lib.pcs()

c1, c2, c3 = st.columns(3, gap='medium')

# ---------------------------------------------------------------- project details (Input!C6:D16)
with c1.container(border=True):
    st.markdown('**Project details**')
    state.text('Project name', 'project_name')
    a, b = st.columns(2)
    state.number('Project life (years)', 'years', integer=True, min_value=1, max_value=40, container=a)
    state.number('Days per year', 'days_per_year', integer=True, min_value=1, max_value=366, container=b)
    a, b = st.columns(2)
    state.number('Power at POI (MW)', 'power_mw', fmt='%.2f', min_value=0.0, step=0.5, container=a)
    state.number('Energy at POI (MWh)', 'energy_mwh', fmt='%.2f', min_value=0.0, step=1.0, container=b)
    d_hours = inp['energy_mwh'] / inp['power_mw'] if inp['power_mw'] else 0
    d_crate = inp['power_mw'] / inp['energy_mwh'] if inp['energy_mwh'] else 0
    a, b = st.columns(2)
    ui.readonly('No. of hours (MWh ÷ MW)', f'{d_hours:.2f}', 'h', container=a)
    ui.readonly('C-rate (MW ÷ MWh)', f'{d_crate:.3f}', 'C', container=b)
    a, b = st.columns(2)
    state.number('POI voltage (kV)', 'poi_kv', fmt='%.1f', min_value=0.0, step=1.0, container=a)
    state.number('Cycles per day', 'cycles_per_day', fmt='%.2f', min_value=0.01, step=0.05, container=b,
                 help='Also selects the SOH-curve group in the library (Data_collection row 3).')
    state.number('BOL nameplate energy (MWh)', 'bol_mwh', fmt='%.3f', min_value=0.0, step=1.0,
                 help='Beginning-of-life energy installed. Use the Design Sizing tab (Overbuild) to find it automatically.')

# ---------------------------------------------------------------- equipment selection (Input!J7:K14)
with c2.container(border=True):
    st.markdown('**Equipment selection**')
    opts = conts['model'].tolist() + [CUSTOM_C]
    if inp.get('container_source') == 'custom':
        inp['container_model'] = CUSTOM_C
    sel = state.select('Container (from Data Collection)', 'container_model', opts,
                       fmt=lambda m: m if m == CUSTOM_C else f'{m} · {conts.set_index("model").loc[m, "mwh"]:.3f} MWh')
    if sel == CUSTOM_C:
        inp['container_source'] = 'custom'
        state.text('Custom container name', 'container_custom_name')
        state.number('Rating per container (MWh)', 'container_custom_mwh', fmt='%.3f', min_value=0.0, step=0.1)
        cmwh = inp.get('container_custom_mwh') or 0
    else:
        inp['container_source'] = 'library'
        cmwh = float(conts.set_index('model').loc[sel, 'mwh'])
        ui.readonly('Rating per container', f'{cmwh:.3f}', 'MWh', kind='lib')
    n_c = math.ceil(round(inp['bol_mwh'] / cmwh, 9)) if cmwh else 0
    ui.readonly('No. of containers = ROUNDUP(BOL ÷ rating)', f'{n_c}', 'units')
    st.divider()
    popts = pcss['model'].tolist() + [CUSTOM_P]
    if inp.get('pcs_source') == 'custom':
        inp['pcs_model'] = CUSTOM_P
    psel = state.select('PCS (from Data Collection)', 'pcs_model', popts,
                        fmt=lambda m: m if m == CUSTOM_P else f'{m} · {pcss.set_index("model").loc[m, "mva"]:.2f} MVA')
    if psel == CUSTOM_P:
        inp['pcs_source'] = 'custom'
        state.text('Custom PCS name', 'pcs_custom_name')
        state.number('PCS rating (MVA)', 'pcs_custom_mva', fmt='%.2f', min_value=0.0, step=0.1)
    else:
        inp['pcs_source'] = 'library'
        ui.readonly('PCS rating', f'{float(pcss.set_index("model").loc[psel, "mva"]):.2f}', 'MVA', kind='lib')
    ui.readonly('Oversize ratio (BOL ÷ POI energy)', f'{(inp["bol_mwh"] / inp["energy_mwh"]) if inp["energy_mwh"] else 0:.3f}', '×')

# ---------------------------------------------------------------- safety, EoL, aux (Input!C28:D36)
with c3.container(border=True):
    st.markdown('**Safety & end-of-life**')
    a, b = st.columns(2)
    state.number('Safety margin factor', 'safety_margin', fmt='%.3f', min_value=0.0, max_value=1.0, step=0.01, container=a)
    state.number('EoL (fraction of BoL POI)', 'eol_fraction', fmt='%.2f', min_value=0.0, max_value=1.0, step=0.05, container=b)
    a, b = st.columns(2)
    state.number('Depth of discharge', 'dod', fmt='%.3f', min_value=0.0, max_value=1.0, step=0.01, container=a)
    state.number('DC RTE', 'dc_rte', fmt='%.3f', min_value=0.0, max_value=1.0, step=0.01, container=b)
    st.markdown('**Auxiliary assumptions**')
    state.number('Aux_kWh_per_Day (kWh/day)', 'aux_kwh_per_day', fmt='%.1f', min_value=0.0, step=1.0,
                 help='BirdsEye converts this to MWh per cycle: kWh/day ÷ 1000 ÷ cycles/day × no. of containers.')
    state.number('Site-level aux (kWh/day)', 'site_aux_kwh_per_day', fmt='%.1f', min_value=0.0, step=1.0)

# ---------------------------------------------------------------- SOH curve
with st.container(border=True):
    st.markdown('**SOH curve**')
    src = st.radio('SOH curve source', ['Library', 'Custom'], horizontal=True, key='w_soh_src',
                   index=0 if inp.get('soh_source') != 'custom' else 1)
    life = int(inp['years'])
    if src == 'Library':
        inp['soh_source'] = 'library'
        a, b, c = st.columns(3)
        a.text_input('Cycles per day (from Project details)', value=f'{inp["cycles_per_day"]:g}', disabled=True,
                     key=f'cpd_show_{inp["cycles_per_day"]}')
        crates = lib.c_rate_options(inp['cycles_per_day'])
        state.select('C-rate (Dropdown Data)', 'soh_c_rate', crates, fmt=lambda v: f'{v:g}', container=b)
        vendors = lib.vendor_options(inp['cycles_per_day'], inp['soh_c_rate']) if inp.get('soh_c_rate') is not None else []
        state.select('Vendor (Dropdown Data)', 'soh_vendor', vendors, container=c)
        if not crates:
            st.warning(f'No library SOH curve for {inp["cycles_per_day"]:g} cycles/day. Available groups: '
                       f'{", ".join(f"{g:g}" for g in lib.cycle_groups())}. Change cycles per day or use a Custom curve.')
        curve, _ = lib.lookup_curve(inp['cycles_per_day'], inp.get('soh_c_rate') or 0, inp.get('soh_vendor')) if vendors else ({}, None)
        if curve:
            prev = pd.DataFrame({'Year': list(range(life + 1)), 'SOH': [curve.get(y) for y in range(life + 1)]})
            missing = prev['SOH'].isna().sum()
            st.dataframe(prev.set_index('Year').T.map(lambda v: '—' if pd.isna(v) else f'{v * 100:.2f}%'),
                         use_container_width=True)
            if missing:
                st.warning(f'{missing} year(s) have no SOH in this curve — those rows will show “SOH NOT PROVIDED”.')
    else:
        inp['soh_source'] = 'custom'
        cur = inp.get('soh_custom') or {}
        if not cur:  # start from the library curve when available
            curve, _ = lib.lookup_curve(inp['cycles_per_day'], inp.get('soh_c_rate') or 0, inp.get('soh_vendor'))
            cur = {str(k): v for k, v in curve.items()} or {'0': 1.0}
        df = pd.DataFrame({'Year': list(range(life + 1)),
                           'SOH (%)': [None if cur.get(str(y)) is None else round(cur[str(y)] * 100, 6) for y in range(life + 1)]})
        st.caption(f'Table generated from project life: Years 0–{life} ({life + 1} rows). Paste a column from a vendor sheet or type values.')
        ed = st.data_editor(df, hide_index=True, use_container_width=True, disabled=['Year'], key=f'soh_editor_{life}',
                            column_config={'SOH (%)': st.column_config.NumberColumn('SOH (%)', min_value=0.0, max_value=100.0, format='%.4f')})
        inp['soh_custom'] = {str(int(y)): (None if pd.isna(v) else float(v) / 100) for y, v in zip(ed['Year'], ed['SOH (%)'])}
        vals = [v for v in inp['soh_custom'].values() if v is not None]
        if any(b > a + 1e-12 for a, b in zip(vals, vals[1:])):
            st.warning('SOH increases in at least one year — please check the curve.')

# ---------------------------------------------------------------- losses (Input!C17:D27)
with st.container(border=True):
    st.markdown('**Loss assumptions (efficiency, one-way)**')
    cols = st.columns(5)
    state.number('DC cable', 'eff_dc_cable', min_value=0.0, max_value=1.0, step=0.001, container=cols[0])
    state.number('PCS', 'eff_pcs', min_value=0.0, max_value=1.0, step=0.001, container=cols[1])
    state.number('MV transformer', 'eff_mv_tx', min_value=0.0, max_value=1.0, step=0.001, container=cols[2])
    state.number('LV cable', 'eff_lv_cable', min_value=0.0, max_value=1.0, step=0.001, container=cols[3])
    state.number('MV cable', 'eff_mv_cable', min_value=0.0, max_value=1.0, step=0.001, container=cols[4])
    cols = st.columns(5)
    ui.readonly('AC cable losses = LV × MV', f'{inp["eff_lv_cable"] * inp["eff_mv_cable"]:.6f}', container=cols[0])
    state.number('MV busbar', 'eff_mv_busbar', min_value=0.0, max_value=1.0, step=0.001, container=cols[1])
    state.number('HV transformer', 'eff_hv_tx', min_value=0.0, max_value=1.0, step=0.001, container=cols[2])
    ui.readonly('GSU = MV busbar × HV TX', f'{inp["eff_mv_busbar"] * inp["eff_hv_tx"]:.6f}', container=cols[3])
    state.number('HV line (tie-line calc)', 'eff_hv_line', min_value=0.0, max_value=1.0, step=0.001, container=cols[4])


# ---------------------------------------------------------------- summarize / confirm / run
def checks(r):
    out = []
    d = engine.derived(inp, r.container_mwh)
    out.append(('g' if engine.efficiencies_valid(inp, d) else 'r', 'All efficiencies within 0–1' if engine.efficiencies_valid(inp, d) else 'An efficiency is outside 0–1'))
    have = [y for y in range(int(inp['years']) + 1) if r.soh.get(y) is not None]
    out.append(('g' if len(have) == int(inp['years']) + 1 else 'y', f'SOH values for {len(have)} of {int(inp["years"]) + 1} years'))
    if r.container_mwh:
        out.append(('g', f'BOL ÷ container rating = {inp["bol_mwh"] / r.container_mwh:.3f} → {d["n_containers"]} containers'))
    if inp['bol_mwh'] <= 0:
        out.append(('y', 'BOL is 0 — use Design Sizing (Overbuild) to find it'))
    if not inp['power_mw'] or not inp['energy_mwh']:
        out.append(('r', 'Power and energy at POI are required'))
    for i in r.issues:
        out.append(('r', i))
    return out


@st.dialog('Review inputs before running', width='large')
def review():
    r = engine.resolve(inp)
    d = engine.derived(inp, r.container_mwh)
    st.caption(f'{inp["project_name"]} · prepared by {st.session_state["user"]["email"]}')
    a, b, c = st.columns(3)
    a.markdown('**Project**')
    a.table(pd.DataFrame([('Project name', inp['project_name']), ('Life / days', f'{inp["years"]} yr · {inp["days_per_year"]} d'),
                          ('POI', f'{inp["power_mw"]:g} MW · {inp["energy_mwh"]:g} MWh · {inp["poi_kv"]:g} kV'),
                          ('Hours · C-rate', f'{d["hours"]:.2f} h · {d["c_rate"]:.3f}'), ('Cycles per day', f'{inp["cycles_per_day"]:g}'),
                          ('BOL nameplate', f'{inp["bol_mwh"]:.3f} MWh')], columns=['Item', 'Value']).set_index('Item'))
    b.markdown('**Equipment**')
    b.table(pd.DataFrame([('Container', f'{r.container_name} · {r.container_mwh:.3f} MWh'), ('No. of containers', d['n_containers']),
                          ('PCS', f'{r.pcs_name} · {r.pcs_mva:.2f} MVA'), ('Oversize ratio', f'{d["oversize_ratio"]:.3f}'),
                          ('SOH curve', r.soh_label),
                          ('SOH Yr 0 → Yr N', f'{ui.pct(r.soh.get(0))} → {ui.pct(r.soh.get(int(inp["years"])))}')],
                         columns=['Item', 'Value']).astype(str).set_index('Item'))
    c.markdown('**Losses · aux · safety**')
    c.table(pd.DataFrame([('DC cable · PCS', f'{inp["eff_dc_cable"]} · {inp["eff_pcs"]}'),
                          ('MV TX · AC cable', f'{inp["eff_mv_tx"]} · {d["eff_ac_cable"]:.6f}'),
                          ('GSU · HV line', f'{d["eff_gsu"]:.6f} · {inp["eff_hv_line"]}'), ('One-way chain', ui.pct(d['eta_chain'])),
                          ('Aux kWh/day · site', f'{inp["aux_kwh_per_day"]:g} · {inp["site_aux_kwh_per_day"]:g}'),
                          ('Aux per cycle (calc)', f'{d["aux_per_cycle"]:.4f} MWh'),
                          ('Safety · EoL', f'{inp["safety_margin"]} · {inp["eol_fraction"]}'), ('DoD · DC RTE', f'{inp["dod"]} · {inp["dc_rte"]}')],
                         columns=['Item', 'Value']).set_index('Item'))
    ch = checks(r)
    ui.pills(ch)
    blocking = any(s == 'r' for s, _ in ch)
    x, y = st.columns(2)
    if x.button('✎ Edit inputs', use_container_width=True):
        st.rerun()
    if y.button('✓ Confirm & run calculation', type='primary', use_container_width=True, disabled=blocking):
        st.session_state['confirmed_hash'] = state.ihash()
        state.run()
        st.session_state['flash'] = 'Calculation complete — see BirdsEye, Duty Cycle, RTE and Summary.'
        st.rerun()


st.write('')
b1, b2, b3, _ = st.columns([1.2, 1.2, 3, 1.4])
if b1.button('☰ Summarize inputs', type='primary', use_container_width=True):
    review()
run_ok = state.confirmed()
if b2.button('▶ Run calculation', use_container_width=True, disabled=not run_ok,
             help=None if run_ok else 'Enabled after you confirm the input summary'):
    state.run()
    st.session_state['flash'] = 'Calculation complete.'
    st.rerun()
b3.caption('Run is enabled after you confirm the summary.' if not run_ok else '✓ Inputs confirmed.')
msg = st.session_state.pop('flash', None)
if msg:
    st.success(msg)
