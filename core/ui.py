"""Shared look & feel: SunStripe colours, KPI tiles, read-only fields, tables and charts."""
import html

import altair as alt
import pandas as pd
import streamlit as st

RED = '#F92B00'
RED2 = '#FF0000'
INK = '#262730'
GREY = '#9aa0aa'
SALMON = '#ff8a66'
OK = '#1b8a4a'

CSS = f"""
<style>
:root {{ --ss-red:{RED}; }}
.block-container {{ padding-top: 1.6rem; max-width: 1500px; }}
h1 {{ font-size: 1.9rem !important; }}
.ss-sub {{ color:#6b6f7b; margin:-0.6rem 0 1rem 0; }}
.ss-kpi {{ border:1px solid #e3e5ea; border-top:3px solid {RED}; border-radius:10px; padding:12px 14px; background:#fff; height:100%; }}
.ss-kpi .l {{ font-size:.78rem; color:#6b6f7b; }}
.ss-kpi .v {{ font-size:1.5rem; font-weight:700; color:{INK}; margin-top:2px; }}
.ss-kpi .d {{ font-size:.78rem; margin-top:2px; color:#6b6f7b; }}
.ss-kpi.ok {{ border-top-color:{OK}; }} .ss-kpi.bad {{ border-top-color:#c0290a; }}
.ss-good {{ color:{OK}; }} .ss-bad {{ color:#c0290a; }} .ss-warn {{ color:#b26a00; }}
.ss-ro {{ margin-bottom:0.9rem; }}
.ss-ro .l {{ font-size:.875rem; color:#31333f; margin-bottom:.25rem; }}
.ss-ro .b {{ background:#f0f2f6; border-radius:.5rem; padding:.45rem .75rem; display:flex; justify-content:space-between; color:#555; min-height:2.5rem; align-items:center; }}
.ss-ro .t {{ font-size:.66rem; font-weight:700; padding:1px 6px; border-radius:10px; margin-left:6px; }}
.ss-tag-auto {{ background:#e8eefc; color:#2a55c4; }} .ss-tag-lib {{ background:#e3f4ea; color:{OK}; }} .ss-tag-user {{ background:#fff3dc; color:#b26a00; }}
.ss-login-logo {{ width:52px; height:52px; border-radius:12px; margin:6px auto 8px; background:linear-gradient(135deg,{RED},#ff7a3d);
  color:#fff; font-weight:800; font-size:24px; display:flex; align-items:center; justify-content:center; }}
.ss-login-title {{ text-align:center; font-size:1.35rem; font-weight:700; }}
.ss-login-sub {{ text-align:center; color:#6b6f7b; margin-bottom:1rem; }}
.ss-foot {{ text-align:center; color:#9aa0aa; font-size:.75rem; margin-top:.6rem; }}
.ss-brand {{ display:flex; gap:10px; align-items:center; margin-bottom:.4rem; }}
.ss-brand .lg {{ width:34px; height:34px; border-radius:8px; background:linear-gradient(135deg,{RED},#ff7a3d); color:#fff;
  font-weight:800; display:flex; align-items:center; justify-content:center; }}
.ss-brand b {{ font-size:1.05rem; }} .ss-brand small {{ display:block; color:#6b6f7b; font-size:.72rem; }}
div[data-testid="stDataFrame"] thead th {{ background:{RED2}; color:#fff; }}
.ss-pill {{ display:inline-block; padding:2px 9px; border-radius:12px; font-size:.78rem; font-weight:600; margin:2px 4px 2px 0; }}
.ss-pill.g {{ background:#e3f4ea; color:{OK}; }} .ss-pill.y {{ background:#fff3dc; color:#b26a00; }} .ss-pill.r {{ background:#fde7e2; color:#c0290a; }}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def header(title, sub=''):
    st.title(title)
    if sub:
        st.markdown(f'<div class="ss-sub">{html.escape(sub)}</div>', unsafe_allow_html=True)


def kpi(col, label, value, detail='', state=''):
    col.markdown(f'<div class="ss-kpi {state}"><div class="l">{html.escape(label)}</div><div class="v">{value}</div>'
                 f'<div class="d">{detail}</div></div>', unsafe_allow_html=True)


TAGS = {'auto': ('AUTO', 'ss-tag-auto'), 'lib': ('FROM LIBRARY', 'ss-tag-lib'), 'user': ('USER ENTRY', 'ss-tag-user')}


def tag(kind):
    t, c = TAGS[kind]
    return f'<span class="ss-ro t {c}" style="font-size:.66rem;font-weight:700;padding:1px 6px;border-radius:10px">{t}</span>'


def readonly(label, value, unit='', kind='auto', container=None):
    c = container or st
    t, cls = TAGS.get(kind, ('', ''))
    c.markdown(f'<div class="ss-ro"><div class="l">{html.escape(label)}<span class="t {cls}">{t}</span></div>'
               f'<div class="b"><span>{value}</span><span style="font-size:.8rem">{unit}</span></div></div>', unsafe_allow_html=True)


def pills(items):
    """items: list of (state, text) with state in g / y / r."""
    st.markdown(''.join(f'<span class="ss-pill {s}">{"✓" if s == "g" else "!"} {html.escape(t)}</span>' for s, t in items),
                unsafe_allow_html=True)


def f2(v, d=2):
    return '—' if v is None or (isinstance(v, float) and pd.isna(v)) else f'{v:,.{d}f}'


def pct(v, d=2):
    return '—' if v is None or (isinstance(v, float) and pd.isna(v)) else f'{v * 100:,.{d}f}%'


def table(df, pct_cols=(), dec=2, height=None, hide_index=True):
    """Display a DataFrame with SunStripe formatting (percent columns shown ×100)."""
    show = df.copy()
    cfg = {}
    for c in show.columns:
        if c in pct_cols:
            show[c] = pd.to_numeric(show[c], errors='coerce') * 100
            cfg[c] = st.column_config.NumberColumn(c.replace('_', ' '), format='%.2f%%')
        elif pd.api.types.is_bool_dtype(show[c]) or c in ('Reached_EOL', 'Pass'):
            cfg[c] = st.column_config.CheckboxColumn(c.replace('_', ' '))
        elif pd.api.types.is_numeric_dtype(show[c]) and c not in ('Year', 'Step', 'Containers'):
            cfg[c] = st.column_config.NumberColumn(c.replace('_', ' '), format=f'%.{dec}f')
        else:
            cfg[c] = st.column_config.Column(c.replace('_', ' '))
    kw = dict(hide_index=hide_index, use_container_width=True, column_config=cfg)
    if height:
        kw['height'] = height
    st.dataframe(show, **kw)


def line_chart(df, x, ys, names=None, colors=None, y_title='MWh', rule=None, rule_label='', pct_axis=False, height=300,
               dashed=()):
    """ys: list of columns; rule: horizontal reference value."""
    names = names or ys
    colors = colors or [RED, INK, SALMON, GREY]
    long = df[[x] + ys].melt(x, var_name='series', value_name='value').dropna()
    long['series'] = long['series'].map(dict(zip(ys, names)))
    scale = alt.Scale(domain=names, range=colors[:len(names)])
    fmt = '.0%' if pct_axis else ',.1f'
    base = alt.Chart(long).encode(
        x=alt.X(f'{x}:Q', title=x.replace('_', ' '), axis=alt.Axis(tickMinStep=1, format='d') if x in ('Year', 'Step') else alt.Axis()),
        y=alt.Y('value:Q', title=y_title, scale=alt.Scale(zero=False), axis=alt.Axis(format=fmt)),
        color=alt.Color('series:N', scale=scale, legend=alt.Legend(orient='bottom', title=None)),
        tooltip=[alt.Tooltip(f'{x}:Q'), 'series:N', alt.Tooltip('value:Q', format='.4f')])
    ch = base.mark_line(point=True, strokeWidth=2.5)
    if rule is not None:
        r = alt.Chart(pd.DataFrame({'v': [rule], 't': [rule_label]})).mark_rule(strokeDash=[6, 4], color=INK).encode(y='v:Q')
        txt = alt.Chart(pd.DataFrame({'v': [rule], 't': [rule_label]})).mark_text(align='left', dx=4, dy=-7, color=INK).encode(
            y='v:Q', text='t:N', x=alt.value(4))
        ch = ch + r + txt
    st.altair_chart(ch.properties(height=height), use_container_width=True)


def bar_waterfall(stages, height=300):
    df = pd.DataFrame(stages, columns=['Stage', 'MWh'])
    df['order'] = range(len(df))
    df['kind'] = ['start'] + ['loss'] * (len(df) - 3) + ['net', 'net']
    ch = alt.Chart(df).mark_bar(cornerRadiusEnd=3).encode(
        y=alt.Y('Stage:N', sort=alt.SortField('order'), title=None), x=alt.X('MWh:Q', title='MWh'),
        color=alt.Color('kind:N', scale=alt.Scale(domain=['start', 'loss', 'net'], range=[INK, SALMON, RED]), legend=None),
        tooltip=['Stage', alt.Tooltip('MWh:Q', format='.4f')])
    txt = ch.mark_text(align='left', dx=4, color=INK).encode(text=alt.Text('MWh:Q', format='.2f'), color=alt.value(INK))
    st.altair_chart((ch + txt).properties(height=height), use_container_width=True)


def sidebar(user):
    from core import auth, state
    with st.sidebar:
        st.markdown('<div class="ss-brand"><div class="lg">S</div><div><b>SunStripe</b><small>BESS Sizing & Validation Tool</small></div></div>',
                    unsafe_allow_html=True)
        inp = state.inputs()
        st.caption(f'Active project: **{inp.get("project_name")}** · {inp.get("power_mw", 0):g} MW / {inp.get("energy_mwh", 0):g} MWh')


def sidebar_footer(user):
    from core import auth, state
    import json
    with st.sidebar:
        st.divider()
        st.markdown(f'**{user["name"]}**  \n{user["email"]}  \n{"Data admin" if auth.is_data_admin(user["email"]) else user.get("role", "engineer").title()}')
        st.download_button('⤓ Save project (.json)', json.dumps(state.inputs(), indent=2, default=str),
                           file_name=f'{state.inputs().get("project_name", "project")}_bess_inputs.json', mime='application/json',
                           use_container_width=True)
        up = st.file_uploader('Load project (.json)', type=['json'], label_visibility='collapsed', key='load_project')
        if up is not None and st.session_state.get('loaded_name') != up.name + str(up.size):
            try:
                state.set_inputs(json.load(up))
                st.session_state['loaded_name'] = up.name + str(up.size)
                st.success('Project loaded.')
                st.rerun()
            except Exception as e:
                st.error(f'Could not read project file: {e}')
        c1, c2 = st.columns(2)
        if c1.button('New project', use_container_width=True):
            state.set_inputs(state.BLANK); st.rerun()
        if c2.button('Sign out', use_container_width=True):
            auth.logout('Signed out.'); st.rerun()
