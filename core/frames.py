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
