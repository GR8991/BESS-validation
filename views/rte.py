"""RTE — round-trip efficiency.  Two views:
  • Visual insights  — KPI tiles + 6 charts (+ Year-vs-Year table in compare mode)
  • Excel            — replica of the validation workbook's RTE sheet (rows 1–101), rows follow the project life
"""
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core import excel_tables, rte_excel, state, ui
from core.frames import render_blocks
from core import rte_views as V

ui.header('RTE', 'Round-trip efficiency — discharge (battery → grid) vs charge (grid → battery).')
r = state.result()
if r is None:
    st.stop()
if r.rte_trace is None or 'Usable_DC_MWh' not in r.rte or (r.rte['Status'] != 'VALID').all():
    st.error('No valid RTE rows — check SOH values and efficiencies (Status column on the Excel view).')
life = int(r.inp['years'])
valid_years = [int(y) for y, s in zip(r.rte['Year'], r.rte['Status']) if s == 'VALID']
if not valid_years:
    st.stop()


def show(html_str, height=525, scrolling=False):
    """Render HTML/SVG in its own frame (st.html sanitises SVG, so charts would not appear)."""
    doc = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
           "<link href='https://fonts.googleapis.com/css2?family=Source+Sans+3:wght@400;600;700&display=swap' rel='stylesheet'>"
           "<style>html,body{margin:0;padding:0;background:#fff;font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif}</style>"
           f"</head><body>{html_str}</body></html>")
    components.html(doc, height=height, scrolling=scrolling)


def downloads(key, df, svg=None):
    with st.expander('Table view & downloads'):
        st.dataframe(df, hide_index=True, use_container_width=True)
        a, b, _ = st.columns([1, 1, 3])
        a.download_button('⤓ CSV', df.to_csv(index=False), file_name=f'RTE_{key}.csv', key=f'csv_{key}', use_container_width=True)
        if svg:
            b.download_button('⤓ SVG image', svg, file_name=f'RTE_{key}.svg', mime='image/svg+xml', key=f'svg_{key}', use_container_width=True)


tab_vi, tab_x = st.tabs(['Visual insights', 'Excel'])

# =============================================================================== VISUAL INSIGHTS
with tab_vi:
    c1, c2, c3 = st.columns([1, 1.3, 3])
    y0 = c1.selectbox('Year', valid_years, index=0, key='rte_year')
    cmp_opts = ['Off'] + [y for y in valid_years if y != y0]
    cmp = c2.selectbox('Compare with', cmp_opts, index=0, format_func=lambda v: 'Off' if v == 'Off' else f'Year {v}', key='rte_cmp')
    c3.caption('Hover any chart for values · each chart has a table view with CSV / SVG downloads.')
    A = V.year_data(r, y0)
    B = V.year_data(r, cmp) if cmp != 'Off' else None
    YS = V.years(r)
    xs = [v['year'] for v in YS]
    aux = r.d['aux_per_cycle']
    FMTP = lambda v, d=2: f'{v:.{d}f}%'
    FMTM = lambda v, d=2: f'{v:,.{d}f}'

    # ---------------------------------------------------------------- KPI tiles
    if B is None:
        loss = A['tot'] - A['exp']
        show(V.kpis([('Gross RTE @ PCS', f"{A['g_pcs'] * 100:.2f}%", 'constant over life — PCS + DC cable only'),
                     ('Gross RTE @ POI', f"{A['g_poi'] * 100:.2f}%", 'all electrical stages, no aux'),
                     ('Net RTE @ POI', f"{YS[0]['net'] * 100:.2f}% → {YS[-1]['net'] * 100:.2f}%",
                      f"Year {YS[0]['year']} → Year {YS[-1]['year']} · {(YS[-1]['net'] - YS[0]['net']) * 100:+.2f} pts"),
                     (f'Round-trip loss · Year {y0}', f'{loss:.2f} MWh', f'aux {aux:.2f} MWh = {aux / loss * 100:.0f}% of the loss')]), height=110)
    else:
        def tile(lbl, a, b, unit, pct=False):
            d = b - a
            v = f"{a:.2f}{'%' if pct else ''} <span style='color:#9aa0aa'>→</span> {b:.2f}{'%' if pct else unit}"
            return (lbl, v, f"Year {y0} → Year {cmp} · " + ('no change' if abs(d) < 5e-5 else f"{d:+.2f}{' pts' if pct else unit}"))
        show(V.kpis([tile('Gross RTE @ PCS', A['g_pcs'] * 100, B['g_pcs'] * 100, '', True),
                     tile('Gross RTE @ POI', A['g_poi'] * 100, B['g_poi'] * 100, '', True),
                     tile('Net RTE @ POI', A['net'] * 100, B['net'] * 100, '', True),
                     tile('Round-trip loss', A['tot'] - A['exp'], B['tot'] - B['exp'], ' MWh')]), height=110)
    st.write('')

    # ---------------------------------------------------------------- 1 Sankey
    leg_path = V.legend([('Auxiliary', V.AMB, 0), ('Charge path', V.BLUE, 0), ('Discharge path', V.RED, 0)])
    if B is None:
        sk = V.sankey(A)
        body1 = sk
        take1 = f"Of {A['tot']:.2f} MWh imported, <b>{A['exp']:.2f} MWh</b> comes back out at the POI. Auxiliary energy is {aux:.2f} MWh of the import."
        sub1 = f'Round-trip energy flow, Year {y0} — POI import → battery → POI export (MWh per cycle)'
    else:
        k = (345 - 90) / max(A['tot'], B['tot'])
        ska, skb = V.sankey(A, k), V.sankey(B, k)
        sk = ska
        body1 = (f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:6px'><div><b>Year {y0}</b>{ska}</div><div><b>Year {cmp}</b>{skb}</div></div>")
        take1 = (f"Stored energy {A['D']:.2f} → {B['D']:.2f} MWh; aux stays {aux:.2f} MWh, so its share of the import goes from "
                 f"{aux / A['tot'] * 100:.0f}% to {aux / B['tot'] * 100:.0f}%.")
        sub1 = f'Round-trip energy flow — Year {y0} vs Year {cmp} (same MWh scale)'
    sk_rows = lambda v: [('POI import incl. aux', v['tot']), ('Auxiliary (added once)', v['aux']), ('Charge-path losses', v['imp'] - v['D']),
                         ('Stored in battery', v['D']), ('Discharge-path losses', v['D'] - v['exp']), ('POI export', v['exp'])]
    df1 = pd.DataFrame(sk_rows(A), columns=['Flow', f'Year {y0} (MWh)'])
    if B is not None:
        df1[f'Year {cmp} (MWh)'] = [v for _, v in sk_rows(B)]

    # ---------------------------------------------------------------- 2 RTE over life
    l2 = V.line_chart(xs, [('Gross RTE @ PCS', [v['g_pcs'] * 100 for v in YS], V.BLUE), ('Gross RTE @ POI', [v['g_poi'] * 100 for v in YS], V.AMB),
                           ('Net RTE @ POI', [v['net'] * 100 for v in YS], V.RED)], 'RTE (%)', FMTP, mark_years=(y0, cmp) if B else ())
    df2 = pd.DataFrame({'Year': xs, 'Gross RTE @ PCS (%)': [v['g_pcs'] * 100 for v in YS], 'Gross RTE @ POI (%)': [v['g_poi'] * 100 for v in YS],
                        'Net RTE @ POI (%)': [v['net'] * 100 for v in YS]})

    # ---------------------------------------------------------------- 3 Waterfall
    focus, ref = (B, A) if B is not None else (A, None)
    w3 = V.waterfall(focus, ref)
    stage_names = [n for n, _ in V.STAGES]
    df3 = pd.DataFrame({'Stage': stage_names, f'Discharge loss Year {focus["year"]} (MWh)': focus['dl']})
    if ref:
        df3[f'Discharge loss Year {ref["year"]} (MWh)'] = ref['dl']
    pcs_share = focus['dl'][1] / sum(focus['dl']) * 100 if sum(focus['dl']) else 0

    # ---------------------------------------------------------------- 4 Loss by stage
    if B is None:
        rows4 = [('Battery / DC RTE', [0, A['dcl']])] + [(n, [A['dl'][i], A['cl'][i]]) for i, n in enumerate(stage_names)] + [('Auxiliary (charge side)', [0, aux])]
        h4 = V.hbars(rows4, lambda n: (V.RED, V.AMB if n.startswith('Aux') else V.BLUE), 'MWh lost per cycle')
        leg4 = V.legend([('Discharge', V.RED, 0), ('Charge', V.BLUE, 0), ('Auxiliary', V.AMB, 0)])
        df4 = pd.DataFrame([(n, a, b) for n, (a, b) in rows4], columns=['Stage', 'Discharge (MWh)', 'Charge (MWh)'])
        title4, sub4 = '4 · Loss by stage — discharge vs charge', f'MWh lost per stage for one full cycle, Year {y0}'
        take4 = 'Charging loses slightly more than discharging at every lossy stage, because losses are taken on the larger, grossed-up import energy.'
    else:
        rows4 = [(n, [A['dl'][i] + A['cl'][i], B['dl'][i] + B['cl'][i]]) for i, n in enumerate(stage_names)] + [('Auxiliary (charge side)', [aux, aux])]
        h4 = V.hbars(rows4, lambda n: (V.GREYC, V.RED), 'MWh lost per cycle (discharge + charge)')
        leg4 = V.legend([(f'Year {y0}', V.GREYC, 0), (f'Year {cmp}', V.RED, 0)])
        df4 = pd.DataFrame([(n, a, b) for n, (a, b) in rows4], columns=['Stage', f'Year {y0} (MWh)', f'Year {cmp} (MWh)'])
        title4, sub4 = '4 · Round-trip loss by stage', f'Discharge + charge loss per stage, Year {y0} vs Year {cmp}'
        take4 = 'Stage losses change with SOH; auxiliary energy is fixed per cycle.'

    # ---------------------------------------------------------------- 5 POI energy over life
    l5 = V.line_chart(xs, [('POI import incl. aux', [v['tot'] for v in YS], V.BLUE), ('POI export', [v['exp'] for v in YS], V.RED)],
                      'MWh per cycle', FMTM, mark_years=(y0, cmp) if B else ())
    df5 = pd.DataFrame({'Year': xs, 'POI import incl. aux (MWh)': [v['tot'] for v in YS], 'POI export (MWh)': [v['exp'] for v in YS],
                        'Round-trip loss (MWh)': [v['tot'] - v['exp'] for v in YS]})

    # ---------------------------------------------------------------- 6 Sensitivity
    sy = cmp if B is not None else y0
    base, cases = V.sensitivity(r, sy)
    refs = (lambda b0c: (b0c[0], b0c[1], y0))(V.sensitivity(r, y0)) if B is not None else None
    t6 = V.tornado(base, cases, refs)
    df6 = pd.DataFrame([(n, a * 100, b * 100) for n, a, b in cases], columns=['Assumption', 'Worse (pts)', 'Better (pts)'])

    cards = [
        ('1', '1 · Where does one cycle of energy go?', sub1, body1, leg_path, take1, df1, sk),
        ('2', '2 · How does RTE change over the life?', f'Gross and net round-trip efficiency, Years {xs[0]}–{xs[-1]}' + (' · compared years highlighted' if B else ''),
         l2, V.legend([('Gross RTE @ PCS', V.BLUE, 1), ('Gross RTE @ POI', V.AMB, 1), ('Net RTE @ POI', V.RED, 1)]),
         f"Electrical RTE is flat; Net RTE @ POI moves {(YS[-1]['net'] - YS[0]['net']) * 100:+.2f} pts over the life because the fixed aux energy is spread over a changing stored energy.",
         df2, l2),
        ('3', '3 · Discharge loss waterfall', f'Battery DC → POI export, Year {focus["year"]}' + (f' · dashed line = Year {ref["year"]} level' if ref else ' — each step is the MWh lost at that stage'),
         w3, V.legend([('Battery DC', V.INK, 0), ('Stage loss', '#E59A92', 0), ('POI export', V.RED, 0)] + ([(f'Year {ref["year"]} level', V.GREYC, 1)] if ref else [])),
         f"The PCS is {pcs_share:.0f}% of the electrical discharge loss." + (f" POI export per cycle: {ref['exp']:.2f} → {focus['exp']:.2f} MWh." if ref else ''),
         df3, w3),
        ('4', title4, sub4, h4, leg4, take4, df4, h4),
        ('5', '5 · POI energy per cycle over life', f'Import (incl. aux) vs export at the POI, Years {xs[0]}–{xs[-1]}', l5,
         V.legend([('POI import incl. aux', V.BLUE, 1), ('POI export', V.RED, 1)]),
         f"The gap is the round-trip loss: {YS[0]['tot'] - YS[0]['exp']:.2f} MWh in Year {xs[0]}, {YS[-1]['tot'] - YS[-1]['exp']:.2f} MWh in Year {xs[-1]}.",
         df5, l5),
        ('6', '6 · What moves Net RTE most?', f'Sensitivity of Net RTE @ POI (Year {sy}) to each assumption — one at a time' + (f' · dashed = Year {y0}' if B else ''),
         t6, V.legend([('Worse assumption', V.RED, 0), ('Better assumption', V.GREEN, 0)] + ([(f'Year {y0}', V.GREYC, 0)] if B else [])),
         'Efficiency gains are capped at 100%, so some “better” bars are shorter than the “worse” ones.', df6, t6),
    ]
    if B is not None:  # chart 1 full width
        key, t, s_, body, lg, tk, df, svg = cards[0]
        show(V.card(t, s_, body, lg, tk), height=560); downloads(key, df, svg)
        rest = cards[1:]
    else:
        rest = cards
    for i in range(0, len(rest), 2):
        cols = st.columns(2, gap='medium')
        for col, cd in zip(cols, rest[i:i + 2]):
            key, t, s_, body, lg, tk, df, svg = cd
            with col:
                show(V.card(t, s_, body, lg, tk)); downloads(key, df, svg)
    if B is not None:
        tbl = pd.DataFrame([
            ('State of health (%)', A['soh'] * 100, B['soh'] * 100), ('Stored in battery (MWh)', A['D'], B['D']),
            ('POI import incl. aux (MWh)', A['tot'], B['tot']), ('POI export (MWh)', A['exp'], B['exp']),
            ('Round-trip loss (MWh)', A['tot'] - A['exp'], B['tot'] - B['exp']), ('Aux share of import (%)', aux / A['tot'] * 100, aux / B['tot'] * 100),
            ('Gross RTE @ PCS (%)', A['g_pcs'] * 100, B['g_pcs'] * 100), ('Gross RTE @ POI (%)', A['g_poi'] * 100, B['g_poi'] * 100),
            ('Net RTE @ POI (%)', A['net'] * 100, B['net'] * 100)], columns=['Metric', f'Year {y0}', f'Year {cmp}'])
        tbl['Change'] = tbl[f'Year {cmp}'] - tbl[f'Year {y0}']
        with st.container(border=True):
            st.markdown(f'**7 · Year {y0} vs Year {cmp} at a glance** — same numbers as the Excel view (RTE rows {18 + y0} and {18 + cmp})')
            st.dataframe(tbl, hide_index=True, use_container_width=True,
                         column_config={c: st.column_config.NumberColumn(c, format='%.2f') for c in tbl.columns[1:]})

# =============================================================================== EXCEL REPLICA
with tab_x:
    a, b, c, d = st.columns([1, 1.4, 1, 1.6])
    ey = a.selectbox('Energy-path year', valid_years, index=0, key='rte_excel_year')
    pw = b.toggle('Show power (MW) at rated POI', value=True, key='rte_power')
    c.download_button('⤓ CSV', pd.concat([r.rte, r.rte_trace.drop(columns=['Year'])], axis=1).to_csv(index=False),
                      file_name='RTE_tables.csv', use_container_width=True)
    d.download_button('⤓ RTE as Excel (live formulas)', rte_excel.build(r), file_name=f'{r.inp["project_name"]}_RTE.xlsx', type='primary',
                      use_container_width=True, help='Same layout and formulas as the validation workbook RTE sheet; edit the yellow cells on the Input sheet and Excel recalculates.')
    st.caption(f'Rows follow the project life: {life} years → Years 0–{life}. Column letters and Excel row ranges are shown for traceability.')
    render_blocks(excel_tables.rte_blocks(r, ey, pw), 'rte_x')
