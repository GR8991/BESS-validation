"""BESS-SLD-001 Rev 0 - preliminary SLD generator (SVG + DXF R12 from one primitive list)."""
import math, html

K = '#000000'; GREY = '#808080'; RED = '#c62828'; BLUE = '#1565c0'
ORG = '#b35c00'; NAVY = '#2b4c8c'; DCC = '#7b1fa2'; SEC = '#555555'
MVW = 0.6; LVW = 0.35

PR = []
XF = [(0.0, 0.0, 1.0)]


class xf:
    def __init__(s, tx, ty, sc=1.0): s.v = (tx, ty, sc)
    def __enter__(s):
        ptx, pty, ps = XF[-1]; tx, ty, sc = s.v
        XF.append((ptx + tx * ps, pty + ty * ps, ps * sc))
    def __exit__(s, *a): XF.pop()


def P(x, y):
    tx, ty, s = XF[-1]; return (tx + x * s, ty + y * s)


def S(v): return v * XF[-1][2]


def line(pts, w=LVW, c=K, dash=None, layer=None):
    PR.append(dict(t='line', pts=[P(*p) for p in pts], w=S(w), c=c, dash=dash, layer=layer))


def rect(x, y, w, h, sw=0.3, c=K, dash=None, fill=None, layer=None):
    x0, y0 = P(x, y)
    PR.append(dict(t='rect', x=x0, y=y0, w=S(w), h=S(h), sw=S(sw), c=c, dash=dash, fill=fill, layer=layer))


def circ(cx, cy, r, sw=0.3, c=K, fill=None, layer=None):
    x0, y0 = P(cx, cy)
    PR.append(dict(t='circ', x=x0, y=y0, r=S(r), sw=S(sw), c=c, fill=fill, layer=layer))


def poly(pts, sw=0.3, c=K, fill=None, layer=None):
    PR.append(dict(t='poly', pts=[P(*p) for p in pts], sw=S(sw), c=c, fill=fill, layer=layer))


def text(x, y, s, size=1.6, anchor='start', c=K, bold=False, rot=0, lh=1.25):
    for i, ln in enumerate(s.split('\n')):
        x0, y0 = P(x, y + i * size * lh)
        PR.append(dict(t='text', x=x0, y=y0, s=ln, size=S(size), anchor=anchor, c=c, bold=bold, rot=rot))


# ---------------------------------------------------------------- symbols
def cb(x, y, c=K, s=4, sw=0.4):
    rect(x - s / 2, y - s / 2, s, s, sw, c, fill='#ffffff')


def lbs(x, y, c=K, open_=False, side=-1, sw=0.4, circle=True):
    """switch occupying y-3..y+3; feed lines stop at y-3 / y+3"""
    tip = (x + side * 2.6, y - 2.0) if open_ else (x + side * 0.7, y - 2.6)
    line([(x, y + 3), tip], sw, c)
    if circle:
        circ(x, y - 2.45, 0.55, 0.3, c)
    else:
        line([(x, y - 3), (x, y - 2.5)], sw, c)
        line([(x - 1.1, y - 2.5), (x + 1.1, y - 2.5)], sw, c)


def ground(x, y, c=K, sw=0.3):
    line([(x, y), (x, y + 0.6)], sw, c)
    for i, w in enumerate((2.4, 1.6, 0.8)):
        yy = y + 0.6 + i * 0.5
        line([(x - w / 2, yy), (x + w / 2, yy)], sw, c)


def es(x, y, side=-1, c=K, sw=0.3):
    xb = x + side * 3.2
    circ(x, y, 0.35, 0.1, c, fill=c)
    line([(x, y), (xb, y), (xb, y + 0.7)], sw, c)
    line([(xb, y + 3.6), (xb + side * 1.7, y + 1.3)], sw, c)
    ground(xb, y + 3.6, c, sw)


def ctsym(x, y, c=K, r=1.3): circ(x, y, r, 0.3, c)


def vt(x, y, c=K, r=1.5):
    circ(x, y + r, r, 0.3, c); circ(x, y + 2.4 * r, r, 0.3, c)


def txsym(x, y1, y2, r, c=K, sw=0.4):
    circ(x, y1, r, sw, c); circ(x, y2, r, sw, c)


def fuse(x, y, c=K): rect(x - 0.7, y - 1.75, 1.4, 3.5, 0.3, c)


def gen(x, y, r=3.5, c=K):
    circ(x, y, r, 0.4, c); text(x, y + 0.2, 'G', r * 0.85, 'middle', c, True); text(x, y + r * 0.75, '~', r * 0.6, 'middle', c)


def inverter(x, yt, w=14, h=13, c=K):
    rect(x - w / 2, yt, w, h, 0.4, c, fill='#ffffff')
    line([(x - w / 2, yt + h), (x + w / 2, yt)], 0.3, c)
    text(x - w * 0.24, yt + h * 0.38, '~', h * 0.24, 'middle', c, True)
    text(x + w * 0.24, yt + h * 0.86, '=', h * 0.24, 'middle', c, True)


def battery(x, y, c=K):
    line([(x - 3, y), (x + 3, y)], 0.35, c)
    line([(x - 1.7, y + 1.0), (x + 1.7, y + 1.0)], 0.8, c)
    line([(x, y + 1.0), (x, y + 2.4)], 0.3, c)
    line([(x - 3, y + 2.4), (x + 3, y + 2.4)], 0.35, c)
    line([(x - 1.7, y + 3.4), (x + 1.7, y + 3.4)], 0.8, c)


def term(x, y, c=K):
    poly([(x, y), (x - 1.1, y + 1.5), (x + 1.1, y + 1.5)], 0.3, c)


def hold(x, y, n):
    pts = [(x + 2.0 * math.cos(math.radians(a)), y + 2.0 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
    poly(pts, 0.3, RED, fill='#ffffff', layer='HOLD')
    text(x, y + 0.48, f'H{n}', 1.3, 'middle', RED, True)


def dot(x, y, c=K, r=0.4): circ(x, y, r, 0.1, c, fill=c)


def boxtxt(x, y, w, h, lines, sizes=None, c=K, sw=0.3, dash=None, bold_first=True, anchor='middle', pad=1.2):
    rect(x, y, w, h, sw, c, dash=dash, fill='#ffffff')
    yy = y + 0.6
    for i, ln in enumerate(lines):
        sz = sizes[i] if sizes else (1.5 if i == 0 else 1.3)
        yy += sz * 1.22
        xx = x + w / 2 if anchor == 'middle' else x + pad
        text(xx, yy, ln, sz, anchor, c, bold_first and i == 0)


# ---------------------------------------------------------------- data
C = None          # calc.Config set by build()
YC = 113.5        # feeder cable level
SLOTS = []        # [(block_no, x_centre)]


def g(v, d=1):
    s = f'{v:,.{d}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


def plant():
    return str(C.P.get('existing_plant', 'none')).strip().lower()


def EX(s):
    return s if plant() != 'none' else s.replace('EXISTING', 'NEW / EXISTING (TBC)')


def block(k, c, last):
    t = f'{k:02d}'; xl, xr = c - 13, c + 13; arch = C.arch; kvs = g(C.kv)
    rect(c - 23.5, 106, 47, 166, 0.3, NAVY, 'dash', layer='BOUNDARY')
    pk_bottom = 191 if arch != 'ac_block' else 171
    rect(c - 22.5, 107.5, 45, pk_bottom - 107.5, 0.3, ORG, 'dashdot', layer='BOUNDARY')
    if arch == 'mv_skid': ptxt = f'PCSM-{t} · {C.pcs["short_name"].upper()} MV PACKAGE'
    elif arch == 'lv_inverter': ptxt = f'MVS-{t} · MV TX + RMU + {C.pcs["short_name"].upper()}'
    else: ptxt = f'MVS-{t} · MV TRANSFORMER + RMU'
    text(c - 10.5, 110.6, ptxt[:40], 1.3, 'start', ORG, True)
    for x, side, suf in ((xl, -1, 'A'), (xr, 1, 'B')):
        is_end = last and side == 1
        if is_end:
            line([(x, 118), (x, 116.4)], MVW); line([(x - 1.2, 116.4), (x + 1.2, 116.4)], 0.5)
            text(x + 1.8, 117.3, 'N.O.', 1.5, 'start', RED, True)
        else:
            term(x, 115.5); line([(x, 117.0), (x, 118.0)], MVW)
        lbs(x, 121, open_=is_end, side=side); line([(x, 124), (x, 131)], MVW); es(x, 127, side=side)
        text(x - side * 1.6, 121.6, f'89-{t}{suf}', 1.3, 'start' if side == -1 else 'end')
    rect(c - 19.7, 117.6, 39.4, 28.6, 0.25, GREY, layer='BOUNDARY')
    text(c - 19.0, 145.3, f'RMU-{t}', 1.35, 'start', K, True)
    line([(xl, 131), (xr, 131)], 0.8)
    line([(c, 131), (c, 134)], MVW); cb(c, 136); line([(c, 138), (c, 147.5)], MVW); ctsym(c, 141.5)
    text(c - 2.6, 136.5, f'52-{t}T', 1.3, 'end')
    rect(c + 3.5, 134.6, 15, 7.6, 0.3, K, fill='#ffffff')
    text(c + 11, 137.0, f'PR-{t}T', 1.35, 'middle', K, True); text(c + 11, 139.4, '50/51 50N/51N', 1.15, 'middle'); text(c + 11, 141.4, '(TBC)', 1.1, 'middle')
    line([(c + 1.3, 141.5), (c + 3.5, 141.5)], 0.25, SEC, 'dot'); line([(c + 3.5, 136.0), (c + 2.0, 136.0)], 0.25, BLUE, 'dash')
    txsym(c, 152, 159, 4.5)
    text(c + 5.6, 149.6, f'TX-{t}', 1.45, 'start', K, True)
    txr = C.mvtx['kva_40'] if (arch != 'mv_skid' and C.mvtx) else None
    txl = f'{g(txr / 1000, 2)} MVA' if isinstance(txr, (int, float)) else f'≥{g(C.s_block, 2)} MVA (TBC)'
    text(c + 5.6, 151.7, f'{txl}\n{kvs} kV / LV TBC\nvector, Z% TBC', 1.2, 'start', lh=1.6)
    line([(c, 163.5), (c, 166.5)], LVW); cb(c, 168, s=3, sw=0.35)
    dot(c, 165); line([(c, 165), (c + 15.5, 165), (c + 15.5, 173)], 0.3)
    boxtxt(c + 10, 173, 11, 7.6, [f'ADB-{t}', 'AUX LV', 'TBC'], [1.2, 1.1, 1.1])
    line([(c + 18.5, 137.5), (c + 21.5, 137.5), (c + 21.5, 263.5), (c + 7, 263.5)], 0.3, BLUE, 'dash')
    n = C.upb; nshow = min(n, 3); span = 41.0; gap = 2.0
    w = (span - gap * (nshow - 1)) / nshow
    xs0 = [c - 21 + i * (w + gap) for i in range(nshow)]
    labels = [chr(65 + i) for i in range(nshow)] if n <= 3 else ['A', '…', chr(64 + n)]
    if arch != 'ac_block':
        line([(c, 169.5), (c, 173)], LVW); inverter(c, 173)
        text(c - 8, 175.2, f'INV-{t}', 1.4, 'end', K, True)
        kva = C.pcs['kva_40']
        text(c - 8, 177.3, f'{C.pcs["short_name"][:14]}\n{(str(C.ppb) + " × ") if C.ppb > 1 else ""}{kva:,} kVA\n@ 40 °C\n+ PCS CTRL', 1.15, 'end', lh=1.5)
        line([(c + 7, 183.5), (c + 21.5, 183.5)], 0.3, BLUE, 'dash')
        line([(c, 186), (c, 193)], LVW, DCC); lbs(c, 196, DCC, circle=False, side=-1); line([(c, 199), (c, 202)], LVW, DCC)
        text(c + 1.8, 196.6, f'QDC-{t}', 1.2, 'start', DCC)
        boxtxt(c - 11, 202, 22, 7, [f'BIC-{t}', 'DC COLLECTION / BIC'], [1.35, 1.1], DCC)
        for x0 in xs0:
            xc = x0 + w / 2
            line([(c, 209), (c, 212), (xc, 212), (xc, 217)], LVW, DCC)
    else:
        line([(c, 169.5), (c, 190)], LVW)
        line([(xs0[0] + w / 2, 190), (xs0[-1] + w / 2, 190)], 0.7)
        text(c - 21, 188.6, f'LV AC BUS-{t} (TBC)', 1.15, 'start', K, True)
        for x0 in xs0:
            xc = x0 + w / 2; line([(xc, 190), (xc, 199)], LVW); cb(xc, 201, s=2.6, sw=0.3); line([(xc, 202.3), (xc, 217)], LVW)
    for x0, suf in zip(xs0, labels):
        xc = x0 + w / 2
        rect(x0, 217, w, 38, 0.4, K)
        fs = 1.15 if w > 15 else 0.95
        if suf == '…':
            text(xc, 236, '· · ·', 2.4, 'middle', K, True); text(xc, 241, f'{n} units', 1.1, 'middle'); continue
        if arch == 'ac_block':
            with xf(xc, 218.5, 0.42): inverter(0, 0)
            line([(xc, 224), (xc, 225)], LVW, DCC); battery(xc, 225, DCC)
        else:
            line([(xc, 217), (xc, 224.5)], LVW, DCC); fuse(xc, 220.5, DCC); battery(xc, 224.5, DCC)
        text(xc, 232.0, f'BAT-{t}{suf}', 1.4 if w > 15 else 1.15, 'middle', K, True)
        mdl = str(C.bat['model'])
        text(xc, 234.1, f'{C.bat["vendor"][:16]}\n{mdl[:16]}\n{C.e_unit:,.0f} kWh (nom.)\nDC V / I: TBC', fs, 'middle', lh=1.55)
        boxtxt(xc - min(4.75, w / 2 - 0.5), 244, min(9.5, w - 1), 5.4, [f'BMS-{t}{suf}'], [1.0])
        line([(xc, 249.4), (xc, 260)], 0.3, BLUE, 'dash') if abs(xc - c) <= 7 else line([(xc, 249.4), (xc, 257.5), (c + (-4 if xc < c else 4), 257.5), (c + (-4 if xc < c else 4), 260)], 0.3, BLUE, 'dash')
    boxtxt(c - 7, 260, 14, 6.8, [f'SW-{t}', 'BLOCK NET SW'], [1.25, 1.0], BLUE)
    line([(c + 5, 266.8), (c + 5, 277)], 0.3, BLUE, 'dash'); dot(c + 5, 277, BLUE)
    text(c - 22.6, 270.7, f'BLK-{t} | {n}×{C.e_unit:,.0f} kWh | {g(C.s_block, 2)} MVA', 1.2, 'start', NAVY, True)


def main_area():
    kvs = g(C.kv); hv = g(C.poi_kv); fz = g(C.freq, 0)
    text(14, 10.2, 'PRELIMINARY – NOT FOR CONSTRUCTION', 2.3, 'start', RED, True)
    line([(155, 12), (175, 12)], 1.2, GREY)
    text(153, 12.6, f'UTILITY {hv} kV TRANSMISSION SYSTEM — fault level TBC', 1.45, 'end', GREY, True)
    line([(165, 12), (165, 30)], MVW, GREY); dot(165, 17, RED, 0.7)
    rect(151, 14.8, 10, 4.6, 0.4, RED); text(156, 18.0, 'POI', 1.9, 'middle', RED, True); line([(161, 17), (164.3, 17)], 0.3, RED)
    text(149.5, 18.0, f'POINT OF INTERCONNECTION — assumed {C.P.get("poi_location_note") or "HV side of GSU"} (TBC)', 1.35, 'end', RED)
    hold(180, 9.5, 12)
    ctsym(165, 21, GREY); dot(165, 25.5, GREY); line([(165, 25.5), (157, 25.5), (157, 26.4)], 0.3, GREY); vt(157, 26.4, GREY)
    text(154.5, 29.8, 'EX-VT-HV\n(EXISTING)', 1.25, 'end', GREY)
    cb(165, 32, GREY); text(168, 35.4, 'EX-52-H1 HV CB', 1.3, 'start', GREY); line([(165, 34), (165, 38)], MVW, GREY)
    txsym(165, 43, 51, 5, GREY)
    text(171.5, 42.0, EX('EX-T1 GSU (EXISTING)'), 1.45, 'start', GREY, True)
    text(171.5, 44.3, f'{hv} kV / {kvs} kV, {fz} Hz\nMVA, Z%, vector TBC\nneutral earthing TBC', 1.3, 'start', GREY, lh=1.55)
    hold(176, 54.5, 7)
    line([(165, 56), (165, 61)], MVW, GREY); cb(165, 63, GREY); line([(165, 65), (165, 72)], MVW, GREY)
    text(168, 64.0, 'EX-52-M1 MV INCOMER', 1.3, 'start', GREY)
    line([(166.3, 21), (169.5, 21)], 0.25, SEC, 'dot'); line([(169.5, 17), (169.5, 25)], 0.25, SEC, 'dot')
    line([(169.5, 17), (172, 17)], 0.25, SEC, 'dot'); line([(169.5, 25), (172, 25)], 0.25, SEC, 'dot')
    boxtxt(172, 14, 34, 6, ['EX-RM-01 POI REVENUE METER', '(existing / utility — TBC)'], [1.3, 1.15], GREY)
    boxtxt(172, 22, 34, 6, ['PPC-PM-01 PPC POI MEASUREMENT', 'V, I, P, Q, f (NEW — TBC)'], [1.3, 1.15])
    line([(24, 72), (172, 72)], 1.2, GREY)
    text(24, 66.3, EX('NEW BESS FEEDER BAY IN EXISTING SPARE BAY — availability & rating TBC'), 1.3, 'start', K, True)
    text(24, 69.6, EX(f'EX-MVB-01  EXISTING {kvs} kV COLLECTOR BUS · 3φ · {fz} Hz · continuous & fault rating TBC'), 1.4, 'start', GREY, True)
    hold(141, 68.3, 11)
    line([(33, 72), (33, 77)], MVW); cb(33, 79); line([(33, 81), (33, 115.5)], MVW); ctsym(33, 86)
    text(30.2, 79.6, '52-BF01', 1.4, 'end', K, True); text(30.2, 81.6, 'BESS FDR CB', 1.1, 'end')
    text(31, 86.6, 'CT-BF01', 1.25, 'end'); text(31, 88.4, 'ratio TBC', 1.05, 'end')
    hold(25.5, 93.5, 5)
    boxtxt(37, 80.6, 23, 8.6, ['PR-BF01 (NEW)', '50/51 50N/51N 50BF', '67/67N 27/59 81 — TBC'], [1.3, 1.15, 1.15])
    boxtxt(37, 91, 23, 6.6, ['MV-M01 BESS FDR METER', 'P, Q, kWh · class TBC'], [1.2, 1.1])
    line([(34.3, 86), (37, 86)], 0.25, SEC, 'dot'); line([(34.0, 86.8), (35.5, 88.0), (35.5, 94.3), (37, 94.3)], 0.25, SEC, 'dot')
    hold(55.5, 101.0, 6); text(35, 101.6, 'MVC-00', 1.3, 'start', K, True)
    dot(66, 72, GREY); line([(66, 72), (66, 76.9)], 0.35, GREY); vt(66, 76.9, GREY)
    text(68.3, 79.3, 'EX-VT-01', 1.2, 'start', GREY); text(68.3, 81.2, 'ratio TBC', 1.05, 'start', GREY)
    line([(66, 82.0), (66, 94.3), (60, 94.3)], 0.25, SEC, 'dot'); line([(66, 85), (60, 85)], 0.25, SEC, 'dot')
    pl = plant()
    if pl in ('wind', 'solar'):
        for x, nm in ((88, '01'), (108, '02'), (128, '0n')):
            dot(x, 72, GREY); line([(x, 72), (x, 76)], MVW, GREY); cb(x, 78, GREY, 3.6); line([(x, 79.8), (x, 84.5)], MVW, GREY)
            if pl == 'wind': gen(x, 88, 3.5, GREY)
            else: rect(x - 3.5, 84.5, 7, 7, 0.4, GREY); text(x, 89, 'PV', 2.0, 'middle', GREY, True)
            text(x + 2.4, 77.6, f'EX-52-F{nm}', 1.15, 'start', GREY)
            text(x, 94.5, f'{"WTG" if pl == "wind" else "PV"} {"STRING" if pl == "wind" else "BLOCK"} {nm[-1] if nm != "0n" else "n"}', 1.15, 'middle', GREY)
        text(118, 88.5, '· · ·', 2, 'middle', GREY, True)
        text(82, 98.0, f'EXISTING {"WTG" if pl == "wind" else "PV"} COLLECTOR FEEDERS (SIMPLIFIED) — qty & rating TBC', 1.3, 'start', GREY)
    for k in range(1, C.n_feeders):
        x = 76 + 9 * (k - 1) if pl == 'none' else None
        if x is None: break
        dot(x, 72); line([(x, 72), (x, 76)], MVW); cb(x, 78, K, 3.6); line([(x, 79.8), (x, 86)], MVW); text(x, 89, f'BF0{k + 1}', 1.15, 'middle', K, True)
    dot(146, 72, GREY); line([(146, 72), (146, 80.5)], 0.35, GREY); fuse(146, 77.5, GREY)
    txsym(146, 83.3, 87.3, 2.8, GREY, 0.35)
    text(150, 82.2, 'EX-SST-01\nSTATION SVC TX\nkVA TBC', 1.2, 'start', GREY, lh=1.5)
    line([(146, 90.1), (146, 99.3), (262, 99.3), (262, 83)], LVW)
    text(170, 97.9, 'LV AUX SUPPLY INTERFACE → MADB-01 · source, kVA & LV voltage TBC', 1.3, 'start')
    hold(237, 96.7, 8)
    fb = C.feeder_blocks[0]
    extra = f' — {C.n_feeders} FEEDERS IN TOTAL (BF02…BF{C.n_feeders:02d} SIMILAR, SEE SCHEDULE)' if C.n_feeders > 1 else ' — MV cable size & ampacity TBC'
    text(74, 103.6, f'BESS {kvs} kV FEEDER BF01 ({fb} BLOCKS) — SINGLE-ENDED RADIAL, LOOP-IN / LOOP-OUT (NOT A RING){extra}', 1.35, 'start', K, True)
    hold(286, 102.6, 4)
    for i, (bn, c) in enumerate(SLOTS):
        block(bn, c, i == len(SLOTS) - 1)
    for i in range(len(SLOTS) - 1):
        x1, x2 = SLOTS[i][1] + 13, SLOTS[i + 1][1] - 13
        line([(x1, 115.5), (x1, YC), (x2, YC), (x2, 115.5)], MVW)
        gapjump = SLOTS[i + 1][0] - SLOTS[i][0] > 1
        text(x1 + 5.5, YC - 0.9, f'MVC-{SLOTS[i][0]:02d}' + (' …' if gapjump else ''), 1.25, 'middle', K, True)
        if gapjump:
            text((x1 + x2) / 2 + 3, YC + 3.2, f'BLK-{SLOTS[i][0] + 1:02d} … BLK-{SLOTS[i + 1][0] - 1:02d} identical', 1.05, 'middle', RED, True)
    c1 = SLOTS[0][1]
    hold(66, 103.0, 3)
    if C.arch != 'ac_block':
        hold(c1 - 16.5, 205.5, 1); hold(c1 + 16.5, 205.5, 2); text(c1 - 22.0, 214.6, 'DC INTERFACE', 1.1, 'start', DCC, True)
    hold(c1 - 9.5, 160.5, 7); hold(c1 + 14.5, 160.6, 9)
    lastn = SLOTS[-1][0]; xr6 = SLOTS[-1][1] + 13
    text(312, 95.6, f'FEEDER END: 89-{lastn:02d}B NORMALLY OPEN (N.O.)', 1.45, 'end', RED, True)
    text(312, 98.2, 'SINGLE-ENDED RADIAL — NOT A CLOSED RING', 1.45, 'end', RED, True)
    line([(xr6 + 2, 99.2), (xr6 + 2.6, 115.8)], 0.25, RED)
    line([(25, 277), (314, 277), (314, 47), (245, 47), (245, 42)], 0.35, BLUE, 'dash'); line([(300, 47), (300, 42)], 0.35, BLUE, 'dash')
    text(25, 281.3, 'BESS CONTROL & COMMUNICATION NETWORK — fibre-optic · topology (ring/star), redundancy & protocols (Modbus TCP / IEC 61850 / DNP3) TBC', 1.35, 'start', BLUE, True)
    hold(222, 280.3, 13)
    text(316.7, 160, f'TO / FROM PCS, BMS & RMU RELAYS VIA SW-01…{C.n_blocks:02d}', 1.25, 'middle', BLUE, rot=-90)
    conv = f'{C.n_pcs} × {g(C.conv_rating, 2)} MVA PCS fleet' if C.arch != 'ac_block' else f'{C.n_units} × {g(C.conv_rating, 2)} MVA inverters'
    boxtxt(222, 6.5, 90, 7.5, ['UTILITY / TSO SCADA, DISPATCH & AGC (EXISTING)', 'interface, protocol (DNP3 / IEC 60870-5-104) & ownership TBC'], [1.4, 1.2], GREY)
    boxtxt(212, 21, 46, 21, ['PPC-01  BESS POWER PLANT CONTROLLER', f'• P at POI ≤ {g(C.poi_mw)} MW (discharge limit)', '• closed loop on PPC-PM-01', f'• curtails {conv}', '• Q / V / PF control mode: TBC', '• ramp & charge limits: TBC'],
           [1.3, 1.2, 1.2, 1.2, 1.2, 1.2], K, 0.4, anchor='start')
    hold(254.5, 39, 10)
    boxtxt(266, 21, 46, 21, ['EMS-01  ENERGY MANAGEMENT SYSTEM', f'• {g(C.poi_mwh)} MWh / {g(C.duration)} h discharge schedule', '• SOC & availability management', '• dispatch schedule → PPC-01', '• market / tariff logic: TBC', '• data historian / reporting'],
           [1.3, 1.2, 1.2, 1.2, 1.2, 1.2], K, 0.4, anchor='start')
    if pl != 'none':
        nm = 'WF' if pl == 'wind' else 'PV'
        boxtxt(212, 52, 46, 9, [f'EX-{nm}-SCADA / {nm} PPC (EXISTING)', 'coordination with BESS PPC &', 'combined POI export limit TBC'], [1.25, 1.15, 1.15], GREY)
        line([(225, 42), (225, 52)], 0.35, BLUE, 'dash')
    boxtxt(252, 64, 48, 7.2, ['UPS-01 (NEW) — kVA & autonomy TBC', '→ PPC, EMS, network, protection & control'], [1.2, 1.1])
    boxtxt(252, 75, 48, 8, ['MADB-01 BESS MAIN AUX DIST. BOARD', 'LV · rating & demand TBC'], [1.25, 1.15])
    line([(276, 75), (276, 71.2)], LVW)
    for pts in ([(206, 25), (212, 25)], [(206, 17), (216, 17), (216, 10.2), (222, 10.2)], [(240, 14), (240, 21)], [(290, 14), (290, 21)], [(258, 31.5), (266, 31.5)]):
        line(pts, 0.35, BLUE, 'dash')
    text(207, 27.6, 'POI P,Q,V,f', 1.0, 'start', BLUE); text(259, 30.6, 'sched.', 1.0, 'start', BLUE)


def legend_and_blocks():
    kvs = g(C.kv)
    line([(318, 5), (318, 292)], 0.5)
    text(320.5, 9.8, 'LEGEND', 2.0, 'start', K, True)
    items1 = [f'MV AC power conductor ({kvs} kV)', 'LV AC power conductor', 'DC power conductor', 'Control / communication link',
              'CT / VT secondary wiring', 'Circuit breaker (ANSI 52)', 'Load-break switch — closed', 'Load-break switch — open (N.O.)',
              'Earthing switch', 'Current transformer (CT)', 'Voltage transformer (VT)', 'Earth']
    items2 = ['Power transformer', 'PCS / inverter (DC/AC)', f'Battery ({C.bat["chemistry"]} unit)', 'Fuse', 'DC disconnector',
              'Protection relay / meter / controller', 'Cable termination', 'Existing equipment (grey)', 'OEM package boundary',
              'BESS block boundary', 'POI marker', 'Hold point — see TBC register (Sht 3)']
    for col, items in ((0, items1), (1, items2)):
        sx = 325 if col == 0 else 371.5
        for i, lab in enumerate(items):
            sy = 15.5 + i * 5.85
            text(sx + 5.3, sy + 0.5, lab, 1.25)
            key = (col, i)
            if key == (0, 0): line([(sx - 4, sy), (sx + 4, sy)], MVW)
            elif key == (0, 1): line([(sx - 4, sy), (sx + 4, sy)], LVW)
            elif key == (0, 2): line([(sx - 4, sy), (sx + 4, sy)], LVW, DCC)
            elif key == (0, 3): line([(sx - 4, sy), (sx + 4, sy)], 0.35, BLUE, 'dash')
            elif key == (0, 4): line([(sx - 4, sy), (sx + 4, sy)], 0.3, SEC, 'dot')
            elif key == (0, 5):
                with xf(sx, sy, 0.7): line([(0, -3.6), (0, -2)], MVW); cb(0, 0); line([(0, 2), (0, 3.6)], MVW)
            elif key in ((0, 6), (0, 7)):
                with xf(sx, sy, 0.62): line([(0, -4.4), (0, -3)], MVW); lbs(0, 0, open_=(i == 7), side=1); line([(0, 3), (0, 4.4)], MVW)
            elif key == (0, 8):
                with xf(sx - 1.6, sy - 2.3, 0.85): line([(0, -0.6), (0, 3.4)], 0.3); es(0, 0, side=1)
            elif key == (0, 9): line([(sx, sy - 2.5), (sx, sy + 2.5)], MVW); ctsym(sx, sy)
            elif key == (0, 10): line([(sx, sy - 2.6), (sx, sy - 2.2)], 0.3); vt(sx, sy - 2.2, K, 1.2)
            elif key == (0, 11): ground(sx, sy - 1.5)
            elif key == (1, 0):
                with xf(sx, sy, 0.42): txsym(0, -3.5, 3.5, 4.5)
            elif key == (1, 1):
                with xf(sx, sy, 0.36): inverter(0, -6.5)
            elif key == (1, 2):
                with xf(sx, sy - 1.6, 0.85): battery(0, 0, DCC)
            elif key == (1, 3): line([(sx, sy - 2.5), (sx, sy + 2.5)], LVW); fuse(sx, sy)
            elif key == (1, 4):
                with xf(sx, sy, 0.62): line([(0, -4.4), (0, -3)], LVW, DCC); lbs(0, 0, DCC, circle=False); line([(0, 3), (0, 4.4)], LVW, DCC)
            elif key == (1, 5): rect(sx - 3.5, sy - 2, 7, 4, 0.3); text(sx, sy + 0.5, '51', 1.3, 'middle', K, True)
            elif key == (1, 6): line([(sx, sy - 2.5), (sx, sy - 0.8)], MVW); term(sx, sy - 0.8); line([(sx, sy + 0.7), (sx, sy + 2.5)], MVW)
            elif key == (1, 7): line([(sx - 4, sy), (sx - 1.5, sy)], MVW, GREY); cb(sx, sy, GREY, 3); line([(sx + 1.5, sy), (sx + 4, sy)], MVW, GREY)
            elif key == (1, 8): rect(sx - 4, sy - 2, 8, 4, 0.3, ORG, 'dashdot')
            elif key == (1, 9): rect(sx - 4, sy - 2, 8, 4, 0.3, NAVY, 'dash')
            elif key == (1, 10): rect(sx - 3.5, sy - 2, 7, 4, 0.4, RED); text(sx, sy + 0.55, 'POI', 1.3, 'middle', RED, True)
            elif key == (1, 11): hold(sx, sy, 'n')
    line([(318, 86.5), (415, 86.5)], 0.4)
    y = 90.6
    text(320.5, y, 'KEY ELECTRICAL RATINGS — PROJECT BASIS', 1.7, 'start', K, True)
    b = C.bat
    convl = (f'PCS: {C.n_pcs} × {C.pcs["short_name"]} {C.pcs["kva_40"]:,} kVA @ 40 °C = {g(C.s_total, 2)} MVA' if C.arch != 'ac_block'
             else f'Inverters: {C.n_units} × {g(C.conv_rating * 1000, 0)} kVA (integrated) = {g(C.s_total, 2)} MVA')
    rl = [f'Battery: {C.n_units} × {b["vendor"]} {b["model"]} @ {C.e_unit:,.0f} kWh'[:68],
          f'Installed energy (nominal, BOL): {C.e_total:,.2f} MWh — {C.e_block:,.2f} MWh per block',
          convl[:68],
          f'MV system: {kvs} kV, 3-phase, {g(C.freq, 0)} Hz — {C.n_blocks} blocks, {C.n_feeders} feeder(s)',
          f'I rated @ {g(C.s_total, 2)} MVA, {kvs} kV = {C.i_total:,.1f} A',
          f'I rated per block @ {g(C.s_block, 2)} MVA, {kvs} kV = {C.i_block:,.1f} A',
          f'POI discharge limit: P ≤ {g(C.poi_mw)} MW (active power, PPC-controlled)',
          f'POI energy requirement: {g(C.poi_mw)} MW × {g(C.duration)} h = {g(C.poi_mwh)} MWh',
          f'I @ {g(C.poi_mw)} MW, {kvs} kV equiv.: {C.I(C.poi_mw):,.1f} A (PF 1.0) · {C.I(C.s_poi):,.1f} A (PF {g(C.pf, 2)})',
          f'Installed AC / POI limit = {g(C.s_total, 2)} MVA / {g(C.poi_mw)} MW = {C.s_total / C.poi_mw:.2f}',
          f'Installed / required POI energy = {C.e_total:,.2f} / {g(C.poi_mwh)} = {C.e_total / C.poi_mwh:.2f}',
          f'Project life {C.life} years — usable energy & degradation TBC [H14]']
    for i, s in enumerate(rl):
        text(320.5, y + 3.0 + i * 2.35, s, 1.25)
    y2 = y + 3.0 + len(rl) * 2.35 + 0.6
    rect(320, y2 - 2.1, 93, 5.2, 0.35, RED)
    text(366.5, y2 + 0.3, f'{g(C.s_total, 2)} MVA = INSTALLED AC CAPABILITY — NOT THE POI EXPORT LIMIT.', 1.3, 'middle', RED, True)
    text(366.5, y2 + 2.3, f'PPC-01 LIMITS BESS OUTPUT TO {g(C.poi_mw)} MW AT THE POI.', 1.3, 'middle', RED, True)
    line([(318, y2 + 4.6), (415, y2 + 4.6)], 0.4)
    y3 = y2 + 8.4
    text(320.5, y3, 'GENERAL NOTES', 1.7, 'start', K, True)
    if C.arch == 'mv_skid':
        arch_note = [f'4. MV transformer, RMU, LV CB & aux supply are within the {C.pcs["short_name"]} package'[:84], '    and shown indicatively. No additional external block transformer. [H3]']
    elif C.arch == 'lv_inverter':
        arch_note = ['4. LV inverter with separate MV transformer and RMU per block, shown indicatively.', '    Package boundaries and supply split TBC. [H3]']
    else:
        arch_note = ['4. Battery units have integrated inverters (AC block); LV AC collection to one MV', '    transformer and RMU per block, shown indicatively. [H3]']
    notes = ['1. PRELIMINARY drawing for internal engineering review only. Not for construction,', '    procurement or utility submission.',
             f'2. Basis: {C.n_blocks} blocks × ({C.upb} battery units + {"MV TX" if C.arch == "ac_block" else str(C.ppb) + " PCS"}); {C.n_feeders} × {kvs} kV feeder(s).',
             '3. Each feeder is loop-in/loop-out through the block RMUs; the last outgoing switch is', '    normally open. Single-ended radial — no ring closure to the collector bus.']
    notes += arch_note
    notes += [f'5. Block BLK-01 hold markers are typical for BLK-01…{C.n_blocks:02d}.', '6. Existing equipment (grey) is simplified — verify against as-built records.',
              '7. ANSI device numbers per IEEE C37.2 are indicative. No relay settings are', '    shown; settings by protection coordination study. [H6]',
              '8. "TBC" = data not yet available; to be confirmed by OEM data or detailed study.',
              '9. Converter ratings are at 40 °C; site derating TBC. [H9]', '10. MV system earthing, BESS earth grid & cable screen bonding TBC. [H7]',
              '11. Charging source & charge power limit TBC.', '12. Sheets 2–5: equipment schedule, assumptions & TBC register, protection &', '    control interface schedule, calculation sheet.']
    for i, s in enumerate(notes):
        text(320.5, y3 + 3.0 + i * 2.2, s, 1.2)
    title_block(1)


def title_block(sheet):
    tb = 230; P = C.P
    rect(318, tb, 97, 62, 0.5)
    for yy in (233.6, 237.6, 241.6): line([(318, yy), (415, yy)], 0.25)
    for xx in (326, 342, 393, 404): line([(xx, tb), (xx, 241.6)], 0.25)
    for xx, s in ((322, 'REV'), (334, 'DATE'), (367.5, 'DESCRIPTION'), (398.5, 'BY'), (409.5, 'CHK')): text(xx, 232.6, s, 1.1, 'middle', K, True)
    for xx, s in ((322, str(P['sld_rev'])), (334, str(P['report_date'])), (367.5, 'PRELIMINARY — ISSUED FOR INTERNAL REVIEW'), (398.5, 'TBC'), (409.5, 'TBC')):
        text(xx, 236.4, s, 1.1, 'middle')
    line([(318, 250), (415, 250)], 0.25)
    text(320.5, 247.4, 'SUNSTRIPE', 3.0, 'start', K, True)
    text(412.5, 245.0, 'ELECTRICAL ENGINEERING', 1.2, 'end'); text(412.5, 247.4, 'BESS & MV POWER SYSTEMS', 1.2, 'end')
    text(320.5, 252.4, 'PROJECT', 1.0, 'start', SEC)
    text(320.5, 255.0, f'{P["project_name"].upper()} — {g(C.poi_mw)} MW / {g(C.poi_mwh)} MWh BESS'[:52], 1.6, 'start', K, True)
    line([(318, 256.6), (415, 256.6)], 0.25)
    text(320.5, 259.0, 'TITLE', 1.0, 'start', SEC)
    text(320.5, 261.8, 'ELECTRICAL SINGLE LINE DIAGRAM', 2.1, 'start', K, True)
    text(320.5, 264.4, f'BESS {C.e_total:,.2f} MWh / {g(C.s_total, 2)} MVA — {g(C.poi_mw)} MW / {g(C.poi_mwh)} MWh AT POI', 1.3, 'start')
    line([(318, 266), (415, 266)], 0.25)
    rect(319.5, 267, 94, 4.6, 0.5, RED); text(366.5, 270.3, 'PRELIMINARY – NOT FOR CONSTRUCTION', 2.1, 'middle', RED, True)
    line([(318, 272.6), (415, 272.6)], 0.25)
    for xx in (360, 372, 392, 403): line([(xx, 272.6), (xx, 282)], 0.25)
    line([(318, 282), (415, 282)], 0.25)
    for x0, x1, lab, val, sz in ((318, 360, 'DRAWING No.', str(P['sld_number']), 2.6), (360, 372, 'REV', str(P['sld_rev']), 2.6), (372, 392, 'SHEET', f'{sheet} OF 5', 1.8),
                                 (392, 403, 'SIZE', 'A3', 1.8), (403, 415, 'SCALE', 'NTS', 1.8)):
        text(x0 + 1.2, 274.4, lab, 1.0, 'start', SEC); text((x0 + x1) / 2, 280.0, val, sz, 'middle', K, True)
    for xx in (342, 366, 390): line([(xx, 282), (xx, 292)], 0.25)
    for x0, x1, lab, val in ((318, 342, 'DRAWN', 'TBC'), (342, 366, 'CHECKED', 'TBC'), (366, 390, 'APPROVED', 'TBC'), (390, 415, 'DATE', str(P['report_date']))):
        text(x0 + 1.2, 283.8, lab, 1.0, 'start', SEC); text((x0 + x1) / 2, 289.2, val, 1.3, 'middle', K, True)


def build(cfg):
    global C, SLOTS
    C = cfg; PR.clear()
    nb = C.feeder_blocks[0]
    shown = list(range(1, nb + 1)) if nb <= 6 else [1, 2, 3, 4, 5, nb]
    SLOTS = [(bn, 46 + 48 * i) for i, bn in enumerate(shown)]
    rect(10, 5, 405, 287, 0.6)
    main_area(); legend_and_blocks()


# ---------------------------------------------------------------- writers
DASH = {'dash': '1.4 0.8', 'dashdot': '3 0.7 0.5 0.7', 'dot': '0.35 0.55'}
FONT = "'Liberation Sans', Arial, Helvetica, sans-serif"


def f(v): return f'{v:.3f}'.rstrip('0').rstrip('.')


def to_svg(standalone=True):
    o = []
    if standalone:
        o.append('<?xml version="1.0" encoding="UTF-8"?>')
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297" font-family="{FONT}">')
    o.append('<title>BESS-SLD-001 Rev 0 - Preliminary Electrical Single Line Diagram</title>')
    o.append('<rect x="0" y="0" width="420" height="297" fill="#ffffff"/>')
    for p in PR:
        da = f' stroke-dasharray="{DASH[p["dash"]]}"' if p.get('dash') else ''
        if p['t'] == 'line':
            pts = ' '.join(f'{f(x)},{f(y)}' for x, y in p['pts'])
            o.append(f'<polyline points="{pts}" fill="none" stroke="{p["c"]}" stroke-width="{f(p["w"])}"{da} stroke-linejoin="round"/>')
        elif p['t'] == 'rect':
            o.append(f'<rect x="{f(p["x"])}" y="{f(p["y"])}" width="{f(p["w"])}" height="{f(p["h"])}" fill="{p["fill"] or "none"}" stroke="{p["c"]}" stroke-width="{f(p["sw"])}"{da}/>')
        elif p['t'] == 'circ':
            o.append(f'<circle cx="{f(p["x"])}" cy="{f(p["y"])}" r="{f(p["r"])}" fill="{p["fill"] or "none"}" stroke="{p["c"]}" stroke-width="{f(p["sw"])}"/>')
        elif p['t'] == 'poly':
            pts = ' '.join(f'{f(x)},{f(y)}' for x, y in p['pts'])
            o.append(f'<polygon points="{pts}" fill="{p["fill"] or "none"}" stroke="{p["c"]}" stroke-width="{f(p["sw"])}"/>')
        elif p['t'] == 'text':
            anc = p['anchor']; tr = f' transform="rotate({p["rot"]} {f(p["x"])} {f(p["y"])})"' if p['rot'] else ''
            o.append(f'<text x="{f(p["x"])}" y="{f(p["y"])}" font-size="{f(p["size"])}" text-anchor="{anc}" fill="{p["c"]}"'
                     f'{" font-weight=\"bold\"" if p["bold"] else ""}{tr}>{html.escape(p["s"])}</text>')
    o.append('</svg>')
    return '\n'.join(o)


ACI = {K: 7, GREY: 8, RED: 1, BLUE: 5, ORG: 30, NAVY: 150, DCC: 6, SEC: 9}
LAYERS = {'MV-POWER': (7, 'CONTINUOUS'), 'LV-POWER': (7, 'CONTINUOUS'), 'DC-POWER': (6, 'CONTINUOUS'), 'CONTROL-COMMS': (5, 'DASHED'),
          'CT-VT-SECONDARY': (9, 'DOT'), 'EXISTING': (8, 'CONTINUOUS'), 'BOUNDARY': (30, 'DASHDOT'), 'BLOCK-BOUNDARY': (150, 'DASHED'),
          'SYMBOLS': (7, 'CONTINUOUS'), 'TEXT': (7, 'CONTINUOUS'), 'HOLD': (1, 'CONTINUOUS'), 'BORDER': (7, 'CONTINUOUS')}


def dxf_layer(p):
    if p.get('layer') == 'HOLD' or (p['t'] == 'text' and p['c'] == RED and p['s'].startswith('H')): return 'HOLD'
    if p['t'] == 'text': return 'TEXT'
    if p.get('dash') == 'dash' and p['c'] == NAVY: return 'BLOCK-BOUNDARY'
    if p.get('dash') == 'dash': return 'CONTROL-COMMS'
    if p.get('dash') == 'dashdot': return 'BOUNDARY'
    if p.get('dash') == 'dot': return 'CT-VT-SECONDARY'
    if p['c'] == GREY: return 'EXISTING'
    if p['c'] == DCC: return 'DC-POWER'
    if p['t'] == 'line' and p['w'] >= 0.55: return 'MV-POWER'
    if p['t'] == 'line': return 'LV-POWER'
    return 'SYMBOLS'


def dxf_str(s):
    return ''.join(ch if ord(ch) < 128 else f'\\U+{ord(ch):04X}' for ch in s)


def to_dxf():
    H = 297.0
    o = []
    def g(code, val): o.append(f'{code}\n{val}')
    g(0, 'SECTION'); g(2, 'HEADER'); g(9, '$ACADVER'); g(1, 'AC1009'); g(9, '$INSUNITS'); g(70, 4); g(9, '$LTSCALE'); g(40, 0.25)
    g(9, '$EXTMIN'); g(10, 0); g(20, 0); g(9, '$EXTMAX'); g(10, 420); g(20, 297); g(0, 'ENDSEC')
    g(0, 'SECTION'); g(2, 'TABLES')
    lts = {'CONTINUOUS': ('Solid line', []), 'DASHED': ('Dashed __ __', [5.6, -3.2]), 'DASHDOT': ('Dash dot __ . __', [12, -2.8, 0, -2.8]), 'DOT': ('Dot . . .', [0, -2.0])}
    g(0, 'TABLE'); g(2, 'LTYPE'); g(70, len(lts))
    for nm, (desc, pat) in lts.items():
        g(0, 'LTYPE'); g(2, nm); g(70, 0); g(3, desc); g(72, 65); g(73, len(pat)); g(40, sum(abs(v) for v in pat))
        for v in pat: g(49, v)
    g(0, 'ENDTAB')
    g(0, 'TABLE'); g(2, 'LAYER'); g(70, len(LAYERS))
    for nm, (col, lt) in LAYERS.items():
        g(0, 'LAYER'); g(2, nm); g(70, 0); g(62, col); g(6, lt)
    g(0, 'ENDTAB')
    g(0, 'TABLE'); g(2, 'STYLE'); g(70, 1); g(0, 'STYLE'); g(2, 'STANDARD'); g(70, 0); g(40, 0); g(41, 1); g(50, 0); g(71, 0); g(42, 2.5); g(3, 'arial.ttf'); g(4, ''); g(0, 'ENDTAB')
    g(0, 'ENDSEC')
    g(0, 'SECTION'); g(2, 'ENTITIES')

    def pl(pts, lay, col, closed=False):
        g(0, 'POLYLINE'); g(8, lay); g(62, col); g(66, 1); g(10, 0); g(20, 0); g(30, 0); g(70, 1 if closed else 0)
        for x, y in pts:
            g(0, 'VERTEX'); g(8, lay); g(10, f(x)); g(20, f(H - y)); g(30, 0)
        g(0, 'SEQEND'); g(8, lay)
    for p in PR:
        lay = dxf_layer(p); col = ACI.get(p['c'], 7)
        if p['t'] == 'line':
            pl(p['pts'], lay, col)
        elif p['t'] == 'rect':
            x, y, w, h = p['x'], p['y'], p['w'], p['h']
            pl([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], lay, col, True)
        elif p['t'] == 'poly':
            pl(p['pts'], lay, col, True)
        elif p['t'] == 'circ':
            g(0, 'CIRCLE'); g(8, lay); g(62, col); g(10, f(p['x'])); g(20, f(H - p['y'])); g(30, 0); g(40, f(p['r']))
        elif p['t'] == 'text':
            ha = {'start': 0, 'middle': 1, 'end': 2}[p['anchor']]
            g(0, 'TEXT'); g(8, lay); g(62, col); g(10, f(p['x'])); g(20, f(H - p['y'])); g(30, 0)
            g(40, f(p['size'] * 0.72)); g(1, dxf_str(p['s'])); g(7, 'STANDARD')
            if p['rot']: g(50, -p['rot'])
            if ha:
                g(72, ha); g(11, f(p['x'])); g(21, f(H - p['y'])); g(31, 0)
    g(0, 'ENDSEC'); g(0, 'EOF')
    return '\n'.join(o) + '\n'




# ---------------------------------------------------------------- pure-Python raster/PDF writer (no system tools)
def to_matplotlib(path, dpi=200):
    """Render the primitive list with matplotlib (PNG or PDF by extension). Used when
    Node/Chromium, pdftoppm and rsvg-convert are unavailable (e.g. Streamlit Cloud)."""
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon, Rectangle
    MM = 72 / 25.4  # points per mm
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 420); ax.set_ylim(297, 0); ax.axis('off')
    fig.patch.set_facecolor('white')

    def dashes(p, lw):
        if not p.get('dash'):
            return None
        seq = [float(v) * MM / max(lw, 0.05) for v in DASH[p['dash']].split()]
        return (0, seq)
    for p in PR:
        t = p['t']
        if t == 'line':
            lw = p['w'] * MM; xs, ys = zip(*p['pts'])
            ls = dashes(p, lw) or '-'
            ax.plot(xs, ys, color=p['c'], linewidth=lw, linestyle=ls, solid_joinstyle='round', solid_capstyle='butt')
        elif t == 'rect':
            lw = p['sw'] * MM
            ax.add_patch(Rectangle((p['x'], p['y']), p['w'], p['h'], fill=bool(p['fill']), facecolor=p['fill'] or 'none',
                                   edgecolor=p['c'], linewidth=lw, linestyle=dashes(p, lw) or '-'))
        elif t == 'circ':
            ax.add_patch(Circle((p['x'], p['y']), p['r'], fill=bool(p['fill']), facecolor=p['fill'] or 'none',
                                edgecolor=p['c'], linewidth=p['sw'] * MM))
        elif t == 'poly':
            ax.add_patch(Polygon(p['pts'], closed=True, fill=bool(p['fill']), facecolor=p['fill'] or 'none',
                                 edgecolor=p['c'], linewidth=p['sw'] * MM))
        elif t == 'text':
            ax.text(p['x'], p['y'], p['s'], fontsize=p['size'] * MM, color=p['c'], fontweight='bold' if p['bold'] else 'normal',
                    ha={'start': 'left', 'middle': 'center', 'end': 'right'}[p['anchor']], va='baseline',
                    rotation=-p['rot'] if p['rot'] else 0, rotation_mode='anchor', family=['Liberation Sans', 'Arial', 'DejaVu Sans'])
    fig.savefig(path, dpi=dpi, facecolor='white')
    plt.close(fig)
    return path
