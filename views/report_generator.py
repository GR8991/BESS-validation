"""Report Generator — 5-step wizard → SunStripe BESS Sizing Report (Word/PDF) + 2-sheet preliminary SLD."""
import os

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core import elec_design as E
from core import report_spec as RS
from core import state, ui
from core import vendor_docs as V

ui.header('Report Generator', 'Five steps before the report is generated. Every answer is shown on the review page before you click Generate.')
r = state.result()
if r is None:
    st.stop()
inp = r.inp
user = (st.session_state.get('user') or {}).get('name', '')

# ------------------------------------------------------------------ state
sig = (inp['project_name'], inp['power_mw'], inp['energy_mwh'])
if st.session_state.get('rw_sig') != sig or 'rw' not in st.session_state:
    st.session_state['rw'] = RS.wizard_defaults(r, user)
    st.session_state['rw_sig'] = sig
    st.session_state['rw_step'] = 1
    for k in ('rw_docs', 'rw_design', 'report_out'):
        st.session_state.pop(k, None)
W = st.session_state['rw']
step = st.session_state.get('rw_step', 1)
STEPS = [('1 · Project', 'Location & capacity'), ('2 · Interconnection', 'Existing plant / substation'), ('3 · Document control', 'Revisions & sign-off'),
         ('4 · Equipment & design', 'Vendor docs or manual'), ('5 · Review & generate', 'Summary → PDF / Word / SLD')]

st.html('<style>.rw-steps{display:flex;gap:6px;margin:0 0 12px}.rw-st{flex:1;border-radius:8px;padding:7px 10px;background:#f0f2f6;font-size:12.5px;color:#666}'
        '.rw-st b{display:block;font-size:13.5px;color:#262730}.rw-st.on{background:#fff6f3;border:2px solid #F92B00}.rw-st.done{background:#e9f6ee}'
        '.rw-prev{border:1px dashed #F92B00;border-radius:8px;padding:9px 12px;background:#fffaf8;font-size:13.5px;margin:8px 0}'
        '.rw-prev small{color:#999;display:block;font-size:11px;text-transform:uppercase;letter-spacing:.5px}</style>'
        '<div class="rw-steps">' + ''.join(f'<div class="rw-st {"on" if i == step else "done" if i < step else ""}"><b>{"✓ " if i < step else ""}{a}</b>{b}</div>'
                                           for i, (a, b) in enumerate(STEPS, 1)) + '</div>')


def go(n):
    st.session_state['rw_step'] = n
    st.rerun()


def nav(back=True, nxt=None, ok=True):
    a, b, _ = st.columns([1, 2, 4])
    if back and a.button('← Back', key=f'rw_back_{step}'):
        go(step - 1)
    if nxt and b.button(nxt, type='primary', key=f'rw_next_{step}', disabled=not ok):
        go(step + 1)


# widget helpers bound to W
def T(label, k, c=st, **kw):
    W[k] = c.text_input(label, value=str(W.get(k) or ''), key=f'rwk_{k}', **kw); return W[k]


def N(label, k, c=st, **kw):
    W[k] = c.number_input(label, value=float(W.get(k) or 0), key=f'rwk_{k}', **kw); return W[k]


def S(label, k, options, c=st, **kw):
    cur = W.get(k); idx = options.index(cur) if cur in options else 0
    W[k] = c.selectbox(label, options, index=idx, key=f'rwk_{k}', **kw); return W[k]


def Rd(label, k, options, c=st, **kw):
    cur = W.get(k); idx = options.index(cur) if cur in options else 0
    W[k] = c.radio(label, options, index=idx, key=f'rwk_{k}', horizontal=True, **kw); return W[k]


def ro(label, value, c=st):
    c.text_input(label, value=value, disabled=True, key=f'rwro_{label}')


def num_of(fields, label):
    import re
    for f in fields or []:
        if f['label'] == label and f.get('value'):
            m = re.search(r'(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)', str(f['value']))
            if m:
                return float(m.group(1).replace(',', ''))
    return None


hv = float(inp['poi_kv'])

# ================================================================== STEP 1
if step == 1:
    c1, c2 = st.columns(2, gap='medium')
    with c1.container(border=True):
        st.markdown('**1 · Project details**')
        a, b = st.columns(2); T('Project name', 'project_name', a); T('Client', 'client', b)
        a, b, c = st.columns(3); T('Site / city', 'site', a); T('Region / state', 'region', b); T('Country', 'country', c)
        a, b, c = st.columns(3); T('Latitude', 'lat', a); T('Longitude', 'lon', b); N('Grid frequency (Hz)', 'frequency', c, min_value=50.0, max_value=60.0, step=10.0)
        a, b, c = st.columns(3); N('Max ambient (°C)', 'amb_max', a, step=1.0); N('Min ambient (°C)', 'amb_min', b, step=1.0); N('Altitude (m)', 'altitude', c, step=10.0)
        a, b = st.columns(2); T('Primary application', 'application', a); T('Secondary application', 'application2', b)
    with c2.container(border=True):
        st.markdown('**Capacity — from the Input tab** (not editable here)')
        a, b, c = st.columns(3)
        ro('Power at POI (MW)', f"{inp['power_mw']:g}", a); ro('Energy at POI (MWh)', f"{inp['energy_mwh']:g}", b); ro('Duration (h)', f"{r.d['hours']:.2f}", c)
        a, b, c = st.columns(3)
        ro('Project life (years)', f"{inp['years']}", a); ro('POI voltage (kV)', f"{hv:g}", b); N('Power factor at POI', 'pf', c, min_value=0.8, max_value=1.0, step=0.01, format='%.2f')
        dc = r.design_check()
        st.info(f"Design basis from the tool: **{dc['label']}** → {'PASS' if dc['ok'] else 'FAIL'}. Capacity, life and POI voltage come from the Input tab, "
                'so the report always matches the simulation.')
    nav(back=False, nxt='Next: Interconnection →', ok=bool(W['project_name'].strip()))

# ================================================================== STEP 2
elif step == 2:
    c1, c2 = st.columns([1.2, 1], gap='medium')
    with c1.container(border=True):
        st.markdown('**2 · Interconnection**')
        Rd('Is the BESS connecting to an existing plant?', 'existing', ['Yes', 'No'])
        if W['existing'] == 'Yes':
            a, b = st.columns(2); S('Existing plant type', 'plant_type', RS.PLANT_TYPES, a); T('Existing plant name', 'plant_name', b)
            a, b = st.columns(2); N('Existing collector voltage (kV)', 'existing_kv', a, step=0.5)
            N('Existing GSU rating (MVA, 0 = unknown)', 'existing_gsu_mva', b, min_value=0.0, step=5.0)
            st.caption('The BESS feeders land on the existing MV collector bus; the GSU and HV bay are drawn as existing (grey).')
        else:
            Rd('New BESS project substation:', 'sub_kind', ['Standalone BESS', 'Co-located with another facility'])
            if W['sub_kind'] == 'Co-located with another facility':
                a, b = st.columns(2); S('Co-located facility', 'facility_type', RS.PLANT_TYPES, a); T('Facility name', 'facility_name', b)
            st.caption('The tool designs the BESS project substation: MV main breaker, GSU, HV breaker and protection.')
    with c2.container(border=True):
        st.markdown('**Cover page — live preview**')
        ic = RS.interconnection(W, 34.5 if W['existing'] != 'Yes' else float(W['existing_kv'] or 34.5), hv)
        st.html(f'<div class="rw-prev"><small>Cover subtitle</small>{ic["cover_sub"]}</div><div class="rw-prev"><small>Interconnection (cover table)</small>{ic["table"]}</div>')
    ok = (W['existing'] != 'Yes' or W['plant_name'].strip()) and (W['existing'] == 'Yes' or W['sub_kind'] == 'Standalone BESS' or W['facility_name'].strip())
    if not ok:
        st.caption('Enter the plant / facility name to continue.')
    nav(nxt='Next: Document control →', ok=bool(ok))

# ================================================================== STEP 3
elif step == 3:
    c1, c2 = st.columns([1, 1.2], gap='medium')
    with c1.container(border=True):
        st.markdown('**3 · Document control**')
        a, b, c = st.columns(3); T('Report number', 'report_number', a); T('Revision', 'report_rev', b); T('Date', 'date', c)
        a, b, c = st.columns(3); S('Status', 'status', RS.STATUS, a); S('Classification', 'classification', ['Confidential', 'Internal', 'Public'], b)
        T('SLD revision', 'sld_rev', c)
        T('SLD drawing number', 'sld_number')
        for who in ('prepared', 'reviewed', 'approved'):
            a, b = st.columns([1.3, 1]); T(f'{who.capitalize()} by — name', who, a); T('Role', f'{who}_role', b)
    with c2.container(border=True):
        st.markdown('**Revision history**')
        df = pd.DataFrame(W['revisions'], columns=['Rev', 'Date', 'Description', 'Prepared', 'Reviewed', 'Approved'])
        ed = st.data_editor(df, num_rows='dynamic', hide_index=True, use_container_width=True, key='rw_revs')
        if ed is not None:
            W['revisions'] = pd.DataFrame(ed).fillna('').astype(str).to_dict('records')
        st.caption('Add a row for each issue. The current revision should be the last row.')
    nav(nxt='Next: Equipment & design →', ok=bool(W['report_number'].strip() and W['sld_number'].strip()))

# ================================================================== STEP 4
elif step == 4:
    docs = st.session_state.get('rw_docs') or []
    c1, c2 = st.columns([1, 1.6], gap='medium')
    with c1.container(border=True):
        st.markdown('**4a · Vendor documents**')
        Rd('Do you have vendor documents (datasheets / specifications)?', 'has_docs', ['Yes', 'No'])
        if W['has_docs'] == 'Yes':
            W['n_docs'] = int(st.number_input('How many documents?', 1, 10, int(W.get('n_docs') or 1), key='rwk_n_docs'))
            ups = []
            for i in range(W['n_docs']):
                a, b = st.columns([2, 1])
                f = a.file_uploader(f'Document {i + 1}', type=['pdf', 'docx', 'txt'], key=f'rw_up_{i}')
                kind = b.selectbox('Type', V.TYPES, key=f'rw_type_{i}_{f.name if f is not None else ""}', index=V.TYPES.index(V.guess_type(f.name)) if f is not None else 0)
                if f is not None:
                    ups.append((f.name, f.getvalue(), kind))
            if st.button('🔍 Read documents', type='primary', disabled=not ups):
                out = []
                for name, data, kind in ups:
                    try:
                        out.append(V.extract(name, data, kind))
                    except Exception as e:
                        out.append({'name': name, 'type': kind, 'pages': 0, 'chars': 0, 'fields': [], 'note': f'Could not read: {e}'})
                st.session_state['rw_docs'] = docs = out
            for k, x in enumerate(docs):
                with st.expander(f"{x['name']} — {x['type']} · {sum(1 for f in x['fields'] if f['value'])}/{len(x['fields'])} found", expanded=True):
                    if x.get('note'): st.warning(x['note'])
                    if x['fields']:
                        e = st.data_editor(pd.DataFrame(x['fields']), hide_index=True, use_container_width=True, disabled=['label', 'page'], key=f'rw_ext_{k}',
                                           column_config={'label': st.column_config.Column('Field'), 'value': st.column_config.TextColumn('Value (edit if wrong)'),
                                                          'page': st.column_config.NumberColumn('Page', format='%d')})
                        if e is not None:
                            x['fields'] = pd.DataFrame(e).fillna('').to_dict('records')
            if docs:
                st.caption('Read by text search (no AI). Blank values were not found — type them in. Battery doc → Section 3; PCS doc → Section 5.')
        else:
            st.session_state['rw_docs'] = docs = []
            st.caption('No documents: freeze the equipment on the right. Sections 3 and 5 are left out of the report.')

    bdoc = next((x for x in docs if x['type'] == 'Battery'), None); pdoc = next((x for x in docs if x['type'] == 'PCS'), None)
    tdoc = next((x for x in docs if x['type'] == 'MV transformer'), None)
    with c2.container(border=True):
        st.markdown('**4b · Freeze the equipment → electrical design**')
        n_cont = int(r.d['n_containers']); cmwh = float(r.res.container_mwh)
        a, b = st.columns(2)
        ro('Battery container (from Input)', f'{r.res.container_name} · {cmwh:.3f} MWh', a); ro('Containers (from Design Sizing / Input)', f'{n_cont}', b)
        dk = num_of(bdoc and bdoc['fields'], 'Container energy')
        if dk and abs(dk / 1000 - cmwh) > 0.005:
            st.warning(f'The battery document gives {dk:,.0f} kWh per container, but the Input tab uses {cmwh * 1000:,.0f} kWh. Update the Input tab if the document is right.')
        if not W.get('pcs_kva'):
            W['pcs_kva'] = num_of(pdoc and pdoc['fields'], 'Rated power') or round(float(r.res.pcs_mva) * 1000, 0)
        if not W.get('tx_kva'):
            W['tx_kva'] = num_of(tdoc and tdoc['fields'], 'Rated power') or 2 * W['pcs_kva']
        a, b = st.columns(2)
        N('PCS rating (kVA)', 'pcs_kva', a, min_value=100.0, step=100.0, format='%.0f')
        N('MV transformer rating (kVA)', 'tx_kva', b, min_value=100.0, step=250.0, format='%.0f')
        a, b, c = st.columns(3)
        N('MV TX primary (kV)', 'mv_kv', a, min_value=1.0, step=0.5)
        W['lv_v'] = c.selectbox('MV TX secondary (V)', [690, 480, 600, 630, 800], index=[690, 480, 600, 630, 800].index(int(W.get('lv_v') or 690)), key='rwk_lv_v')
        ro('Power factor (step 1)', f"{W['pf']:.2f}", b)
        Rd('MV feeder cable', 'cable_mode', ['750 kcmil (default)', 'Choose size', 'Let the tool choose'])
        a, b, c = st.columns(3)
        W['metal'] = a.selectbox('Conductor', ['Al', 'Cu'], index=['Al', 'Cu'].index(W.get('metal') or 'Al'), format_func={'Al': 'Aluminium', 'Cu': 'Copper'}.get, key='rwk_metal')
        if W['cable_mode'] == 'Choose size':
            S('Cable size', 'cable', E.CABLES, b)
        N('Ampacity derating (%)', 'derate', c, min_value=50.0, max_value=100.0, step=5.0, format='%.0f')
        cable = None if W['cable_mode'] == 'Let the tool choose' else ('750 kcmil' if W['cable_mode'].startswith('750') else W['cable'])
        existing = W['existing'] == 'Yes'
        mv_kv = float(W['existing_kv']) if existing else float(W['mv_kv'])
        Dz = E.design(inp, n_cont, cmwh, W['pcs_kva'] / 1000, W['tx_kva'] / 1000, mv_kv, W['lv_v'] / 1000, hv, float(W['pf']), cable, W['metal'],
                      W['derate'] / 100, existing, W.get('block_fill') == 'keep', float(W.get('existing_gsu_mva') or 0) or None)
        B, F, Sb = Dz['blocks'], Dz['feeders'], Dz['substation']
        st.session_state['rw_design'] = Dz
        st.markdown(f"**Block** = 1 × {W['tx_kva']:,.0f} kVA TX + {B['pcs_per_block']} × {W['pcs_kva']:,.0f} kVA PCS + {B['cont_per_block']} × {cmwh:.3f} MWh "
                    f"= **{B['block_mwh']:.2f} MWh** · **{B['n_blocks']} blocks** · PCS loading {B['pcs_loading'] * 100:.0f} % · "
                    f"block current {F['i_block']:.1f} A")
        for x in B['issues']:
            st.error(x)
        if B['n_blocks'] * B['cont_per_block'] != n_cont:
            extra = B['n_blocks'] * B['cont_per_block'] - n_cont
            st.warning(f"{n_cont} containers do not fill {B['n_blocks']} blocks of {B['cont_per_block']}.")
            choice = st.radio('Block fill', [f'Round up to {n_cont + extra} containers (+{extra}) — re-runs all tabs', f'Keep {n_cont} (some blocks with fewer containers)'],
                              index=1 if W.get('block_fill') == 'keep' else 0, key='rwk_block_fill_r')
            W['block_fill'] = 'keep' if choice.startswith('Keep') else 'round'
            if W['block_fill'] == 'round' and st.button(f'Apply: round up to {n_cont + extra} containers and re-run all tabs'):
                inp['bol_mwh'] = round((n_cont + extra) * cmwh, 6)
                st.session_state.pop('w_bol_mwh', None)
                st.session_state['confirmed_hash'] = state.ihash()
                state.run()
                st.rerun()
    t1, t2 = st.columns(2, gap='medium')
    with t1.container(border=True):
        st.markdown(f"**Cable options** (block current {F['i_block']:.1f} A at {mv_kv:g} kV) — selected: **{F['cable']} {F['metal']} → {F['n_feeders']} feeders**"
                    + (' (tool choice)' if F.get('auto') else ''))
        st.dataframe(pd.DataFrame([{'Cable': o['cable'], 'Ampacity A': o['ampacity'], f"Usable A ({o['derate'] * 100:.0f} %)": round(o['usable']),
                                    'Blocks / feeder': o['blocks_per_feeder'], 'Feeders': o['n_feeders'], 'Max loading': f"{o['loading'] * 100:.0f} %"}
                                   for o in Dz['options']]), hide_index=True, use_container_width=True)
        st.caption('Typical ampacity, 35 kV MV-105, 3 single-core cables direct buried, 90 °C — verify by site thermal study (NEC 310.60 / IEEE 835).')
    with t2.container(border=True):
        st.markdown('**Feeders → MV collector bus**')
        rows = []
        for k, n in enumerate(F['loops']):
            rows.append({'Feeder': f'F{k + 1}', 'Blocks': n, 'MVA': round(n * Dz['tx_mva'], 1), 'Amps': round(n * F['i_block']),
                         'Cable load': f"{n * F['i_block'] / F['ampacity'] * 100:.0f} %", 'Breaker': f"{F['breaker_a']} A"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
        if existing:
            st.caption('Feeders land on the existing collector bus; GSU and HV side are existing'
                       + (f" — GSU margin {Sb['gsu_headroom']:+.1f} MVA vs BESS export {Sb['s_export']:.1f} MVA." if Sb.get('gsu_headroom') is not None else '.'))
        else:
            st.caption(f"Substation: MV bus {Sb['mv_bus_a']:,.0f} A · main breaker {Sb['main_breaker_a']} A · {Sb['n_gsu']} × GSU {Sb['gsu_rating']} · {Sb['hv_arrangement']}")
    ok4 = not B['issues']
    with st.expander('Preview SLD sheet 1 (drawn from this design)', expanded=False):
        try:
            import sys
            sys.path.insert(0, RS.SCRIPTS)
            import sld2
            spec = RS.build_spec(r, W, dict(Dz), docs)
            components.html(sld2.to_svg(sld2.sheet1(spec), px_w=1400), height=1000, scrolling=True)
        except Exception as e:
            st.caption(f'Preview not available: {e}')
    nav(nxt='Next: Review & generate →', ok=ok4)

# ================================================================== STEP 5
else:
    Dz = st.session_state.get('rw_design')
    docs = st.session_state.get('rw_docs') or []
    if not Dz:
        st.info('Complete step 4 first.')
        nav()
        st.stop()
    spec = RS.build_spec(r, W, dict(Dz), docs)
    B, F, Sb = Dz['blocks'], Dz['feeders'], Dz['substation']
    dc = spec['design_basis']; P = spec['project']; ic = spec['interconnection']; doc = spec['doc']
    c1, c2 = st.columns([1.1, 1], gap='medium')
    with c1.container(border=True):
        st.markdown('**5 · Review — check everything before generating**')
        sm = {int(x['Year']): x for x in spec['summary']}; life = P['years']
        rev = [('Project', f"{P['name']} · {P['location']}"), ('Capacity at POI', f"{P['power_mw']:g} MW / {P['energy_mwh']:g} MWh ({P['hours']:.2f} h) · {life} years"),
               ('Design basis', f"{dc['label']} → {'PASS' if dc['ok'] else 'FAIL'}"), ('Interconnection', ic['cover_sub']),
               ('Document', f"{doc['report_number']} Rev {doc['report_rev']} · {doc['status']}"),
               ('Prepared / Reviewed / Approved', f"{doc['prepared']} / {doc['reviewed']} / {doc['approved']}"),
               ('Vendor documents', ', '.join(f"{x['name']} ({x['type']})" for x in docs) or 'None — manual equipment'),
               ('Battery', f"{B['n_cont_final']} × {r.res.container_name} {Dz['cont_mwh']:.3f} MWh = {B['n_cont_final'] * Dz['cont_mwh']:,.2f} MWh"),
               ('Blocks', f"{B['n_blocks']} × ({Dz['tx_mva']:g} MVA TX + {B['pcs_per_block']} × {Dz['pcs_mva'] * 1000:,.0f} kVA PCS + {B['cont_per_block']} containers) = {B['block_mwh']:.2f} MWh each"),
               ('Collector', f"{F['n_feeders']} feeders · {F['cable']} {F['metal']} · {Dz['mv_kv']:g} kV · loops {'-'.join(map(str, F['loops']))}"),
               ('Substation', 'Existing' + (f" GSU {Sb['existing_gsu_mva']:g} MVA" if Sb.get('existing_gsu_mva') else '') if ic['mode'] == 'existing'
                else f"{Sb['n_gsu']} × {Sb['gsu_rating']} · {Sb['hv_arrangement']}"),
               (f'Year 0 / Year {life} at POI', f"{sm[0]['With_safety_margin']:.2f} / {sm[life]['With_safety_margin']:.2f} MWh")]
        st.dataframe(pd.DataFrame(rev, columns=['Item', 'Value']), hide_index=True, use_container_width=True)
        checks = [('g' if dc['ok'] else 'r', f"Energy requirement — {dc['label']}"),
                  ('g' if B['pcs_loading'] <= 1 else 'r', f"PCS loading {B['pcs_loading'] * 100:.0f} %"),
                  ('g' if F['loading'] <= 0.8 else 'y', f"Max feeder loading {F['loading'] * 100:.0f} % of ampacity"),
                  ('g' if Sb['mv_bus_a'] <= E.MV_BUS_LIMIT_A * Sb['n_gsu'] else 'y', f"MV bus {Sb['mv_bus_a']:,.0f} A"),
                  ('g' if B['n_cont_final'] == int(r.d['n_containers']) else 'y',
                   f"Containers in the design {B['n_cont_final']} vs sizing {int(r.d['n_containers'])}" + (' — apply the round-up in step 4 to re-run all tabs' if B['n_cont_final'] != int(r.d['n_containers']) else ''))]
        if dc['basis'] == 'bol' and dc.get('first_below') is not None:
            checks.append(('y', f"BOL design: below {P['energy_mwh']:g} MWh from Year {dc['first_below']} — reported for information"))
        tools = RS.tools_available()
        checks.append(('g' if tools['pdf'] else 'y', 'LibreOffice found — PDF + page numbers' if tools['pdf'] else 'LibreOffice not installed — Word report only (packages.txt)'))
        ui.pills(checks)
        blocking = any(s == 'r' for s, _ in checks[:2])
        a, b, _ = st.columns([1, 2, 3])
        if a.button('← Back'):
            go(4)
        gen = b.button('⚙ Generate report & SLD', type='primary', disabled=blocking)
    with c2.container(border=True):
        st.markdown('**Report plan**')
        has3 = any(x['type'] in ('Battery', 'MV transformer', 'Other') for x in docs); has5 = any(x['type'] == 'PCS' for x in docs)
        plan = [('—', 'Cover · Document control · Revision history', 'Rewritten', 'Steps 1–3'),
                ('—', 'Executive summary · Key parameters · Findings', 'Rewritten', f"From the simulation ({dc['label']})"),
                ('—', 'Abbreviations & definitions', 'Rewritten', 'Only terms used in the report'),
                ('1', 'Introduction', 'Rewritten', 'Equipment, interconnection, block / feeder design'),
                ('2', 'Basis of design & methodology', 'Rewritten', 'Losses, aux, safety margin, design basis'),
                ('3', 'Technology basis', 'Included' if has3 else 'Skipped', 'From the vendor documents' if has3 else 'No battery / TX document'),
                ('4', 'BESS sizing & degradation', 'Included', f"Tables 7–8 · Year {0 if dc['basis'] == 'bol' else dc['design_year'] if dc['basis'] == 'overbuild' else life} highlighted"),
                ('5', 'Power conversion & interconnection', 'Included' if has5 else 'Skipped', 'From the PCS document' if has5 else 'No PCS document'),
                ('6', 'System configuration (6.1–6.3)', 'Rewritten', 'From the electrical design'),
                ('7', 'Compliance with standards', 'Included', 'Edit after download'),
                ('8', 'Conclusion', 'Rewritten', 'No recommendations'),
                ('A', 'Appendix A — Datasheets', 'Included', 'Uploaded files / placeholder')]
        st.dataframe(pd.DataFrame(plan, columns=['§', 'Section', 'Status', 'Reason']), hide_index=True, use_container_width=True)
        st.caption('Section numbers close up automatically when a section is skipped. The SLD is issued as a separate 2-sheet PDF.')
    if gen:
        with st.spinner('Building report, figures and SLD… (20–90 s)'):
            try:
                st.session_state['report_out'] = RS.generate(spec, make_pdf=RS.tools_available()['pdf'])
            except Exception as e:
                st.session_state['report_out'] = None
                st.error(f'Report generation failed:\n\n```\n{e}\n```')
    out = st.session_state.get('report_out')
    if out:
        with st.container(border=True):
            st.markdown('**Outputs**')
            st.code(out['summary'], language=None)
            icons = {'.docx': '📘', '.pdf': '📕', '.dxf': '📐', '.svg': '🖼', '.xlsx': '📊', '.txt': '📝'}
            for f in out['files']:
                a, b = st.columns([5, 1])
                ext = os.path.splitext(f)[1]
                a.markdown(f'{icons.get(ext, "•")} {os.path.basename(f)}  <small>({os.path.getsize(f) / 1024:,.0f} kB)</small>', unsafe_allow_html=True)
                b.download_button('⤓', open(f, 'rb').read(), file_name=os.path.basename(f), key='dl_' + os.path.basename(f), use_container_width=True)
            st.download_button('⤓ Download all (.zip)', open(out['zip'], 'rb').read(), file_name=f"{inp['project_name']}_BESS_report_package.zip", type='primary')
            st.caption('Preliminary — not for construction. Library / extracted values must be verified against project-specific vendor documents before issue.')
