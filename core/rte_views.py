"""RTE tab — HTML/SVG builders for the 'Visual insights' and 'Excel' views.

Every number comes from engine.compute() (result.rte and result.rte_trace),
which reproduces the validation workbook's RTE sheet. Nothing is recalculated
differently here; the sensitivity chart re-runs the same formulas with one
assumption changed at a time.
"""
import html
import json
import math
import os

from core.engine import STAGES

E = html.escape
RED, BLUE, AMB, INK, MUT, GRID, GREYC, GREEN = '#B42318', '#2459A9', '#D97706', '#191919', '#666666', '#E6E8EC', '#6B7280', '#1B7F4B'
TEXT = json.load(open(os.path.join(os.path.dirname(__file__), 'rte_text.json')))


# ======================================================================= numbers
def _I(r):
    return dict(r.inp, **r.d)


def year_data(r, y, over=None, aux=None):
    """Round-trip numbers for one year (same formulas as RTE!D:S and the loss trace)."""
    I = _I(r)
    if over:
        I.update(over)
        I['eff_ac_cable'] = I['eff_lv_cable'] * I['eff_mv_cable']
        I['eff_gsu'] = I['eff_mv_busbar'] * I['eff_hv_tx']
    aux = r.d['aux_per_cycle'] if aux is None else aux
    s = r.res.soh.get(y)
    if s is None:
        return None
    D = r.inp['bol_mwh'] * s * I['dod']
    dl, rem = [], D
    for _, k in STAGES:
        l = rem * (1 - I[k]); dl.append(l); rem -= l
    exp = D
    for _, k in STAGES:
        exp *= I[k]
    cum, prev = I['dc_rte'], D / I['dc_rte']
    dcl, cl = prev - D, []
    for _, k in STAGES:
        cum *= I[k]; cur = D / cum; cl.append(cur - prev); prev = cur
    imp = prev
    pcs_out = D * I['eff_dc_cable'] * I['eff_pcs']
    pcs_in = D / (I['dc_rte'] * I['eff_dc_cable'] * I['eff_pcs'])
    return dict(year=y, soh=s, D=D, dl=dl, exp=exp, cl=cl, dcl=dcl, imp=imp, aux=aux, tot=imp + aux,
                g_pcs=pcs_out / pcs_in, g_poi=exp / imp, net=exp / (imp + aux), pcs_out=pcs_out)


def years(r):
    return [v for v in (year_data(r, y) for y in range(int(r.inp['years']) + 1)) if v]


def register(r):
    """RTE!A90:F99 — loss assumption register."""
    I = _I(r)
    keys = {'DC cable': 'eff_dc_cable', 'PCS': 'eff_pcs', 'MV transformer': 'eff_mv_tx', 'LV cable': 'eff_lv_cable',
            'MV cable': 'eff_mv_cable', 'AC collection subtotal': 'eff_ac_cable', 'MV busbar': 'eff_mv_busbar',
            'HV transformer': 'eff_hv_tx', 'GSU subtotal': 'eff_gsu', 'HV line': 'eff_hv_line'}
    return [dict(stage=row[0], cell=row[1], eff=I[keys[row[0]]], loss=1 - I[keys[row[0]]], treatment=row[4], note=row[5])
            for row in TEXT['reg']]


def sensitivity(r, y):
    base = year_data(r, y)['net']; I = _I(r); out = []
    for n, k, dv in [('PCS efficiency ±1.0 pt', 'eff_pcs', 0.01), ('HV transformer ±0.5 pt', 'eff_hv_tx', 0.005),
                     ('DC cable ±0.5 pt', 'eff_dc_cable', 0.005), ('MV transformer ±0.5 pt', 'eff_mv_tx', 0.005),
                     ('HV line ±0.5 pt', 'eff_hv_line', 0.005), ('MV cable ±0.5 pt', 'eff_mv_cable', 0.005)]:
        lo = year_data(r, y, {k: max(0.0001, I[k] - dv)})['net'] - base
        hi = year_data(r, y, {k: min(1.0, I[k] + dv)})['net'] - base
        out.append((n, lo, hi))
    a = r.d['aux_per_cycle']
    out.append(('Auxiliary energy ±20%', year_data(r, y, aux=a * 1.2)['net'] - base, year_data(r, y, aux=a * 0.8)['net'] - base))
    return base, out


# ======================================================================= SVG helpers
def _lin(d0, d1, r0, r1):
    return lambda v: r0 + (v - d0) / ((d1 - d0) or 1) * (r1 - r0)


def _nice(lo, hi, n=5):
    span = (hi - lo) or 1
    step = 10 ** math.floor(math.log10(span / n))
    for m in (1, 2, 2.5, 5, 10):
        if span / (step * m) <= n:
            step *= m; break
    a = math.floor(lo / step) * step; b = math.ceil(hi / step) * step
    ticks, t = [], a
    while t <= b + 1e-9:
        ticks.append(round(t, 10)); t += step
    return a, b, ticks


def _fmt(v, dec=2):
    return f'{v:,.{dec}f}'


CSS = f"""<style>
.rx{{font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif;color:{INK};font-size:13px}}
.rx .card{{border:1px solid #e3e5ea;border-radius:10px;padding:14px 16px 8px;background:#fff;margin-bottom:4px}}
.rx .ct{{font-weight:700;font-size:15px}} .rx .cs{{color:{MUT};font-size:12.5px;margin:2px 0 6px}}
.rx .lg{{display:flex;gap:16px;font-size:12.5px;margin:2px 0 4px;flex-wrap:wrap}} .rx .lg i{{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:middle}}
.rx .take{{font-size:13px;background:#F7F8FA;border-radius:6px;padding:6px 10px;margin:4px 0 6px}}
.rx .kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}}
.rx .kpi{{border:1px solid #e3e5ea;border-top:3px solid #F92B00;border-radius:10px;padding:11px 14px;background:#fff}}
.rx .kpi .l{{font-size:12.5px;color:{MUT}}} .rx .kpi .v{{font-size:23px;font-weight:700;margin-top:2px}} .rx .kpi .d{{font-size:12.5px;color:{MUT}}}
.rx svg .tk{{font-size:11px;fill:{MUT}}} .rx svg .tk2{{font-size:12px;fill:{INK}}} .rx svg .dl{{font-size:11.5px;fill:{INK};font-weight:600}}
.rx svg .nl{{font-size:12px;fill:{INK};font-weight:600}} .rx svg .nv{{font-weight:400;fill:{MUT}}}
</style>"""


def legend(items):
    return "<div class='lg'>" + ''.join(f"<span><i style='background:{c}{';height:3px;border-radius:2px' if ln else ''}'></i>{E(n)}</span>"
                                        for n, c, ln in items) + "</div>"


def card(title, sub, body, leg='', take=''):
    return (f"<div class='rx'>{CSS}<div class='card'><div class='ct'>{E(title)}</div><div class='cs'>{E(sub)}</div>{leg}"
            + (f"<div class='take'>{take}</div>" if take else '') + f"{body}</div></div>")


def kpis(tiles):
    return f"<div class='rx'>{CSS}<div class='kpis'>" + ''.join(
        f"<div class='kpi'><div class='l'>{E(a)}</div><div class='v'>{b}</div><div class='d'>{c}</div></div>" for a, b, c in tiles) + "</div></div>"


# ----------------------------------------------------------------------- charts
def line_chart(xs, series, ylab, fmt, mark_years=(), W=740, H=300):
    """series: [(name, values, colour)]; one y axis."""
    P = dict(l=54, r=96, t=22, b=40)
    allv = [v for _, vals, _ in series for v in vals]
    lo, hi, ticks = _nice(min(allv), max(allv), 5)
    y = _lin(lo, hi, H - P['b'], P['t']); x = _lin(xs[0], xs[-1] if len(xs) > 1 else xs[0] + 1, P['l'], W - P['r'])
    g = ''
    for t in ticks:
        g += f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{fmt(t, 0)}</text>"
    for v in mark_years:
        g += (f"<rect x='{x(v) - 7:.1f}' y='{P['t']}' width='14' height='{H - P['t'] - P['b']}' fill='#F92B00' opacity='0.07'/>"
              f"<text x='{x(v):.1f}' y='{P['t'] - 6}' text-anchor='middle' class='tk' style='font-weight:700;fill:{INK}'>Y{v}</text>")
    step = max(1, round(len(xs) / 10))
    for i in range(0, len(xs), step):
        g += f"<text x='{x(xs[i]):.1f}' y='{H - P['b'] + 18}' text-anchor='middle' class='tk'>{xs[i]}</text>"
    g += f"<text x='{(P['l'] + W - P['r']) / 2}' y='{H - 4}' text-anchor='middle' class='tk'>Year</text>"
    g += f"<text transform='translate(13 {H / 2}) rotate(-90)' text-anchor='middle' class='tk'>{E(ylab)}</text>"
    for name, vals, col in series:
        pts = ' '.join(f'{x(xs[i]):.1f},{y(v):.1f}' for i, v in enumerate(vals))
        g += f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='2' stroke-linejoin='round' stroke-linecap='round'/>"
        for i, v in enumerate(vals):  # hover targets
            end = i in (0, len(vals) - 1)
            g += (f"<circle cx='{x(xs[i]):.1f}' cy='{y(v):.1f}' r='{4.5 if end else 7}' fill='{col if end else 'transparent'}' "
                  f"stroke='{'#fff' if end else 'none'}' stroke-width='2'><title>{E(name)} · Year {xs[i]}: {fmt(v)}</title></circle>")
        g += f"<text x='{x(xs[-1]) + 9:.1f}' y='{y(vals[-1]) + 4:.1f}' class='dl'>{fmt(vals[-1])}</text>"
        g += f"<text x='{x(xs[0]):.1f}' y='{y(vals[0]) - 9:.1f}' class='dl'>{fmt(vals[0])}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def sankey(yv, k=None, W=740, H=345):
    k = k or (H - 90) / yv['tot']
    x0, x1, x2, x3, w, top, gap = 20, 250, 480, 700, 22, 30, 14
    g = (f"<rect x='{x0}' y='{top}' width='{w}' height='{yv['tot'] * k:.1f}' rx='3' fill='{BLUE}'><title>POI import incl. aux: {yv['tot']:.2f} MWh</title></rect>"
         f"<text x='{x0}' y='{top - 10}' class='nl'>POI import {yv['tot']:.2f} MWh</text>")
    chg = yv['imp'] - yv['D']
    y, ty = top, top
    for i, (n, v, c) in enumerate([('Auxiliary (added once)', yv['aux'], AMB), ('Charge-path losses', chg, '#7FA3D6'), ('Stored in battery', yv['D'], BLUE)]):
        h = v * k; tx = x1 if i < 2 else x2
        g += (f"<path d='M{x0 + w},{y:.1f} C{(x0 + tx) / 2 + 40},{y:.1f} {(x0 + tx) / 2 - 10},{ty:.1f} {tx},{ty:.1f} L{tx},{ty + h:.1f} "
              f"C{(x0 + tx) / 2 - 10},{ty + h:.1f} {(x0 + tx) / 2 + 40},{y + h:.1f} {x0 + w},{y + h:.1f} Z' fill='{c}' opacity='0.28'><title>{n}: {v:.2f} MWh</title></path>"
              f"<rect x='{tx}' y='{ty:.1f}' width='{w}' height='{max(h, 1):.1f}' rx='3' fill='{c}'><title>{n}: {v:.2f} MWh</title></rect>")
        if i < 2:
            g += f"<text x='{tx + w + 8}' y='{ty + h / 2 + 4:.1f}' class='nl'>{n} <tspan class='nv'>{v:.2f} MWh</tspan></text>"
        y += h; ty += h + gap
    sy = top + (yv['aux'] + chg) * k + 2 * gap
    g += f"<text x='{x2 + w / 2}' y='{sy + yv['D'] * k + 18:.1f}' class='nl' text-anchor='middle'>Stored in battery {yv['D']:.2f} MWh</text>"
    y, ty = sy, sy - 40
    for n, v, c in [('Discharge-path losses', yv['D'] - yv['exp'], '#E59A92'), ('POI export', yv['exp'], RED)]:
        h = v * k
        g += (f"<path d='M{x2 + w},{y:.1f} C{(x2 + x3) / 2},{y:.1f} {(x2 + x3) / 2},{ty:.1f} {x3},{ty:.1f} L{x3},{ty + h:.1f} "
              f"C{(x2 + x3) / 2},{ty + h:.1f} {(x2 + x3) / 2},{y + h:.1f} {x2 + w},{y + h:.1f} Z' fill='{c}' opacity='0.28'><title>{n}: {v:.2f} MWh</title></path>"
              f"<rect x='{x3}' y='{ty:.1f}' width='{w}' height='{max(h, 1):.1f}' rx='3' fill='{c}'><title>{n}: {v:.2f} MWh</title></rect>"
              f"<text x='{x3 - 8}' y='{ty + (h / 2 if h > 30 else -6) + 4:.1f}' class='nl' text-anchor='end'>{n} <tspan class='nv'>{v:.2f} MWh</tspan></text>")
        y += h; ty += h + gap
    return f"<svg viewBox='0 0 {W + 40} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def _levels(yv):
    L = [yv['D']]; c = yv['D']
    for l in yv['dl']:
        c -= l; L.append(c)
    return L


def waterfall(yv, ref=None, W=740, H=330):
    """Discharge waterfall for yv; ref (optional) = comparison year shown as a dashed level line."""
    P = dict(l=54, r=16, t=22, b=62)
    vals = _levels(yv) + (_levels(ref) if ref else [])
    lo, hi, ticks = _nice(min(vals) * 0.985, max(vals) * 1.005, 5)
    lo = max(lo, min(vals) - (max(vals) - min(vals)) * 0.6)
    lo, hi, ticks = _nice(lo, hi, 5)
    y = _lin(lo, hi, H - P['b'], P['t'])
    g = ''.join(f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{t:g}</text>" for t in ticks)
    cats = ['Battery DC'] + [n for n, _ in STAGES] + ['POI export']
    n = len(cats); band = (W - P['l'] - P['r']) / n; bw = band * 0.55
    if ref:
        L0 = _levels(ref); pts = []
        for i in range(n):
            lv = L0[min(i, len(L0) - 1)]
            pts += [f'{P["l"] + band * i:.1f},{y(lv):.1f}', f'{P["l"] + band * (i + 1):.1f},{y(lv):.1f}']
        g += f"<polyline points='{' '.join(pts)}' fill='none' stroke='{GREYC}' stroke-width='1.5' stroke-dasharray='5 4'><title>Year {ref['year']} level</title></polyline>"
    cur = yv['D']
    for i, c in enumerate(cats):
        cx = P['l'] + band * i + band / 2
        if i in (0, n - 1):
            v = yv['D'] if i == 0 else yv['exp']; col = INK if i == 0 else RED
            g += (f"<path d='M{cx - bw / 2:.1f},{y(lo):.1f} V{y(v) + 4:.1f} q0,-4 4,-4 H{cx + bw / 2 - 4:.1f} q4,0 4,4 V{y(lo):.1f} Z' fill='{col}'>"
                  f"<title>{c} (Year {yv['year']}): {v:.2f} MWh</title></path>")
            extra = f" <tspan class='nv' style='font-size:10.5px'>(Y{ref['year']} {(ref['D'] if i == 0 else ref['exp']):.2f})</tspan>" if ref else ''
            g += f"<text x='{cx:.1f}' y='{y(max(v, (ref['D'] if (ref and i == 0) else (ref['exp'] if ref else v)))) - 8:.1f}' text-anchor='middle' class='dl'>{v:.2f}{extra}</text>"
        else:
            l = yv['dl'][i - 1]; top, bot = cur, cur - l
            g += (f"<rect x='{cx - bw / 2:.1f}' y='{y(top):.1f}' width='{bw:.1f}' height='{max(y(bot) - y(top), 1.5):.1f}' rx='2' fill='#E59A92'>"
                  f"<title>{c} loss: {l:.3f} MWh</title></rect>")
            if l > 0.1:
                g += f"<text x='{cx:.1f}' y='{y(bot) + 14:.1f}' text-anchor='middle' class='dl'>−{l:.2f}</text>"
            cur = bot
        a, _, b = c.partition(' ')
        g += f"<text x='{cx:.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{E(a)}</text>"
        if b:
            g += f"<text x='{cx:.1f}' y='{H - P['b'] + 30}' text-anchor='middle' class='tk'>{E(b)}</text>"
    g += f"<text transform='translate(13 {(H - P['b']) / 2}) rotate(-90)' text-anchor='middle' class='tk'>MWh (axis starts at {lo:g})</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def hbars(rows, colours, xlabel, W=740, H=330):
    """rows: [(label, [v1, v2])] → paired horizontal bars."""
    P = dict(l=170, r=70, t=10, b=30)
    mx = max(v for _, vs in rows for v in vs) * 1.08
    _, mxn, ticks = _nice(0, mx, 6)
    x = _lin(0, mxn, P['l'], W - P['r'])
    band = (H - P['t'] - P['b']) / len(rows); bh = min(10, band * 0.32); g = ''
    for t in ticks:
        g += f"<line x1='{x(t):.1f}' x2='{x(t):.1f}' y1='{P['t']}' y2='{H - P['b']}' stroke='{GRID}'/><text x='{x(t):.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{t:g}</text>"
    for i, (n, vs) in enumerate(rows):
        cy = P['t'] + band * i + band / 2
        g += f"<text x='{P['l'] - 10}' y='{cy + 4:.1f}' text-anchor='end' class='tk2'>{E(n)}</text>"
        for j, (v, c) in enumerate(zip(vs, colours(n))):
            yy = cy - bh - 1 + j * (bh + 2)
            if v <= 1e-9:
                continue
            wv = max(x(v) - x(0), 2)
            g += (f"<path d='M{x(0):.1f},{yy:.1f} h{max(wv - 3, 0):.1f} q3,0 3,3 v{max(bh - 6, 0):.1f} q0,3 -3,3 h-{max(wv - 3, 0):.1f} Z' fill='{c}'>"
                  f"<title>{E(n)}: {v:.3f} MWh</title></path><text x='{x(0) + wv + 5:.1f}' y='{yy + bh - 1:.1f}' class='dl'>{v:.2f}</text>")
    g += f"<text x='{(P['l'] + W - P['r']) / 2}' y='{H - 2}' text-anchor='middle' class='tk'>{E(xlabel)}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def tornado(base, cases, ref=None, W=740, H=330):
    P = dict(l=170, r=60, t=14, b=34)
    order = sorted(range(len(cases)), key=lambda i: -(abs(cases[i][1]) + abs(cases[i][2])))
    allv = [abs(v) * 100 for c in cases + (ref[1] if ref else []) for v in c[1:]]
    m = max(allv) * 1.25 or 1
    _, mm, _ = _nice(0, m, 4); x = _lin(-mm, mm, P['l'], W - P['r'])
    _, _, ticks = _nice(-mm, mm, 6)
    band = (H - P['t'] - P['b']) / len(cases); bh = min(22, band * 0.6); g = ''
    for t in ticks:
        g += f"<line x1='{x(t):.1f}' x2='{x(t):.1f}' y1='{P['t']}' y2='{H - P['b']}' stroke='{'#9aa0aa' if abs(t) < 1e-9 else GRID}'/><text x='{x(t):.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{t:+g}</text>"
    for r_, i in enumerate(order):
        n, dn, up = cases[i]; cy = P['t'] + band * r_ + band / 2
        g += f"<text x='{P['l'] - 10}' y='{cy + 4:.1f}' text-anchor='end' class='tk2'>{E(n)}</text>"
        for j, (v, c) in enumerate(((dn * 100, RED), (up * 100, GREEN))):
            a, b = sorted((x(0), x(v)))
            g += f"<rect x='{a:.1f}' y='{cy - bh / 2:.1f}' width='{max(b - a, 1.5):.1f}' height='{bh:.1f}' rx='3' fill='{c}' opacity='0.85'><title>{E(n)}: {v:+.2f} pts</title></rect>"
            lim = (a, b)
            if ref:
                v0 = ref[1][i][1 + j] * 100; a0, b0 = sorted((x(0), x(v0)))
                g += f"<rect x='{a0:.1f}' y='{cy - bh / 2 - 3:.1f}' width='{max(b0 - a0, 1.5):.1f}' height='{bh + 6:.1f}' rx='3' fill='none' stroke='{GREYC}' stroke-width='1.2' stroke-dasharray='3 2'><title>Year {ref[2]}: {v0:+.2f} pts</title></rect>"
                lim = (min(a, a0), max(b, b0))
            g += f"<text x='{(lim[1] + 5) if v > 0 else (lim[0] - 5):.1f}' y='{cy + 4:.1f}' text-anchor='{'start' if v > 0 else 'end'}' class='dl'>{v:+.2f}</text>"
    g += f"<text x='{x(0):.1f}' y='{H - 2}' text-anchor='middle' class='tk'>Change in Net RTE @ POI (percentage points) · base {base * 100:.2f}%</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


# ======================================================================= Excel view
XCSS = """<style>
.xr{font-family:'Source Sans 3','Segoe UI',Helvetica,Arial,sans-serif;color:#262730;font-size:13px}
.xr .ttl{background:#1F2937;color:#fff;font-weight:700;font-size:19px;padding:12px 16px;border-radius:8px 8px 0 0}
.xr .sub{background:#F3F4F6;color:#555;font-style:italic;padding:8px 16px;border-radius:0 0 8px 8px;margin-bottom:12px}
.xr .blk{margin:18px 0 6px;font-weight:700;color:#fff;padding:7px 12px;border-radius:6px;font-size:14px;display:flex;justify-content:space-between}
.xr .blk small{font-weight:400;opacity:.8}
.xr .rule{border:1px solid #dbe3ee;border-radius:6px;padding:8px 12px;margin:4px 0;background:#fff;line-height:1.45}
.xr table{border-collapse:collapse;width:100%;font-size:12px;font-variant-numeric:tabular-nums}
.xr th{padding:5px 6px;font-weight:700;font-size:11.5px;text-align:center;border:1px solid #fff;line-height:1.2}
.xr th .cl{display:block;font-size:9.5px;opacity:.65;font-weight:600}
.xr td{padding:3px 6px;border:1px solid #e9ebef;text-align:right} .xr td:first-child{text-align:center}
.xr .two{display:grid;grid-template-columns:1fr 1fr;gap:14px} .xr .two>div{min-width:0;overflow-x:auto}
.xr .cap{font-weight:700;color:#fff;padding:6px 10px;text-align:center;font-size:13.5px}
.xr table.tr th{font-size:10px;padding:4px 3px} .xr table.tr td{font-size:11px;padding:3px 4px} .xr td.st{white-space:nowrap;font-size:10.5px;font-weight:600}
.xr .dgm{border:1px solid #e3e5ea;border-radius:8px;padding:12px;background:#fff}
.xr .note2{color:#6b6f7b;font-size:12px;margin-bottom:8px}
.xr .lane{display:flex;align-items:stretch} .xr .lab{width:104px;border:1.5px solid;border-radius:8px;padding:8px;display:flex;flex-direction:column;justify-content:center;margin-right:8px;flex:none}
.xr .lab b{font-size:15px} .xr .lab span{font-size:11px}
.xr .bx{flex:1;border:1.5px solid;border-radius:8px;padding:7px 6px;text-align:center;min-width:0}
.xr .bx b{display:block;font-size:12.5px} .xr .bx span{display:block;font-size:10.5px;color:#6b6f7b}
.xr .bx .v{font-size:15px;font-weight:700;margin-top:4px} .xr .bx .p{font-size:10.5px;color:#444} .xr .bx .l{font-size:10px;color:#888;margin-top:2px}
.xr .ar{width:14px;display:flex;align-items:center;justify-content:center;font-size:11px;flex:none}
.xr .bnd{display:grid;grid-template-columns:112px repeat(8,1fr);font-size:11px;margin:5px 0 7px;color:#B42318}
.xr .rtes{display:flex;gap:18px;margin:10px 0 4px;font-size:13px;flex-wrap:wrap}
.xr .fn{font-size:11.5px;color:#555;line-height:1.5;border-top:1px dashed #e3e5ea;padding-top:6px;margin-top:6px}
</style>"""

DIAG_STAGES = [('Battery / Container', 'DC terminals'), ('DC Cable', 'DC-side loss'), ('PCS', 'DC ↔ AC conversion'),
               ('MV Transformer', 'PCS LV → MV'), ('34.5 kV Collector', 'AC collection losses'), ('GSU / HV Transformer', 'MV → HV'),
               ('HV Line', 'HV network loss'), ('POI Meter', 'Grid boundary')]


def energy_path_html(r, yv, show_power=True):
    I = _I(r)
    effs = [None, I['eff_dc_cable'], I['eff_pcs'], I['eff_mv_tx'], I['eff_ac_cable'], I['eff_gsu'], I['eff_hv_line'], None]
    dE = [yv['D']]
    for e in effs[1:7]:
        dE.append(dE[-1] * e)
    dE.append(dE[-1])
    cE, c = [yv['D']], yv['D'] / I['dc_rte']
    for e in effs[1:7]:
        c = c / e; cE.append(c)
    cE.append(c)
    mw = r.inp['power_mw']; pw = [None] * 8; pw[7] = pw[6] = mw
    for i in range(6, 0, -1):
        pw[i - 1] = pw[i] / effs[i]
    dl = [0] + [dE[i - 1] - dE[i] for i in range(1, 7)] + [0]
    cl = [0] + [cE[i] - cE[i - 1] for i in range(1, 7)] + [0]

    def box(i, col, bg, val, sub2, loss):
        n, sub = DIAG_STAGES[i]
        return (f"<div class='bx' style='border-color:{col};background:{bg}'><b>{n}</b><span>{sub}</span>"
                f"<div class='v' style='color:{col}'>{val:,.2f} MWh</div><div class='p'>{sub2}</div>"
                + (f"<div class='l'>η {effs[i]:.4f} · loss {loss:,.3f} MWh</div>" if effs[i] else "<div class='l'>&nbsp;</div>") + "</div>")
    drow = ''.join(box(i, RED, '#FFF7F6', dE[i], f'{pw[i]:,.3f} MW @ rated POI' if show_power else '', dl[i])
                   + ("<div class='ar' style='color:#B42318'>▶</div>" if i < 7 else '') for i in range(8))
    crow = ''.join(box(i, BLUE, '#F5F9FF', cE[i], (f'+ aux {yv["aux"]:.2f} → {cE[i] + yv["aux"]:,.2f} MWh import') if i == 7 else 'energy required at this point', cl[i])
                   + ("<div class='ar' style='color:#2459A9'>◀</div>" if i < 7 else '') for i in range(8))
    return (f"<div class='blk' style='background:#1F2937'>PHYSICAL ENERGY PATH &amp; METERING BOUNDARIES<small>Excel rows 3–10 · live values</small></div>"
            f"<div class='dgm'><div class='note2'>Year {yv['year']} · SOH {yv['soh'] * 100:.2f}% · BOL {r.inp['bol_mwh']:.2f} MWh · aux {yv['aux']:.2f} MWh/cycle"
            + (f" · power at rated {mw:g} MW POI" if show_power else '') + "</div>"
            f"<div class='lane'><div class='lab' style='border-color:#B42318;background:#FDECEA;color:#B42318'><b>DISCHARGE</b><span>BESS → Grid</span></div>{drow}</div>"
            f"<div class='bnd'><div style='grid-column:3/4'>└── PCS AC-terminal MWh boundary: {yv['pcs_out']:,.2f} MWh (RTE col E)</div>"
            f"<div style='grid-column:5/9;text-align:right'>POI MWh includes downstream stages once: {yv['exp']:,.2f} MWh (RTE col F) ──┘</div></div>"
            f"<div class='lane'><div class='lab' style='border-color:#2459A9;background:#EAF1FD;color:#2459A9'><b>CHARGE</b><span>Grid → BESS</span></div>{crow}</div>"
            f"<div class='rtes'><span>Gross RTE @ PCS = {yv['g_pcs'] * 100:.2f}%</span><span>Gross RTE @ POI = {yv['g_poi'] * 100:.2f}%</span>"
            f"<span><b>Net RTE @ POI = {yv['net'] * 100:.2f}%</b> (aux added once to charge import)</span></div>"
            "<div class='fn'>Discharge: battery DC → DC cable → PCS AC terminals → MV transformer → 34.5 kV collection → GSU/HV transformer → HV line → POI<br>"
            "Charge follows the same physical path in reverse; required input energy is calculated by reversing each efficiency stage.<br>"
            "Boundary discipline: PCS-terminal energy excludes MV transformer and all downstream network losses; POI energy includes them once.</div></div>")


def excel_html(r, year=0, show_power=True):
    T = TEXT; life = int(r.inp['years'])
    f = lambda v, n=2: '' if v is None or v != v else f'{v:,.{n}f}'
    p = lambda v: '' if v is None or v != v else f'{v * 100:.2f}%'
    stc = lambda s: '#E2F0D9' if s == 'VALID' else '#FCE8E6'

    def hd(cols, letters, bg, fg):
        return '<tr>' + ''.join(f"<th style='background:{bg};color:{fg}'><span class='cl'>{l}</span>{E((c or '').replace(chr(10), ' '))}</th>"
                                for c, l in zip(cols, letters)) + '</tr>'
    rows = r.rte.to_dict('records'); tr = r.rte_trace.to_dict('records')
    disc = ''.join(f"<tr><td>{x['Year']}</td><td>{p(x.get('SOH'))}</td><td class='st' style='background:{stc(x['Status'])}'>{x['Status']}</td>"
                   f"<td>{f(x.get('Usable_DC_MWh'))}</td><td>{f(x.get('PCS_AC_out_MWh'))}</td><td>{f(x.get('Gross_POI_out_MWh'))}</td>"
                   f"<td>{p(x.get('Gross_RTE_PCS'))}</td><td><b>{p(x.get('Net_RTE_POI'))}</b></td><td>{f(x.get('Aux_reference_MWh'))}</td></tr>" for x in rows)
    chg = ''.join(f"<tr><td>{x['Year']}</td><td>{p(x.get('SOH'))}</td><td class='st' style='background:{stc(x['Status'])}'>{x['Status']}</td>"
                  f"<td>{f(x.get('Usable_DC_target_MWh'))}</td><td>{f(x.get('PCS_AC_input_MWh'))}</td><td>{f(x.get('Gross_POI_in_MWh'))}</td>"
                  f"<td>{f(x.get('Aux_added_MWh'))}</td><td><b>{f(x.get('Total_POI_in_MWh'))}</b></td><td>{f(x.get('DC_RTE_input'))}</td></tr>" for x in rows)
    dk = ['D_Battery_DC_available'] + [f'D_{n}_loss' for n, _ in STAGES] + ['D_POI_export']
    ck = ['C_Battery_DC_stored_target', 'C_Battery_DC_RTE_loss'] + [f'C_{n}_loss' for n, _ in STAGES] + ['C_POI_import']
    trd = ''.join(f"<tr><td>{t['Year']}</td>" + ''.join(f"<td>{'<b>' if k == dk[-1] else ''}{f(t.get(k), 2 if k in (dk[0], dk[-1]) else 3)}</td>" for k in dk) + '</tr>' for t in tr)
    trc = ''.join(f"<tr><td>{t['Year']}</td>" + ''.join(f"<td>{'<b>' if k == ck[-1] else ''}{f(t.get(k), 2 if k in (ck[0], ck[-1]) else 3)}</td>" for k in ck) + '</tr>' for t in tr)
    reg = ''.join(f"<tr style=\"{'background:#F3F4F6;font-style:italic' if 'subtotal' in g['stage'] else ''}\"><td style='text-align:left'>{g['stage']}</td>"
                  f"<td style='text-align:left'>{g['cell']}</td><td>{g['eff']:.6f}</td><td>{g['loss'] * 100:.3f}%</td>"
                  f"<td style='text-align:left'>{E(g['treatment'])}</td><td style='text-align:left'>{E(g['note'])}</td></tr>" for g in register(r))
    yv = year_data(r, year)
    return (f"<div class='xr'>{XCSS}<div class='ttl'>{E(T['A1'])}</div><div class='sub'>{E(T['A2'])}</div>"
            + (energy_path_html(r, yv, show_power) if yv else '')
            + f"<div class='blk' style='background:#1F4E78'>{E(T['A11'])}<small>Excel rows 11–14</small></div>"
            + ''.join(f"<div class='rule'>{E(T[k])}</div>" for k in ('A12', 'A13', 'A14'))
            + f"<div class='blk' style='background:#374151'>SIDE-BY-SIDE RTE TABLE<small>Excel rows 16–43 · A:I discharge · K:S charge · rows = Years 0–{life}</small></div>"
            f"<div class='two'><div><div class='cap' style='background:#B42318'>{E(T['A16'])}</div><table>{hd(T['h17'][0:9], 'ABCDEFGHI', '#FDE8E7', '#B42318')}{disc}</table></div>"
            f"<div><div class='cap' style='background:#2459A9'>{E(T['K16'])}</div><table>{hd(T['h17'][10:19], 'KLMNOPQRS', '#E8F0FE', '#2459A9')}{chg}</table></div></div>"
            f"<div class='blk' style='background:#1F2937'>{E(T['A45'])}<small>Excel rows 45–52</small></div>"
            + ''.join(f"<div class='rule'>{E(T[k])}</div>" for k in ('A46', 'A47', 'A48', 'A49', 'A50', 'A51', 'A52'))
            + f"<div class='blk' style='background:#17365D'>{E(T['A54'])}<small>Excel rows 54–84 · A:K discharge · M:X charge · rows = Years 0–{life}</small></div>"
            f"<div class='rule'>{E(T['A55'])}</div><div class='two' style='grid-template-columns:11fr 12fr'>"
            f"<div><div class='cap' style='background:#1F4E78'>{E(T['A57'])}</div><table class='tr'>{hd(T['h58'][0:11], 'ABCDEFGHIJK', '#1F4E78', '#fff')}{trd}</table></div>"
            f"<div><div class='cap' style='background:#0F6B78'>{E(T['M57'])}</div><table class='tr'>{hd(T['h58'][12:24], 'MNOPQRSTUVWX', '#0F6B78', '#fff')}{trc}</table></div></div>"
            f"<div class='rule'>{E(T['A86'])}</div>"
            f"<div class='blk' style='background:#17365D'>{E(T['A88'])}<small>Excel rows 88–101</small></div>"
            f"<table style='max-width:1100px'>{hd(T['h89'], 'ABCDEF', '#1F4E78', '#fff')}{reg}</table>"
            f"<div class='rule' style='max-width:1100px;background:#FFF8E6;border-color:#f0d58a'>{E(T['A101'])}</div></div>")
