"""Render HTML/SVG blocks in their own frame (st.html sanitises SVG, so charts would not appear)."""
import streamlit as st
import streamlit.components.v1 as components


def show(html_str, height=525, scrolling=False):
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
           "<link href='https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap' rel='stylesheet'>"
           "<style>html,body{margin:0;padding:0;background:#fff;font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif}</style>"
           f"</head><body>{html_str}</body></html>")
    components.html(doc, height=height, scrolling=scrolling)


def downloads(key, df, svg=None):
    with st.expander('Table view & downloads'):
        st.dataframe(df, hide_index=True, use_container_width=True)
        a, b, _ = st.columns([1, 1, 3])
        a.download_button('⤓ CSV', df.to_csv(index=False), file_name=f'{key}.csv', key=f'csv_{key}', use_container_width=True)
        if svg:
            b.download_button('⤓ SVG image', svg, file_name=f'{key}.svg', mime='image/svg+xml', key=f'svg_{key}', use_container_width=True)


def grid(cards, full_first=False):
    """cards: [(key, html, df, svg, height)] → two per row (first one full width if requested)."""
    rest = cards
    if full_first and cards:
        key, h, df, svg, hh = cards[0]
        show(h, height=hh); downloads(key, df, svg)
        rest = cards[1:]
    for i in range(0, len(rest), 2):
        cols = st.columns(2, gap='medium')
        for col, (key, h, df, svg, hh) in zip(cols, rest[i:i + 2]):
            with col:
                show(h, height=hh); downloads(key, df, svg)


# ---------------------------------------------------------------- Excel-view blocks (see core.excel_tables)
import html as _html

import pandas as pd

_FMT = {'pct': '{:.2%}', 'pct3': '{:.3%}', 'f2': '{:,.2f}', 'f3': '{:,.3f}', 'f6': '{:.6f}', 'g': '{:g}'}
OK_CSS = 'background-color:#E2F0D9;color:#1B7F4B;font-weight:600'
BAD_CSS = 'background-color:#FCE8E6;color:#B42318;font-weight:700'


def styled(df, fmt):
    f = {}
    for c, k in fmt.items():
        if c.startswith('_') or c not in df.columns:
            continue
        if k in _FMT:
            f[c] = _FMT[k]
        elif k == 'int':
            f[c] = lambda v: '' if pd.isna(v) else f'{int(v)}'
        elif k == 'bool':
            f[c] = lambda v: '' if v is None or (isinstance(v, float) and pd.isna(v)) else ('TRUE' if bool(v) else 'FALSE')
    sty = df.style.format(f, na_rep='')
    for c, k in fmt.items():
        if c.startswith('_') or c not in df.columns:
            continue
        if k == 'status':
            sty = sty.map(lambda v: OK_CSS if v == 'VALID' else (BAD_CSS if v else ''), subset=[c])
        elif k == 'bool':
            sty = sty.map(lambda v: '' if v is None or (isinstance(v, float) and pd.isna(v)) else (BAD_CSS if bool(v) else OK_CSS), subset=[c])
    bold = [c for c in fmt.get('_bold', []) if c in df.columns]
    if bold:
        sty = sty.map(lambda v: 'font-weight:700', subset=bold)
    rows = set(fmt.get('_italic_rows', []))
    if rows:
        sty = sty.apply(lambda row: ['font-style:italic;background-color:#F3F4F6' if row.name in rows else ''] * len(row), axis=1)
    return sty


def _band(title, small, colour):
    st.markdown(f"<div style='margin:14px 0 6px;font-weight:700;color:#fff;padding:7px 12px;border-radius:6px;font-size:14px;"
                f"display:flex;justify-content:space-between;background:{colour}'><span>{_html.escape(title)}</span>"
                f"<span style='font-weight:400;opacity:.85;font-size:12.5px'>{_html.escape(small)}</span></div>", unsafe_allow_html=True)


def _note(text, warn):
    style = ('border:1px solid #f0d58a;border-left:4px solid #e0a100;background:#fff8e6' if warn else 'border:1px solid #dbe3ee;background:#fff')
    st.markdown(f"<div style='{style};border-radius:6px;padding:8px 12px;margin:4px 0;line-height:1.45;font-size:14px'>{text}</div>",
                unsafe_allow_html=True)


def _table(caption, colour, df, fmt, key):
    if caption:
        st.markdown(f"<div style='background:{colour};color:#fff;font-weight:700;padding:6px 10px;border-radius:6px;margin:4px 0 2px;"
                    f"font-size:14px'>{_html.escape(caption)}</div>", unsafe_allow_html=True)
    st.dataframe(styled(df, fmt), hide_index=True, use_container_width=True, height=35 * (len(df) + 1) + 3)


def render_blocks(blocks, prefix):
    for i, b in enumerate(blocks):
        kind = b[0]
        if kind == 'band':
            _band(b[1], b[2], b[3])
        elif kind == 'note':
            _note(b[1], b[2])
        elif kind == 'html':
            show(b[1], height=b[2])
        elif kind == 'table':
            _table(b[1], b[2], b[3], b[4], f'{prefix}_t{i}')
        elif kind == 'pair':
            cols = st.columns(2, gap='medium')
            for j, (col, t) in enumerate(zip(cols, b[1])):
                with col:
                    _table(t[1], t[2], t[3], t[4], f'{prefix}_t{i}_{j}')
