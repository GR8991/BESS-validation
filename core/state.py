"""Session state: inputs, confirmation and calculation results."""
import hashlib
import json

import streamlit as st

from core import data as lib
from core import engine

BLANK = dict(project_name='New project', years=20, days_per_year=365, power_mw=0.0, energy_mwh=0.0, bol_mwh=0.0,
             poi_kv=0.0, cycles_per_day=1.0,
             eff_dc_cable=1.0, eff_pcs=1.0, eff_mv_tx=1.0, eff_lv_cable=1.0, eff_mv_cable=1.0, eff_mv_busbar=1.0,
             eff_hv_tx=1.0, eff_hv_line=1.0, aux_kwh_per_day=0.0, site_aux_kwh_per_day=0.0, safety_margin=1.0,
             eol_fraction=0.7, dod=1.0, dc_rte=1.0,
             container_source='library', container_model=None, container_custom_name='', container_custom_mwh=None,
             pcs_source='library', pcs_model=None, pcs_custom_name='', pcs_custom_mva=None,
             soh_source='library', soh_c_rate=None, soh_vendor=None, soh_custom=None,
             design_basis=None, design_year=None)


def init():
    if 'inputs' not in st.session_state:
        st.session_state['inputs'] = lib.defaults()


def inputs():
    return st.session_state['inputs']


def set_inputs(new):
    st.session_state['inputs'] = dict(BLANK, **new)
    clear_widgets()
    for k in ('result', 'result_hash', 'confirmed_hash', 'sizing'):
        st.session_state.pop(k, None)


def clear_widgets():
    for k in [k for k in st.session_state.keys() if str(k).startswith('w_')]:
        del st.session_state[k]


def ihash(inp=None):
    inp = inputs() if inp is None else inp
    return hashlib.sha1(json.dumps(inp, sort_keys=True, default=str).encode()).hexdigest()


def confirmed():
    return st.session_state.get('confirmed_hash') == ihash()


def run():
    inp = inputs()
    st.session_state['result'] = engine.compute(inp)
    st.session_state['result_hash'] = ihash(inp)


def result(required=True):
    """Return the latest result; on result pages show guidance when there is none."""
    r = st.session_state.get('result')
    if r is None:
        if required:
            st.info('No results yet. Complete the **Input** tab, click **Summarize inputs**, confirm, then run the calculation.')
            st.page_link('views/input.py', label='Go to Input', icon=':material/arrow_back:')
        return None
    if st.session_state.get('result_hash') != ihash():
        st.warning('Inputs have changed since the last run — these results belong to the previous run. '
                   'Summarize, confirm and run again on the Input tab.')
    return r


# ---------------------------------------------------------------- widget helpers (keep values across pages)
def _bind(name):
    wk = 'w_' + name
    if wk not in st.session_state:
        st.session_state[wk] = inputs().get(name)
    return wk


def number(label, name, *, integer=False, fmt=None, min_value=None, max_value=None, step=None, help=None, container=st):
    wk = 'w_' + name
    if wk not in st.session_state:
        v = inputs().get(name)
        v = 0 if v is None else v
        st.session_state[wk] = int(v) if integer else float(v)
    kw = dict(key=wk, help=help)
    if integer:
        kw.update(step=step or 1, min_value=None if min_value is None else int(min_value),
                  max_value=None if max_value is None else int(max_value), format='%d')
    else:
        kw.update(step=float(step or 0.01), min_value=None if min_value is None else float(min_value),
                  max_value=None if max_value is None else float(max_value), format=fmt or '%.4f')
    v = container.number_input(label, **kw)
    inputs()[name] = int(v) if integer else float(v)
    return inputs()[name]


def text(label, name, help=None, container=st):
    wk = _bind(name)
    if st.session_state[wk] is None:
        st.session_state[wk] = ''
    v = container.text_input(label, key=wk, help=help)
    inputs()[name] = v
    return v


def select(label, name, options, fmt=None, help=None, container=st):
    wk = 'w_' + name
    if not options:
        container.selectbox(label, ['— no options —'], disabled=True, key=wk + '_empty')
        inputs()[name] = None
        return None
    if wk not in st.session_state or st.session_state[wk] not in options:
        cur = inputs().get(name)
        st.session_state[wk] = cur if cur in options else options[0]
    kw = dict(key=wk, help=help)
    if fmt:
        kw['format_func'] = fmt
    v = container.selectbox(label, options, **kw)
    inputs()[name] = v
    return v
