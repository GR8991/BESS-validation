"""BirdsEye and Duty Cycle pages — KPI tiles, charts (SVG) and Excel-replica HTML, built from engine results."""
import pandas as pd

from core import chart_svg as C
from core.rte_views import E, card, kpis, legend

H_CARD = 525          # frame height for a half-width card
H_FULL = 560          # frame height for a full-width card


# ============================================================================ BirdsEye
def _be(r):
    be = r.birdseye.dropna(subset=['Net_POI_after_safety']).reset_index(drop=True)
    return be


def be_cascade_items(row):
    return [('Battery × SOH', row['E_batt_term_MWh'], 'total'), ('DoD × DC RTE', row['E_batt_term_MWh'] - row['After_DC_RTE'], 'loss'),
            ('DC cable', row['After_DC_RTE'] - row['After_DC_Cable'], 'loss'), ('PCS', row['After_DC_Cable'] - row['After_PCS'], 'loss'),
            ('MV TX', row['After_PCS'] - row['After_TR'], 'loss'), ('AC cable', row['After_TR'] - row['After_AC'], 'loss'),
            ('GSU', row['After_AC'] - row['After_GSU'], 'loss'), ('HV line', row['After_GSU'] - row['After_HVLine'], 'loss'),
            ('Gross POI', row['After_HVLine'], 'sub'), ('Auxiliary', row['AUX_per_cycle_MWh'], 'aux'), ('Net POI', row['Net_POI_per_cycle'], 'sub'),
            ('Safety margin', row['Net_POI_per_cycle'] - row['Net_POI_after_safety'], 'safe'), ('Net after safety', row['Net_POI_after_safety'], 'total')]


def _net_year(r, year, s=None, aux=None, sm=None, **eff):
    inp, d = r.inp, r.d
    J = dict(inp, **d); J.update(eff)
    J['eff_ac_cable'] = J['eff_lv_cable'] * J['eff_mv_cable']; J['eff_gsu'] = J['eff_mv_busbar'] * J['eff_hv_tx']
    s = r.res.soh.get(year) if s is None else s
    aux = d['aux_per_cycle'] if aux is None else aux
    sm = inp['safety_margin'] if sm is None else sm
    eta = J['eff_dc_cable'] * J['eff_pcs'] * J['eff_mv_tx'] * J['eff_ac_cable'] * J['eff_gsu'] * J['eff_hv_line']
    return (inp['bol_mwh'] * s * J['dod'] * J['dc_rte'] * eta - aux) * sm


def be_sensitivity(r, year):
    I = dict(r.inp, **r.d); s = r.res.soh[year]; a = r.d['aux_per_cycle']; sm = r.inp['safety_margin']
    b0 = _net_year(r, year)
    f = lambda **k: _net_year(r, year, **k) - b0
    return b0, [('SOH at this year ±2 pts', f(s=s - 0.02), f(s=min(1.0, s + 0.02))),
                ('PCS efficiency ±1.0 pt', f(eff_pcs=I['eff_pcs'] - 0.01), f(eff_pcs=min(1.0, I['eff_pcs'] + 0.01))),
                ('Auxiliary energy ±20%', f(aux=a * 1.2), f(aux=a * 0.8)),
                ('Safety margin ±1 pt', f(sm=sm - 0.01), f(sm=min(1.0, sm + 0.01))),
                ('HV transformer ±0.5 pt', f(eff_hv_tx=I['eff_hv_tx'] - 0.005), f(eff_hv_tx=min(1.0, I['eff_hv_tx'] + 0.005))),
                ('DC cable ±0.5 pt', f(eff_dc_cable=I['eff_dc_cable'] - 0.005), f(eff_dc_cable=min(1.0, I['eff_dc_cable'] + 0.005)))]


def birdseye_visual(r, y_sel, y_cmp=None):
    """Returns (kpi_html, cards, compare_df). cards = [(key, html, df, svg, height)]."""
    be = _be(r); inp, d = r.inp, r.d; req = inp['energy_mwh']; bol = inp['bol_mwh']
    xs = be['Year'].astype(int).tolist(); O = be['Net_POI_after_safety'].tolist(); N_ = be['Net_POI_per_cycle'].tolist()
    Lg = be['After_HVLine'].tolist(); Dv = be['E_batt_term_MWh'].tolist(); M = be['AUX_per_cycle_MWh'].tolist(); soh = be['SoH'].tolist()
    eolT = float(be['EoL_threshold'].iloc[0]); margins = [o - req for o in O]
    imin = min(range(len(O)), key=lambda i: margins[i]); dc = r.design_check(); ok = dc['ok']
    marks = tuple(v for v in (y_sel, y_cmp) if v is not None) if y_cmp is not None else ()
    sign = lambda v: f"<span style='color:{C.GREEN if v >= 0 else C.ELEC}'>{v:+.2f} MWh vs {req:g} MWh</span>"
    k = kpis([('BoL nameplate', f'{bol:,.2f} MWh', f"{d['n_containers']} × {E(str(r.res.container_name))} {r.res.container_mwh:.3f} MWh · over-capacity {d['oversize_ratio']:.2f}×"),
              (f'Year {xs[0]} net POI (after safety)', f'{O[0]:,.2f} MWh', sign(O[0] - req)),
              (f'Year {xs[-1]} net POI (after safety)', f'{O[-1]:,.2f} MWh', sign(O[-1] - req)),
              ('Design check', f"<span style='color:{C.GREEN if ok else C.ELEC}'>{'PASS ✓' if ok else 'FAIL ✗'}</span>",
               f"{dc['label']} · " + (f"meets {req:g} MWh in {dc['years_meeting']} of {len(xs)} years" + (f"; below from Year {dc['first_below']} (expected for BOL design)" if dc['basis'] == 'bol' and dc['first_below'] is not None else '')
                                       if dc['first_below'] is not None else f"≥ {req:g} MWh in all {len(xs)} years · tightest year {xs[imin]} ({margins[imin]:+.2f})"))])
    cards = []
    # 1 requirement check
    svg = C.lines_ref(xs, [('Net POI after safety', O, C.NET), ('Net POI per cycle (before safety)', N_, C.GREYC)], 'MWh per cycle',
                      lambda v, dd=2: f'{v:,.{dd}f}', refs=[(f'Requirement {req:g}', req, C.ELEC), (f'EoL {eolT:.2f}', eolT, '#9aa0aa')], mark=marks)
    cards.append(('BirdsEye_1_requirement', card('1 · Does the design meet the POI requirement every year?', f'Net energy at the POI per cycle, Years {xs[0]}–{xs[-1]}', svg,
                  legend([('Net POI after safety', C.NET, 1), ('Net POI per cycle', C.GREYC, 1), ('Requirement', C.ELEC, 1), ('EoL threshold (BoL POI × EoL)', '#9aa0aa', 1)]),
                  (f"Net POI after safety stays above {req:g} MWh in every year; the tightest year is Year {xs[imin]} with {margins[imin]:+.2f} MWh." if margins[imin] >= -1e-9 else
                   f"BOL design: Year 0 meets {req:g} MWh ({margins[0]:+.2f}); the plant is below the requirement from Year {dc['first_below']} and ends at {margins[-1]:+.2f} MWh." if dc['basis'] == 'bol' else
                   f"Net POI after safety falls below {req:g} MWh — the worst year is Year {xs[imin]} ({margins[imin]:+.2f} MWh). Use Design Sizing to resize.")),
                  pd.DataFrame({'Year': xs, 'Net POI after safety (MWh)': O, 'Net POI per cycle (MWh)': N_, 'Requirement (MWh)': req, 'EoL threshold (MWh)': eolT}), svg, H_CARD))
    # 2 cascade (one or two years)
    row = be[be['Year'] == y_sel].iloc[0]; it = be_cascade_items(row)
    df2 = pd.DataFrame([(a, b) for a, b, _ in it], columns=['Step', f'Year {y_sel} (MWh)'])
    if y_cmp is None:
        svg = C.cascade(it)
        body = svg; hh = H_CARD
        take = f"Of {row['E_batt_term_MWh']:.2f} MWh in the battery, {row['Net_POI_after_safety']:.2f} MWh is counted at the POI. Auxiliary ({row['AUX_per_cycle_MWh']:.2f} MWh) is the largest single deduction."
        sub = f'Year {y_sel}, one cycle: battery energy × SOH → losses → auxiliary → safety margin → net'
    else:
        row2 = be[be['Year'] == y_cmp].iloc[0]; it2 = be_cascade_items(row2)
        allv = [row['E_batt_term_MWh'], row2['E_batt_term_MWh'], row['Net_POI_after_safety'], row2['Net_POI_after_safety']]
        floor, ceil = min(allv) * 0.9, max(allv) * 1.03
        s1, s2 = C.cascade(it, lo_floor=floor, hi_ceiling=ceil), C.cascade(it2, lo_floor=floor, hi_ceiling=ceil)
        svg = s1
        body = f"<div style='display:grid;grid-template-columns:1fr 1fr;gap:8px'><div><b>Year {y_sel}</b>{s1}</div><div><b>Year {y_cmp}</b>{s2}</div></div>"
        hh = H_FULL
        df2[f'Year {y_cmp} (MWh)'] = [b for _, b, _ in it2]
        take = (f"Battery energy falls {row['E_batt_term_MWh']:.2f} → {row2['E_batt_term_MWh']:.2f} MWh; auxiliary stays {row['AUX_per_cycle_MWh']:.2f} MWh, "
                f"so net after safety goes {row['Net_POI_after_safety']:.2f} → {row2['Net_POI_after_safety']:.2f} MWh.")
        sub = f'Year {y_sel} vs Year {y_cmp}, one cycle (same MWh scale)'
    cards.append(('BirdsEye_2_cascade', card('2 · From battery to POI — energy cascade', sub, body,
                  legend([('Battery / net energy', C.INK, 0), ('Electrical loss', '#E59A92', 0), ('Auxiliary', C.AUX, 0), ('Safety margin', C.SAFE, 0), ('Subtotal', '#5B7FC0', 0)]), take),
                  df2, svg, hh))
    # 3 where the BOL goes
    layers = [('Net POI after safety', O, C.NET), ('Safety margin', [n - o for n, o in zip(N_, O)], C.SAFE), ('Auxiliary', M, C.AUX),
              ('Electrical losses', [dv - l for dv, l in zip(Dv, Lg)], C.ELEC), ('Degradation (SOH)', [bol - dv for dv in Dv], C.DEG)]
    svg = C.stacked_cols(xs, layers, 'MWh per cycle', mark=marks or None)
    cards.append(('BirdsEye_3_bol_split', card('3 · Where does the BOL nameplate go each year?', f'BOL {bol:.2f} MWh split into net delivered, deductions and degradation (MWh per cycle)', svg,
                  legend([(n, c, 0) for n, _, c in layers[::-1]]),
                  f"Degradation grows from {bol - Dv[0]:.2f} to {bol - Dv[-1]:.2f} MWh by Year {xs[-1]}; auxiliary ({M[0]:.2f} MWh) is the same every year."),
                  pd.DataFrame({'Year': xs, **{f'{n} (MWh)': v for n, v, _ in layers}}), svg, H_CARD))
    # 4 headroom
    svg = C.bars(xs, margins, lambda v, dd=2: f'{v:+,.{dd}f}', 'MWh above requirement', mark=marks)
    cards.append(('BirdsEye_4_headroom', card('4 · Headroom over the requirement', f'Net POI after safety − {req:g} MWh, per year', svg,
                  legend([('Headroom (≥ 0)', C.GREEN, 0), ('Shortfall (< 0)', C.ELEC, 0)]),
                  f"Headroom goes from {margins[0]:+.2f} to {margins[-1]:+.2f} MWh. Year {xs[imin]} sets the sizing — this is the year the Overbuild loop checks."),
                  pd.DataFrame({'Year': xs, 'Headroom (MWh)': margins}), svg, H_CARD))
    # 5 net vs SOH
    rs = [s * 100 for s in soh]; rn = [o / O[0] * 100 for o in O]
    svg = C.lines_ref(xs, [('Battery SOH', rs, C.DEG), ('Net POI retained', rn, C.NET)], '% of Year 0', lambda v, dd=1: f'{v:.{dd}f}%', mark=marks)
    cards.append(('BirdsEye_5_net_vs_soh', card('5 · Net energy falls faster than SOH', 'Battery SOH vs net POI energy retained (% of Year 0)', svg,
                  legend([('Battery SOH', C.DEG, 1), ('Net POI retained (net ÷ Year 0)', C.NET, 1)]),
                  f"By Year {xs[-1]} SOH is {rs[-1]:.1f}% but net POI energy is {rn[-1]:.1f}% of Year 0 — the fixed auxiliary energy takes a bigger share as the battery ages."),
                  pd.DataFrame({'Year': xs, 'SOH (%)': rs, 'Net POI retained (%)': rn}), svg, H_CARD))
    # 6 sensitivity
    sy = y_cmp if y_cmp is not None else xs[-1]
    b0, cases = be_sensitivity(r, sy); hm = b0 - req
    svg = C.tornado_mwh(b0, cases, what=f'Year {sy} net POI')
    cards.append(('BirdsEye_6_sensitivity', card(f'6 · What moves the Year {sy} result most?', f'Change in Year {sy} net POI after safety when one assumption changes', svg,
                  legend([('Worse assumption', C.ELEC, 0), ('Better assumption', C.GREEN, 0)]),
                  f"Headroom in Year {sy} is {hm:+.2f} MWh" + (f", so any combination worse than about −{hm:.2f} MWh would fail the requirement." if hm > 0 else '.')),
                  pd.DataFrame(cases, columns=['Assumption', 'Worse (MWh)', 'Better (MWh)']), svg, H_CARD))
    cmp_df = None
    if y_cmp is not None:
        a, b = be[be['Year'] == y_sel].iloc[0], be[be['Year'] == y_cmp].iloc[0]
        rows = [('SOH (%)', a['SoH'] * 100, b['SoH'] * 100), ('Battery energy (MWh)', a['E_batt_term_MWh'], b['E_batt_term_MWh']),
                ('Gross POI (MWh)', a['After_HVLine'], b['After_HVLine']), ('Auxiliary (MWh)', a['AUX_per_cycle_MWh'], b['AUX_per_cycle_MWh']),
                ('Net POI per cycle (MWh)', a['Net_POI_per_cycle'], b['Net_POI_per_cycle']), ('Net POI after safety (MWh)', a['Net_POI_after_safety'], b['Net_POI_after_safety']),
                ('Headroom vs requirement (MWh)', a['Net_POI_after_safety'] - req, b['Net_POI_after_safety'] - req)]
        cmp_df = pd.DataFrame(rows, columns=['Metric', f'Year {y_sel}', f'Year {y_cmp}'])
        cmp_df['Change'] = cmp_df[f'Year {y_cmp}'] - cmp_df[f'Year {y_sel}']
    return k, cards, cmp_df


# ============================================================================ Excel replicas
XCSS = """<style>.xr{font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif;font-size:12.5px;color:#262730}
.xr table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:12px}
.xr th{background:#F2F2F2;color:#191919;font-weight:700;padding:5px 5px;border:1px solid #d9d9d9;font-size:11px;line-height:1.2}
.xr th .cl{display:block;font-size:9.5px;color:#888;font-weight:600}
.xr td{padding:3px 6px;border:1px solid #e9ebef;text-align:right;white-space:nowrap} .xr td:first-child{text-align:center}
.xr .blk{margin:12px 0 6px;font-weight:700;color:#fff;padding:7px 12px;border-radius:6px;font-size:14px;display:flex;justify-content:space-between;background:#1F2937}
.xr .blk small{font-weight:400;opacity:.8}
.xr .t{background:#FCE8E6;color:#B42318;font-weight:700} .xr .f{background:#E2F0D9;color:#1B7F4B;font-weight:600} .xr .net{font-weight:700}
.xr .warn{border-left:4px solid #e0a100;background:#fff8e6;padding:9px 13px;border-radius:6px;font-size:13px;margin:8px 0}
.xr .wrap{overflow-x:auto}
</style>"""

BE_HDR = ['Year', 'Nameplate MWh', 'SoH', 'E_batt_term_MWh', 'DoD', 'DC RTE', 'After_DC_Cable', 'After_PCS', 'After_TR', 'After_AC', 'After_GSU',
          'After_HVLine', 'AUX_per_cycle_MWh', 'Net_POI_per_cycle', 'Net_POI_after_safety', 'BoL_POI_capacity', 'EoL_threshold', 'Reached_EOL']
BE_KEYS = ['Year', 'Nameplate_MWh', 'SoH', 'E_batt_term_MWh', 'After_DoD', 'After_DC_RTE', 'After_DC_Cable', 'After_PCS', 'After_TR', 'After_AC',
           'After_GSU', 'After_HVLine', 'AUX_per_cycle_MWh', 'Net_POI_per_cycle', 'Net_POI_after_safety', 'BoL_POI_capacity', 'EoL_threshold', 'Reached_EOL']
SITE_HDR = ['Years', 'Site_Aux per cycle_MWh', 'Net_POI_per_cycle', 'Net_POI_after_safety', 'BoL_POI_capacity', 'EoL_threshold', 'Reached_EOL']
SITE_KEYS = ['Year', 'Site_Aux_per_cycle_MWh', 'Net_POI_per_cycle', 'Net_POI_after_safety', 'BoL_POI_capacity', 'EoL_threshold', 'Reached_EOL']
DC_HDR = ['Year', 'SoH', 'Cycles_per_Day', 'Annual_cycles', 'E_batt_term_MWh', 'Annual_throughput_DC', 'After_DC_Cable', 'After_PCS', 'After_TR',
          'After_AC', 'GSU', 'HV line loss', 'Gross_POI_Annual', 'AUX_Annual', 'Net_POI_Annual', 'Net_POI_after_safety', 'BoL_POI_capacity',
          'EoL_threshold', 'Reached_EOL']
DC_KEYS = ['Year', 'SoH', 'Cycles_per_Day', 'Annual_cycles', 'E_batt_term_MWh', 'Annual_throughput_DC', 'After_DC_Cable', 'After_PCS', 'After_TR',
           'After_AC', 'GSU', 'HV_line', 'Gross_POI_Annual', 'AUX_Annual', 'Net_POI_Annual', 'Net_POI_after_safety', 'BoL_POI_capacity',
           'EoL_threshold', 'Reached_EOL']


def _cell(k, v):
    if v is None or (isinstance(v, float) and v != v):
        return '<td></td>'
    if k == 'Reached_EOL':
        return f"<td class='{'t' if v else 'f'}'>{'TRUE' if v else 'FALSE'}</td>"
    if k in ('Year', 'Annual_cycles'):
        return f'<td>{int(v)}</td>'
    if k == 'SoH':
        return f'<td>{v * 100:.2f}%</td>'
    if k == 'Cycles_per_Day':
        return f'<td>{v:g}</td>'
    return f"<td class='{'net' if k == 'Net_POI_after_safety' else ''}'>{v:,.2f}</td>"


def _table(df, keys, hdr, letters, year_offset=0):
    head = '<tr>' + ''.join(f"<th><span class='cl'>{l}</span>{E(h)}</th>" for l, h in zip(letters, hdr)) + '</tr>'
    rows = ''.join('<tr>' + ''.join(_cell(k, (rw['Year'] + year_offset) if k == 'Year' else rw.get(k)) for k in keys) + '</tr>' for rw in df.to_dict('records'))
    return f"<div class='wrap'><table>{head}{rows}</table></div>"


def birdseye_excel_html(r):
    life = int(r.inp['years'])
    return (f"<div class='xr'>{XCSS}<div class='blk'>BIRDSEYE — PER-CYCLE ENERGY CASCADE<small>Excel A1:R{life + 2} · rows = Years 1–{life + 1} "
            f"(Excel numbering; Year 1 = BOL / SOH year 0)</small></div>{_table(r.birdseye, BE_KEYS, BE_HDR, 'ABCDEFGHIJKLMNOPQR', 1)}"
            f"<div class='blk'>SITE-LEVEL AUX BLOCK<small>Excel L29:R{29 + life + 1}</small></div>"
            "<div class='warn'>⚠ <b>Workbook check (replicated as-is):</b> this block compares Net POI after safety (which already includes container aux) "
            "with a BoL threshold that excludes it, so “Reached_EOL” can turn TRUE early although the main table never reaches EoL. "
            "Review before relying on this flag.</div>"
            f"<div style='max-width:900px'>{_table(r.site, SITE_KEYS, SITE_HDR, 'LMNOPQR', 1)}</div></div>")


def duty_warning(r):
    inp = r.inp
    return (f"⚠ <b>Workbook check:</b> Annual cycles = days per year ({inp['days_per_year']}) in DutyCycle!D, while BoL capacity and the EoL threshold use "
            f"{inp['cycles_per_day']:g} cycles/day, and annual aux is for one container. The tool replicates the workbook exactly — chart 5 shows the effect.")


def duty_excel_html(r):
    n = len(r.duty)
    return (f"<div class='xr'>{XCSS}<div class='blk'>DUTY CYCLE — ANNUAL THROUGHPUT<small>Excel A1:S{n + 1} · rows = Years 1–{n} "
            f"(Year 1 uses the Year-0 SOH, as in the workbook)</small></div><div class='warn'>{duty_warning(r)}</div>"
            f"{_table(r.duty, DC_KEYS, DC_HDR, 'ABCDEFGHIJKLMNOPQRS')}</div>")


# ============================================================================ Duty Cycle
def duty_visual(r, y_sel):
    du = r.duty.dropna(subset=['Net_POI_after_safety']).reset_index(drop=True); inp = r.inp; bol = inp['bol_mwh']
    dx = du['Year'].astype(int).tolist(); F_ = du['Annual_throughput_DC'].tolist(); Lp = du['Gross_POI_Annual'].tolist()
    P_ = du['Net_POI_after_safety'].tolist(); Na = du['AUX_Annual'].tolist(); Oa = du['Net_POI_Annual'].tolist()
    Qb = float(du['BoL_POI_capacity'].iloc[0]); Re = float(du['EoL_threshold'].iloc[0])
    cum, s = [], 0
    for v in P_:
        s += v; cum.append(s / 1000)
    yoy = [(P_[i] / P_[i - 1] - 1) * 100 for i in range(1, len(P_))]
    fm0 = lambda v, dd=0: f'{v:,.{dd}f}'
    k = kpis([('Annual cycles (workbook)', f"{inp['days_per_year']}",
               f"<span style='color:#b26a00'>⚠ {inp['cycles_per_day']:g} cyc/d × {inp['days_per_year']} = {inp['cycles_per_day'] * inp['days_per_year']:.2f} if corrected</span>"),
              (f'Year {dx[0]} DC throughput', f'{F_[0]:,.0f} MWh', f'{F_[0] / bol:,.0f} × BOL nameplate' if bol else ''),
              (f'Year {dx[0]} net POI (after safety)', f'{P_[0]:,.0f} MWh', f'{P_[0] / F_[0] * 100:.1f}% of DC throughput' if F_[0] else ''),
              (f'Lifetime net POI ({len(dx)} yr)', f'{cum[-1]:,.1f} GWh', f'avg {cum[-1] * 1000 / len(dx):,.0f} MWh per year')])
    cards = []
    svg = C.lines_ref(dx, [('DC throughput', F_, C.INK), ('Gross POI', Lp, '#5B7FC0'), ('Net POI after safety', P_, C.NET)], 'MWh per year', fm0)
    cards.append(('DutyCycle_1_annual', card('1 · Annual energy over life', f'DC throughput, gross POI and net POI after safety (MWh per year), Years {dx[0]}–{dx[-1]}', svg,
                  legend([('DC throughput', C.INK, 1), ('Gross POI', '#5B7FC0', 1), ('Net POI after safety', C.NET, 1)]),
                  f"Net POI after safety goes from {P_[0]:,.0f} to {P_[-1]:,.0f} MWh per year ({(P_[-1] / P_[0] - 1) * 100:+.1f}%)."),
                  pd.DataFrame({'Year': dx, 'DC throughput (MWh)': F_, 'Gross POI (MWh)': Lp, 'Net POI after safety (MWh)': P_}), svg, H_CARD))
    svg = C.lines_ref(dx, [('Cumulative net POI', cum, C.NET)], 'GWh', lambda v, dd=1: f'{v:,.{dd}f}', area=0)
    mid = min(9, len(cum) - 1)
    cards.append(('DutyCycle_2_cumulative', card('2 · Cumulative energy delivered at the POI', 'Running total of net POI after safety (GWh)', svg,
                  legend([('Cumulative net POI after safety', C.NET, 1)]),
                  f"The plant delivers {cum[mid]:,.1f} GWh in the first {mid + 1} years and {cum[-1]:,.1f} GWh over {len(dx)} years."),
                  pd.DataFrame({'Year': dx, 'Cumulative net POI (GWh)': cum}), svg, H_CARD))
    r0 = du[du['Year'] == y_sel].iloc[0]
    items = [('DC throughput', r0['Annual_throughput_DC'], 'total'), ('DC cable', r0['Annual_throughput_DC'] - r0['After_DC_Cable'], 'loss'),
             ('PCS', r0['After_DC_Cable'] - r0['After_PCS'], 'loss'), ('MV TX', r0['After_PCS'] - r0['After_TR'], 'loss'),
             ('AC cable', r0['After_TR'] - r0['After_AC'], 'loss'), ('GSU', r0['After_AC'] - r0['GSU'], 'loss'), ('HV line', r0['GSU'] - r0['HV_line'], 'loss'),
             ('Gross POI', r0['Gross_POI_Annual'], 'sub'), ('Auxiliary', r0['AUX_Annual'], 'aux'), ('Net POI', r0['Net_POI_Annual'], 'sub'),
             ('Safety margin', r0['Net_POI_Annual'] - r0['Net_POI_after_safety'], 'safe'), ('Net after safety', r0['Net_POI_after_safety'], 'total')]
    svg = C.cascade(items, dec=0)
    cards.append(('DutyCycle_3_cascade', card(f'3 · Where does Year {y_sel} throughput go?', f'Year {y_sel} annual cascade: DC throughput → stage losses → auxiliary → safety margin (MWh)', svg,
                  legend([('Throughput / net', C.INK, 0), ('Electrical loss', '#E59A92', 0), ('Auxiliary', C.AUX, 0), ('Safety margin', C.SAFE, 0), ('Subtotal', '#5B7FC0', 0)]),
                  f"PCS conversion is the largest annual loss ({r0['After_DC_Cable'] - r0['After_PCS']:,.0f} MWh); annual aux in the workbook is {r0['AUX_Annual']:,.2f} MWh."),
                  pd.DataFrame([(a, b) for a, b, _ in items], columns=['Step', f'Year {y_sel} (MWh)']), svg, H_CARD))
    if yoy:
        svg = C.bars(dx[1:], yoy, lambda v, dd=2: f'{v:+.{dd}f}%', '% change vs previous year')
        tail = yoy[2:] or yoy
        i = yoy.index(min(yoy))
        take = f"The steepest drop is {min(yoy):.2f}% (Year {dx[i]} → {dx[i + 1]}); from Year {dx[min(2, len(dx) - 1)]} on the change averages {sum(tail) / len(tail):.2f}% per year."
    else:
        svg, take = '', 'Needs at least two years.'
    cards.append(('DutyCycle_4_yoy', card('4 · Year-on-year change in net POI', 'Change in net POI after safety vs the previous year (%)', svg,
                  legend([('Decline', C.ELEC, 0), ('Increase', C.GREEN, 0)]), take),
                  pd.DataFrame({'Year': dx[1:], 'Change vs previous year (%)': yoy}), svg, H_CARD))
    svg = C.lines_ref(dx, [('Net POI after safety (annual)', P_, C.NET)], 'MWh per year', fm0, refs=[(f'BoL {Qb:,.0f}', Qb, '#5B7FC0'), (f'EoL {Re:,.0f}', Re, '#9aa0aa')])
    cards.append(('DutyCycle_5_workbook_check', card('5 · Workbook check: annual basis', f"Net POI annual ({inp['days_per_year']} cycles/yr) vs BoL POI capacity and EoL threshold (cycles/day basis)", svg,
                  legend([(f"Net POI after safety ({inp['days_per_year']} cycles)", C.NET, 1), (f"BoL POI capacity ({inp['cycles_per_day']:g} cycles/day)", '#5B7FC0', 1), ('EoL threshold', '#9aa0aa', 1)]),
                  "The two sides use different cycle counts, so “Reached_EOL” compares unlike quantities. Confirm the intended basis before using this flag."),
                  pd.DataFrame({'Year': dx, 'Net POI after safety (MWh)': P_, 'BoL POI capacity (MWh)': Qb, 'EoL threshold (MWh)': Re}), svg, H_CARD))
    lay = [('Net POI after safety', P_, C.NET), ('Safety margin', [o - p for o, p in zip(Oa, P_)], C.SAFE), ('Auxiliary', Na, C.AUX),
           ('Electrical losses', [f - l for f, l in zip(F_, Lp)], C.ELEC)]
    svg = C.stacked_cols(dx, lay, 'MWh per year', mark=(y_sel,))
    cards.append(('DutyCycle_6_split', card('6 · Where does each year’s throughput go?', 'Annual DC throughput split into net delivered, safety margin, auxiliary and electrical losses (MWh)', svg,
                  legend([(n, c, 0) for n, _, c in lay[::-1]]),
                  f"About {P_[0] / F_[0] * 100:.1f}% of DC throughput reaches the POI after the safety margin; electrical losses are about {(F_[0] - Lp[0]) / F_[0] * 100:.1f}%."),
                  pd.DataFrame({'Year': dx, **{f'{n} (MWh)': v for n, v, _ in lay}}), svg, H_CARD))
    return k, cards
