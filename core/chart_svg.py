"""Generic SVG chart builders (shared by BirdsEye and Duty Cycle). Pure strings — no Streamlit."""
from core.rte_views import E, _lin, _nice

NET, SAFE, AUX, ELEC, DEG = '#2459A9', '#7C3AED', '#D97706', '#B42318', '#0891B2'
INK, MUT, GRID, GREEN, GREYC = '#191919', '#666666', '#E6E8EC', '#1B7F4B', '#6B7280'


def cascade(items, unit='MWh', W=740, H=330, lo_floor=None, dec=2, hi_ceiling=None):
    """items: [(label, value, kind)] kind: total | loss | sub. Floating waterfall."""
    P = dict(l=70, r=16, t=22, b=62)
    tops = []; cur = None
    for lab, v, k in items:
        if k in ('total', 'sub'):
            cur = v; tops.append(v)
        else:
            tops.append(cur); cur -= v
    allv = tops + [cur]
    lo = lo_floor if lo_floor is not None else min(allv) * 0.9
    lo, hi, ticks = _nice(lo, hi_ceiling or max(allv) * 1.03, 5)
    y = _lin(lo, hi, H - P['b'], P['t'])
    g = ''.join(f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{t:,.0f}</text>" for t in ticks)
    n = len(items); band = (W - P['l'] - P['r']) / n; bw = band * 0.56; cur = None
    for i, (lab, v, k) in enumerate(items):
        cx = P['l'] + band * i + band / 2
        if k in ('total', 'sub'):
            col = INK if i == 0 else (NET if i == n - 1 else '#5B7FC0')
            g += (f"<path d='M{cx - bw / 2:.1f},{y(lo):.1f} V{y(v) + 4:.1f} q0,-4 4,-4 H{cx + bw / 2 - 4:.1f} q4,0 4,4 V{y(lo):.1f} Z' fill='{col}'>"
                  f"<title>{E(lab)}: {v:,.{dec}f} {unit}</title></path><text x='{cx:.1f}' y='{y(v) - 7:.1f}' text-anchor='middle' class='dl'>{v:,.{dec}f}</text>")
            cur = v
        else:
            top, bot = cur, cur - v
            col = {'aux': AUX, 'safe': SAFE}.get(k, '#E59A92')
            g += (f"<rect x='{cx - bw / 2:.1f}' y='{y(top):.1f}' width='{bw:.1f}' height='{max(y(bot) - y(top), 1.5):.1f}' rx='2' fill='{col}'>"
                  f"<title>{E(lab)}: −{v:,.{dec}f} {unit}</title></rect>")
            if (v / (hi - lo)) > 0.012:
                g += f"<text x='{cx:.1f}' y='{y(bot) + 14:.1f}' text-anchor='middle' class='dl'>−{v:,.{dec}f}</text>"
            cur = bot
        words = lab.split(' ', 1)
        g += f"<text x='{cx:.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{E(words[0])}</text>"
        if len(words) > 1:
            g += f"<text x='{cx:.1f}' y='{H - P['b'] + 30}' text-anchor='middle' class='tk'>{E(words[1])}</text>"
    g += f"<text transform='translate(11 {(H - P['b']) / 2}) rotate(-90)' text-anchor='middle' class='tk'>{unit} (axis starts at {lo:,.0f})</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def stacked_cols(xs, layers, total_lab, W=740, H=320, unit='MWh', mark=None):
    """layers: [(name, values, colour)] bottom→top."""
    P = dict(l=66, r=16, t=16, b=40)
    tot = [sum(l[1][i] for l in layers) for i in range(len(xs))]
    lo, hi, ticks = _nice(0, max(tot), 5)
    y = _lin(0, hi, H - P['b'], P['t'])
    band = (W - P['l'] - P['r']) / len(xs); bw = min(22, band * 0.7)
    g = ''.join(f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{t:,.0f}</text>" for t in ticks)
    for i, xv in enumerate(xs):
        cx = P['l'] + band * i + band / 2; base = 0
        for j, (nm, vals, col) in enumerate(layers):
            v = vals[i]; y0, y1 = y(base), y(base + v)
            top = j == len(layers) - 1
            g += (f"<rect x='{cx - bw / 2:.1f}' y='{y1:.1f}' width='{bw:.1f}' height='{max(y0 - y1 - (0 if j == 0 else 1.5), 0.5):.1f}' rx='{3 if top else 0}' fill='{col}'"
                  f"{' opacity=\"0.95\"' if mark is None or xv in mark else ' opacity=\"0.45\"'}><title>Year {xv} · {E(nm)}: {v:,.2f} {unit}</title></rect>")
            base += v
        if i % max(1, round(len(xs) / 10)) == 0:
            g += f"<text x='{cx:.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{xv}</text>"
    g += f"<text x='{(P['l'] + W - P['r']) / 2}' y='{H - 4}' text-anchor='middle' class='tk'>Year</text>"
    g += f"<text transform='translate(11 {H / 2}) rotate(-90)' text-anchor='middle' class='tk'>{E(total_lab)}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def bars(xs, vals, fmt, ylab, W=740, H=300, ref=None, pos_col=GREEN, neg_col=ELEC, lab_every=None, annotate_min=True, mark=()):
    P = dict(l=58, r=16, t=22, b=40)
    lo_, hi_ = min(vals + [0]), max(vals + [0])
    lo, hi, ticks = _nice(lo_ * 1.15 if lo_ < 0 else 0, hi_ * 1.15 if hi_ > 0 else 0, 5)
    y = _lin(lo, hi, H - P['b'], P['t'])
    band = (W - P['l'] - P['r']) / len(xs); bw = min(22, band * 0.62)
    g = ''.join(f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{'#9aa0aa' if abs(t) < 1e-9 else GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{t:+g}</text>" for t in ticks)
    imin = min(range(len(vals)), key=lambda i: vals[i])
    for i, (xv, v) in enumerate(zip(xs, vals)):
        cx = P['l'] + band * i + band / 2; col = pos_col if v >= 0 else neg_col
        a, b = sorted((y(0), y(v)))
        op = '' if not mark or xv in mark else " opacity='0.4'"
        g += f"<rect x='{cx - bw / 2:.1f}' y='{a:.1f}' width='{bw:.1f}' height='{max(b - a, 1):.1f}' rx='3' fill='{col}'{op}><title>Year {xv}: {fmt(v)}</title></rect>"
        if i in (0, len(vals) - 1) or (annotate_min and i == imin):
            g += f"<text x='{cx:.1f}' y='{(a - 6) if v >= 0 else (b + 13):.1f}' text-anchor='middle' class='dl'>{fmt(v)}</text>"
        if i % max(1, round(len(xs) / 10)) == 0:
            g += f"<text x='{cx:.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{xv}</text>"
    g += f"<text x='{(P['l'] + W - P['r']) / 2}' y='{H - 4}' text-anchor='middle' class='tk'>Year</text>"
    g += f"<text transform='translate(13 {H / 2}) rotate(-90)' text-anchor='middle' class='tk'>{E(ylab)}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def lines_ref(xs, series, ylab, fmt, refs=(), W=740, H=300, area=None, mark=()):
    """line chart with labelled horizontal reference lines; area = index of series to wash."""
    P = dict(l=66, r=100, t=20, b=40)
    allv = [v for _, vals, _ in series for v in vals] + [rv for _, rv, _ in refs]
    lo, hi, ticks = _nice(min(allv) * 0.95, max(allv) * 1.03, 5)
    if area is not None:
        lo, hi, ticks = _nice(0, max(allv) * 1.05, 5)
    y = _lin(lo, hi, H - P['b'], P['t']); x = _lin(xs[0], xs[-1], P['l'], W - P['r'])
    g = ''.join(f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(t):.1f}' y2='{y(t):.1f}' stroke='{GRID}'/><text x='{P['l'] - 8}' y='{y(t) + 4:.1f}' text-anchor='end' class='tk'>{fmt(t, 0)}</text>" for t in ticks)
    for v in mark:
        g += (f"<rect x='{x(v) - 7:.1f}' y='{P['t']}' width='14' height='{H - P['t'] - P['b']}' fill='#F92B00' opacity='0.07'/>"
              f"<text x='{x(v):.1f}' y='{P['t'] - 6}' text-anchor='middle' class='tk' style='font-weight:700;fill:{INK}'>Y{v}</text>")
    for nm, rv, col in refs:
        g += (f"<line x1='{P['l']}' x2='{W - P['r']}' y1='{y(rv):.1f}' y2='{y(rv):.1f}' stroke='{col}' stroke-width='1.5' stroke-dasharray='6 4'/>"
              f"<text x='{W - P['r'] + 6}' y='{y(rv) + 4:.1f}' class='dl' style='fill:{INK}'>{E(nm)}</text>")
    for k, (nm, vals, col) in enumerate(series):
        pts = ' '.join(f'{x(xs[i]):.1f},{y(v):.1f}' for i, v in enumerate(vals))
        if area == k:
            g += f"<polygon points='{x(xs[0]):.1f},{y(lo):.1f} {pts} {x(xs[-1]):.1f},{y(lo):.1f}' fill='{col}' opacity='0.10'/>"
        g += f"<polyline points='{pts}' fill='none' stroke='{col}' stroke-width='2' stroke-linejoin='round'/>"
        for i, v in enumerate(vals):
            end = i in (0, len(vals) - 1)
            g += f"<circle cx='{x(xs[i]):.1f}' cy='{y(v):.1f}' r='{4.5 if end else 7}' fill='{col if end else 'transparent'}' stroke='{'#fff' if end else 'none'}' stroke-width='2'><title>{E(nm)} · Year {xs[i]}: {fmt(v)}</title></circle>"
        if len(series) > 2 and k != len(series) - 1:
            continue
        oth = [sv for kk, (_, sv, _) in enumerate(series) if kk != k]
        hi_end = not oth or vals[-1] >= oth[0][-1]
        g += f"<text x='{x(xs[-1]) - 4:.1f}' y='{y(vals[-1]) + (-9 if hi_end else 17):.1f}' class='dl' text-anchor='end'>{fmt(vals[-1])}</text>"
        same0 = oth and abs(vals[0] - oth[0][0]) < 1e-9
        if not (same0 and k > 0):
            hi0 = not oth or vals[0] >= oth[0][0]
            g += f"<text x='{x(xs[0]) + 8:.1f}' y='{y(vals[0]) + (-9 if hi0 else 17):.1f}' class='dl'>{fmt(vals[0])}</text>"
    step = max(1, round(len(xs) / 10))
    for i in range(0, len(xs), step):
        g += f"<text x='{x(xs[i]):.1f}' y='{H - P['b'] + 18}' text-anchor='middle' class='tk'>{xs[i]}</text>"
    g += f"<text x='{(P['l'] + W - P['r']) / 2}' y='{H - 4}' text-anchor='middle' class='tk'>Year</text>"
    g += f"<text transform='translate(11 {H / 2}) rotate(-90)' text-anchor='middle' class='tk'>{E(ylab)}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


def tornado_mwh(base, cases, unit='MWh', W=740, H=330, what='Year-N net POI'):
    P = dict(l=170, r=60, t=14, b=34)
    order = sorted(range(len(cases)), key=lambda i: -(abs(cases[i][1]) + abs(cases[i][2])))
    m = max(abs(v) for c in cases for v in c[1:]) * 1.3
    _, mm, _ = _nice(0, m, 4); x = _lin(-mm, mm, P['l'], W - P['r']); _, _, ticks = _nice(-mm, mm, 6)
    band = (H - P['t'] - P['b']) / len(cases); bh = min(22, band * 0.6); g = ''
    for t in ticks:
        g += f"<line x1='{x(t):.1f}' x2='{x(t):.1f}' y1='{P['t']}' y2='{H - P['b']}' stroke='{'#9aa0aa' if abs(t) < 1e-9 else GRID}'/><text x='{x(t):.1f}' y='{H - P['b'] + 16}' text-anchor='middle' class='tk'>{t:+g}</text>"
    for rr, i in enumerate(order):
        n, dn, up = cases[i]; cy = P['t'] + band * rr + band / 2
        g += f"<text x='{P['l'] - 10}' y='{cy + 4:.1f}' text-anchor='end' class='tk2'>{E(n)}</text>"
        for v, c in ((dn, ELEC), (up, GREEN)):
            a, b = sorted((x(0), x(v)))
            g += f"<rect x='{a:.1f}' y='{cy - bh / 2:.1f}' width='{max(b - a, 1.5):.1f}' height='{bh:.1f}' rx='3' fill='{c}' opacity='0.85'><title>{E(n)}: {v:+.2f} {unit}</title></rect>"
            g += f"<text x='{(b + 5) if v > 0 else (a - 5):.1f}' y='{cy + 4:.1f}' text-anchor='{'start' if v > 0 else 'end'}' class='dl'>{v:+.2f}</text>"
    g += f"<text x='{x(0):.1f}' y='{H - 2}' text-anchor='middle' class='tk'>Change in {E(what)} ({unit}) · base {base:,.2f} {unit}</text>"
    return f"<svg viewBox='0 0 {W} {H}' width='100%' xmlns='http://www.w3.org/2000/svg'>{g}</svg>"


# ------------------------------------------------------------------ page shell
