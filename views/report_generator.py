"""Report Generator — SunStripe BESS Sizing Report (Word/PDF) + preliminary SLD from the validated results."""
import datetime
import os

import pandas as pd
import streamlit as st

from core import report_adapter as ra
from core import state, ui

ui.header('Report Generator', 'Turns the validated calculation into the SunStripe BESS Sizing Report (Word + PDF) and the '
                              'preliminary SLD package.')
r = state.result()
if r is None:
    st.stop()
inp = r.inp
bats, pcss = ra.libraries()
tools = ra.tools_available()

c1, c2 = st.columns([1, 1.1], gap='medium')
with c1.container(border=True):
    st.markdown('**1 · Document & site details** (report input sheet 1_Project)')
    sig = (inp['project_name'], inp['power_mw'], inp['energy_mwh'])
    if 'report_fields' not in st.session_state or st.session_state.get('report_fields_sig') != sig:
        st.session_state['report_fields_sig'] = sig
        st.session_state.pop('report_fields_editor', None)
        f = ra.project_fields()
        for x in f:
            if x['key'] == 'report_date':
                x['value'] = datetime.date.today().strftime('%d %B %Y')
            if x['key'] == 'project_title_line':
                x['value'] = f'{inp["project_name"]} BESS Project — {inp["power_mw"]:g} MW / {inp["energy_mwh"]:g} MWh'
            if x['key'] == 'prepared_by':
                x['value'] = st.session_state['user'].get('name', x['value'])
        st.session_state['report_fields'] = f
    ed = st.data_editor(pd.DataFrame(st.session_state['report_fields']), hide_index=True, use_container_width=True, height=420,
                        disabled=['key', 'description'], key='report_fields_editor',
                        column_config={'key': st.column_config.Column('Key', width='small'),
                                       'description': st.column_config.Column('Description'),
                                       'value': st.column_config.TextColumn('Value', width='large')})
    st.session_state['report_fields'] = ed.to_dict('records')
    st.caption('Check the site fields (location, coordinates, client, reference no.) — they start from the template values.')
    st.caption(f'Taken from the tool (not editable here): project name “{inp["project_name"]}”, POI {inp["power_mw"]:g} MW / '
               f'{inp["energy_mwh"]:g} MWh at {inp["poi_kv"]:g} kV, design life {inp["years"]} years.')

with c2.container(border=True):
    st.markdown('**2 · Report equipment (datasheet library for sections 3–5 and Appendix A)**')
    des = ra.design_defaults()
    bopt = {b['id']: f'{b["vendor"]} {b["model"]}' for b in bats}
    popt = {'': '— none (AC-block battery) —'} | {p['id']: f'{p["vendor"]} {p["model"]} ({p["type"]})' for p in pcss}
    a, b = st.columns(2)
    bid = a.selectbox('Battery datasheet', list(bopt), format_func=bopt.get, index=list(bopt).index(des['battery_id']) if des['battery_id'] in bopt else 0)
    pid = b.selectbox('PCS datasheet', list(popt), format_func=popt.get, index=list(popt).index(des['pcs_id']) if des['pcs_id'] in popt else 0)
    pcs_sel = next((x for x in pcss if x['id'] == pid), None)
    bat_sel = next(x for x in bats if x['id'] == bid)
    needs_tx = (pcs_sel is None and str(bat_sel.get('type')).lower() == 'ac block') or (pcs_sel is not None and str(pcs_sel.get('type')).lower() == 'lv inverter')
    if needs_tx:
        mvo = {p['id']: f'{p["vendor"]} {p["model"]}' for p in pcss if str(p['type']).lower() == 'mv transformer'} or {'': 'TBC'}
        mid = st.selectbox('Separate MV transformer (needed for LV inverter / AC-block battery)', list(mvo), format_func=mvo.get)
    else:
        mid = ''
        st.caption('MV transformer: included in the selected MV-skid PCS — no separate transformer.')
    a, b, c = st.columns(3)
    upb = a.number_input('Battery units per block', 1, 20, int(des.get('units_per_block') or 2))
    ppb = b.number_input('PCS per block', 1, 10, int(des.get('pcs_per_block') or 1))
    bpf = c.number_input('Max blocks per 34.5 kV feeder', 1, 30, int(des.get('blocks_per_feeder') or 6))
    bat, pcs = bat_sel, pcs_sel

    st.markdown('**3 · Pre-flight checks**')
    items = []
    dc = r.design_check()
    items.append(('g' if dc['ok'] else 'r', f'Energy at POI ≥ {inp["energy_mwh"]:g} MWh · {dc["label"]}' if dc['ok'] else f'Energy requirement NOT met ({dc["label"]})'))
    if dc['basis'] == 'bol' and dc['first_below'] is not None:
        items.append(('y', f'BOL design: below {inp["energy_mwh"]:g} MWh from Year {dc["first_below"]} — the report text treats the life profile as not meeting the requirement'))
    n = r.d['n_containers']
    items.append(('g' if n % upb == 0 else 'r', f'{n} containers ÷ {upb} per block = {n / upb:g} blocks'
                  + ('' if n % upb == 0 else ' — must be a whole number')))
    try:
        e_unit = float(bat.get('energy_kwh')) / 1000
        same = abs(e_unit - r.res.container_mwh) < 1e-6
        items.append(('g' if same else 'y', f'Datasheet energy {e_unit:.3f} MWh {"=" if same else "≠"} tool container {r.res.container_mwh:.3f} MWh'))
    except (TypeError, ValueError):
        items.append(('y', 'Battery datasheet energy is TBC'))
    if abs(inp['bol_mwh'] - n * r.res.container_mwh) > 1e-6:
        items.append(('y', f'BOL {inp["bol_mwh"]:.3f} MWh is not a whole number of containers — the report uses {n} × {r.res.container_mwh:.3f} MWh'))
    if pcs is not None:
        try:
            k40 = float(pcs.get('kva_40')) / 1000
            items.append(('g' if abs(k40 - r.res.pcs_mva) < 1e-6 else 'y', f'PCS datasheet {k40:.2f} MVA vs tool PCS {r.res.pcs_mva:.2f} MVA'))
        except (TypeError, ValueError):
            pass
    items.append(('g' if tools['pdf'] else 'y', 'LibreOffice found — PDF + page numbers' if tools['pdf'] else 'LibreOffice not installed — Word report only (see packages.txt)'))
    ui.pills(items)
    if n and n % upb:
        n_up = -(-n // upb) * upb
        divs = [k for k in range(1, 21) if n % k == 0]
        st.warning(f'{n} containers cannot be split into blocks of {upb}. Either round up to **{n_up} containers** '
                   f'({n_up // upb} blocks of {upb}), or change “Battery units per block” to one of: {", ".join(map(str, divs))}.')
        if st.button(f'Round up to {n_up} containers and re-run all tabs'):
            inp['bol_mwh'] = round(n_up * r.res.container_mwh, 6)
            st.session_state.pop('w_bol_mwh', None)
            st.session_state['confirmed_hash'] = state.ihash()
            state.run()
            st.rerun()
    blocking = any(s == 'r' for s, _ in items)
    go = st.button('⚙ Generate report & SLD', type='primary', disabled=blocking)

if go:
    design = dict(des, battery_id=bid, pcs_id=pid or None, mvtx_id=mid or None, units_per_block=int(upb), pcs_per_block=int(ppb),
                  blocks_per_feeder=int(bpf))
    with st.spinner('Building report, figures and SLD… (30–90 s)'):
        try:
            st.session_state['report_out'] = ra.generate(r, st.session_state['report_fields'], design, make_pdf=tools['pdf'])
        except Exception as e:
            st.session_state['report_out'] = None
            st.error(f'Report generation failed:\n\n```\n{e}\n```')

out = st.session_state.get('report_out')
if out:
    with st.container(border=True):
        st.markdown('**4 · Outputs**')
        st.code(out['summary'], language=None)
        icons = {'.docx': '📄', '.pdf': '📕', '.dxf': '📐', '.svg': '🖼', '.xlsx': '📊', '.txt': '📝'}
        for f in out['files']:
            a, b = st.columns([5, 1])
            ext = os.path.splitext(f)[1]
            a.markdown(f'{icons.get(ext, "•")} {os.path.basename(f)}  <small>({os.path.getsize(f) / 1024:,.0f} kB)</small>', unsafe_allow_html=True)
            b.download_button('⤓', open(f, 'rb').read(), file_name=os.path.basename(f), key='dl_' + os.path.basename(f), use_container_width=True)
        st.download_button('⤓ Download all (.zip)', open(out['zip'], 'rb').read(), file_name=f'{inp["project_name"]}_BESS_report_package.zip',
                           type='primary')
        st.caption('Library datasheet values must be verified against project-specific OEM documents before issue.')
