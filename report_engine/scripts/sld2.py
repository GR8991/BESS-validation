"""Preliminary SLD — 2 sheets (A3): overall substation + MV collector, and the typical BESS block.

Drawn once into a list of primitives (mm, origin top-left) and exported to SVG, vector PDF (matplotlib, no
system tools needed) and DXF R12. Driven by the design spec produced by core/elec_design.py.
"""
import math

K, G, R, BL, PU, OR = '#111111', '#8a8a8a', '#D21F0A', '#2459A9', '#8E44AD', '#C46A00'
W, H = 420.0, 297.0


def g(v, d=2):
    if not isinstance(v, (int, float)):
        return str(v)
    s = f'{v:,.{d}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


class Sheet:
    def __init__(self):
        self.ops = []; self.xf = [(0.0, 0.0, 1.0)]

    # transform stack (local block drawings)
    def push(self, dx, dy, sc=1.0):
        x0, y0, s0 = self.xf[-1]; self.xf.append((x0 + dx * s0, y0 + dy * s0, s0 * sc))

    def pop(self): self.xf.pop()
    def P(self, x, y): x0, y0, s = self.xf[-1]; return (x0 + x * s, y0 + y * s)
    def S(self, v): return v * self.xf[-1][2]

    def line(self, pts, w=0.35, c=K, dash=None):
        self.ops.append(('line', [self.P(*p) for p in pts], self.S(w), c, dash))

    def rect(self, x, y, w, h, sw=0.3, c=K, dash=None, fill=None):
        px, py = self.P(x, y); self.ops.append(('rect', px, py, self.S(w), self.S(h), self.S(sw), c, dash, fill))

    def circ(self, x, y, r, sw=0.3, c=K, fill=None):
        px, py = self.P(x, y); self.ops.append(('circ', px, py, self.S(r), self.S(sw), c, fill))

    def t(self, x, y, txt, sz=1.8, anc='start', c=K, b=False):
        for i, ln in enumerate(str(txt).split('\n')):
            px, py = self.P(x, y + i * sz * 1.25); self.ops.append(('text', px, py, ln, self.S(sz), anc, c, b))

    # symbols ---------------------------------------------------------------
    def cb(self, x, y, c=K, sz=3.2, lab=None):
        self.rect(x - sz / 2, y - sz / 2, sz, sz, 0.4, c, fill='#ffffff')
        if lab: self.t(x - sz / 2 - 1, y + 0.6, lab, 1.5, 'end', c, True)

    def tx(self, x, y, r=4, c=K, sw=0.4):
        self.circ(x, y - r * 0.7, r, sw, c, '#ffffff'); self.circ(x, y + r * 0.7, r, sw, c)

    def ct(self, x, y, c=K): self.circ(x, y, 1.0, 0.3, c)

    def lbs(self, x, y, c=K):
        self.line([(x, y - 2), (x, y - 1)], 0.35, c); self.line([(x, y + 2), (x, y + 1)], 0.35, c)
        self.line([(x, y + 1), (x - 1.1, y - 1.4)], 0.35, c); self.circ(x, y - 1, 0.35, 0.2, c, c)

    def relay(self, x, y, lab, txt, c=K):
        self.rect(x, y - 2.2, 7, 4.4, 0.3, c, fill='#ffffff'); self.t(x + 3.5, y + 0.6, lab, 1.4, 'middle', c, True)
        self.t(x + 8.2, y - 0.4, txt, 1.35, 'start', c)

    def inv(self, x, y, w=9, c=K):
        self.rect(x - w / 2, y, w, w, 0.35, c, fill='#ffffff'); self.line([(x - w / 2, y + w), (x + w / 2, y)], 0.25, c)
        self.t(x - w / 4, y + w / 3, '~', w * 0.24, 'middle', c); self.t(x + w / 4, y + w * 0.9, '=', w * 0.24, 'middle', c)

    def bat(self, x, y, c=PU):
        for i in range(2):
            yy = y + i * 1.6
            self.line([(x - 2.6, yy), (x + 2.6, yy)], 0.5, c); self.line([(x - 1.4, yy + 0.7), (x + 1.4, yy + 0.7)], 0.5, c)

    def gnd(self, x, y, c=K):
        self.line([(x, y), (x, y + 1.2)], 0.3, c)
        for i, w in enumerate((2, 1.3, 0.6)): self.line([(x - w, y + 1.2 + i * 0.6), (x + w, y + 1.2 + i * 0.6)], 0.3, c)

    def fuse(self, x, y, c=K): self.rect(x - 0.7, y - 1.5, 1.4, 3, 0.3, c)


# ----------------------------------------------------------------------------- common frame
def frame(s, sp, sheet, title):
    d, p = sp['doc'], sp['project']
    s.rect(6, 6, 408, 285, 0.7); s.line([(332, 6), (332, 291)], 0.5)
    s.t(12, 14, 'PRELIMINARY – NOT FOR CONSTRUCTION', 2.6, c=R, b=True)
    s.rect(332, 228, 82, 63, 0.4)
    for yy in (240, 252, 266, 280): s.line([(332, yy), (414, yy)], 0.3)
    s.t(335, 232.5, f"REV {d['sld_rev']}  ·  {d['date']}  ·  {d['status'].upper()}", 1.45)
    s.t(335, 236.5, f"Prepared {d['prepared']} · Reviewed {d['reviewed']} · Approved {d['approved']}"[:95], 1.3, c=G)
    s.t(335, 248, 'SUNSTRIPE', 3.6, b=True); s.t(411, 248, 'ELECTRICAL ENGINEERING', 1.4, 'end', c=G)
    s.t(335, 257, f"{p['name'].upper()} — {g(p['power_mw'])} MW / {g(p['energy_mwh'])} MWh"[:60], 1.9, b=True)
    s.t(335, 261, f"{p['location']} · {sp['interconnection']['short']}"[:80], 1.35, c=G)
    s.t(335, 271, title, 2.0, b=True); s.t(335, 275, 'ELECTRICAL SINGLE LINE DIAGRAM', 1.5, c=G)
    s.rect(334, 281.5, 46, 7.5, 0.5, R); s.t(357, 286.4, 'PRELIMINARY – NOT FOR CONSTRUCTION', 1.45, 'middle', R, True)
    s.t(384, 285, d['sld_number'], 1.7, b=True); s.t(384, 288.5, f"Rev {d['sld_rev']} · Sheet {sheet} of 2 · A3 · NTS", 1.4, c=G)


def legend(s, y0=12):
    s.t(335, y0, 'LEGEND', 2.2, b=True)
    items = [('mv', 'MV AC conductor'), ('lv', 'LV AC conductor'), ('dc', 'DC conductor'), ('cb', 'Circuit breaker (ANSI 52)'),
             ('lbs', 'Load-break switch'), ('tx', 'Power transformer'), ('inv', 'PCS (DC/AC)'), ('bat', 'Battery container'),
             ('rel', 'Protection relay (ANSI)'), ('ct', 'Current transformer'), ('ex', 'Existing equipment (grey)'), ('blk', 'BESS block boundary')]
    for i, (k, lab) in enumerate(items):
        x, y = 337 + (i % 2) * 40, y0 + 6 + (i // 2) * 7.2
        if k == 'mv': s.line([(x - 2, y), (x + 5, y)], 0.9)
        elif k == 'lv': s.line([(x - 2, y), (x + 5, y)], 0.4)
        elif k == 'dc': s.line([(x - 2, y), (x + 5, y)], 0.4, PU)
        elif k == 'cb': s.cb(x + 1.5, y, sz=2.6)
        elif k == 'lbs': s.lbs(x + 1.5, y)
        elif k == 'tx': s.tx(x + 1.5, y, 1.8)
        elif k == 'inv': s.inv(x + 1.5, y - 2.5, 5)
        elif k == 'bat': s.bat(x + 1.5, y - 1)
        elif k == 'rel': s.rect(x - 1.5, y - 1.5, 6, 3, 0.3); s.t(x + 1.5, y + 0.6, '51', 1.3, 'middle', b=True)
        elif k == 'ct': s.ct(x + 1.5, y)
        elif k == 'ex': s.rect(x - 1.5, y - 1.5, 6, 3, 0.4, G)
        elif k == 'blk': s.rect(x - 1.5, y - 1.5, 6, 3, 0.4, BL, '1 0.6')
        s.t(x + 7, y + 0.6, lab, 1.4)


def panel_text(s, y, title, lines, sz=1.4, step=3.9):
    s.line([(332, y - 5), (414, y - 5)], 0.4); s.t(335, y, title, 2.0, b=True)
    for i, ln in enumerate(lines): s.t(335, y + 5 + i * step, ln, sz)
    return y + 5 + len(lines) * step + 7


def wrap(txt, n=64):
    out, cur = [], ''
    for w in str(txt).split(' '):
        if len(cur) + len(w) + 1 > n and cur: out.append(cur); cur = '    ' + w
        else: cur = (cur + ' ' + w) if cur else w
    return out + ([cur] if cur else [])


# ----------------------------------------------------------------------------- sheet 1
def sheet1(sp):
    s = Sheet(); frame(s, sp, 1, 'OVERALL SLD — SUBSTATION & MV COLLECTOR'); legend(s)
    D = sp['design']; B, F, S = D['blocks'], D['feeders'], D['substation']; ic = sp['interconnection']
    existing = ic['mode'] == 'existing'
    C = G if existing else K; ex = 'EX-' if existing else ''
    mv, hv = D['mv_kv'], D['hv_kv']; ng = 1 if existing else max(1, int(S['n_gsu']))
    loops = F['loops']; nf = len(loops)
    per = math.ceil(nf / ng)
    secs = [list(range(i * per, min(nf, (i + 1) * per))) for i in range(ng)]
    x_left, x_right = 14.0, (300.0 if not existing else 255.0)
    x_end = x_right - 12 if not existing else x_right
    dx = (x_end - 24) / max(nf - 1, 1) if nf > 1 else 0
    fx = [24 + i * dx for i in range(nf)] if nf > 1 else [60.0]
    xs = [150.0] if ng == 1 else [(fx[sec[0]] + fx[sec[-1]]) / 2 + dx / 2 for sec in secs]
    s.line([(min(xs) - 40, 22), (max(xs) + (75 if ic['mode'] == 'colocated' else 40), 22)], 1.6, G)
    s.t((min(xs) + max(xs)) / 2, 19.5, f'UTILITY {g(hv)} kV TRANSMISSION SYSTEM — fault level TBC', 1.6, 'middle', G)
    if ng > 1:
        s.line([(min(xs), 30), (max(xs), 30)], 1.0, C); s.t(max(xs) + 4, 31, f'HV BUS — {S["hv_arrangement"]}', 1.5, c=C, b=True)
    if ic['mode'] == 'colocated':
        xc = max(xs) + 70
        s.line([(xc, 22), (xc, 40)], 0.5, G); s.cb(xc, 30, G); s.t(xc + 3, 36, f"TO {ic['facility_name'].upper()}\n(existing {ic['facility_type'].lower()} — shared POI)", 1.45, c=G)
    for k, X in enumerate(xs):
        n = '' if ng == 1 else str(k + 1)
        s.line([(X, 22), (X, 30)], 0.6, C)
        if k == 0:
            s.rect(X + 4, 25, 9, 4.5, 0.5, R); s.t(X + 8.5, 28.2, 'POI', 1.8, 'middle', R, True)
            s.t(X + 15, 28.1, 'POINT OF INTERCONNECTION · revenue metering', 1.45, c=R)
        s.lbs(X, 34, C); s.t(X + 3, 35, f'{ex}89-H{n or 1}', 1.45, c=C)
        s.cb(X, 41, C); s.t(X - 3, 41.6, f'{ex}52-H{n or 1}', 1.5, 'end', C, True); s.ct(X, 45.5, C)
        if k == len(xs) - 1:
            s.relay(X + 6, 41, '21/67', f'HV line · 50BF · 25 · 27/59 · 81O/U\n{S["hv_breaker_a"]} A HV breaker', C)
        s.line([(X, 30), (X, 52)], 0.6, C)
        s.tx(X, 60, 6.5, C, 0.5)
        if existing:
            gsu = f"{g(S.get('existing_gsu_mva') or 0)} MVA (existing)" if S.get('existing_gsu_mva') else 'rating TBC (existing)'
            s.t(X + 9, 56, 'EX-T-01 GSU (EXISTING)', 1.9, c=C, b=True); s.t(X + 9, 59.5, f'{gsu}\n{g(hv)}/{g(mv)} kV', 1.5, c=C)
        else:
            s.t(X + 9, 56, f'T-0{k + 1} GSU', 1.9, c=C, b=True)
            s.t(X + 9, 59.5, f"{S['gsu_rating']}\n{g(hv)}/{g(mv)} kV · YNd1 · Z ≈ 10 % TBC\nOLTC ±10 % TBC", 1.45, c=C)
            if k == 0: s.relay(X - 36, 60, '87T', '63 · 26/49\n51G · 50/51', C)
        s.gnd(X - 9, 67, C); s.line([(X - 4, 64), (X - 9, 64), (X - 9, 67)], 0.3, C)
        s.line([(X, 68), (X, 92)], 0.6, C)
        s.ct(X, 75, C); s.cb(X, 80, C); s.t(X - 3, 80.6, f'{ex}52-M{n or 1}', 1.5, 'end', C, True)
        if k == len(xs) - 1 or ng == 1:
            s.relay(X + 6, 80, '87B', f'50/51 · 51N\n{S["main_breaker_a"]} A MV main', C)
    bx0, bx1 = min(xs) - 52, max(xs) + 62
    if existing:
        s.rect(bx0, 24, bx1 - bx0, 64, 0.4, G, '2 1'); s.t(bx0 + 2, 86, f"EXISTING {ic['plant_name'].upper()} SUBSTATION (grey = existing)", 1.6, c=G, b=True)
    else:
        s.rect(bx0, 24, bx1 - bx0, 64, 0.5, R, '2 1'); s.t(bx0 + 2, 86, 'BESS PROJECT SUBSTATION (NEW)', 1.8, c=R, b=True)
    # MV bus (split in sections when ng > 1)
    busc = G if existing else K
    if ng == 1:
        s.line([(x_left, 92), (322, 92)], 1.8, busc)
    else:
        cuts = [(fx[secs[i][-1]] + fx[secs[i + 1][0]]) / 2 for i in range(ng - 1)]
        edges = [x_left] + cuts + [322]
        for i in range(ng):
            s.line([(edges[i] + (2.5 if i else 0), 92), (edges[i + 1] - (2.5 if i < ng - 1 else 0), 92)], 1.8, busc)
        for c_ in cuts:
            s.cb(c_, 92, sz=2.8); s.t(c_, 97, '52-T (N.O.)', 1.3, 'middle', b=True)
    s.t(16, 90, (f"EX-MVB-01 EXISTING {g(mv)} kV MV COLLECTOR BUS" if existing else f"MVB-01 {g(mv)} kV MV COLLECTOR BUS")
        + f" · 3ϕ · {g(sp['project']['frequency'])} Hz · {S['main_breaker_a']} A · fault rating TBC", 1.55, c=busc, b=True)
    if existing:
        for i, x in enumerate((268, 285, 302)):
            s.line([(x, 92), (x, 104)], 0.4, G); s.cb(x, 98, G); s.t(x, 108, f"EX-{ic['plant_type_short']} F{i + 1}", 1.3, 'middle', G)
        s.t(285, 112, 'existing feeders (simplified)', 1.3, 'middle', G)
    else:
        s.line([(312, 92), (312, 99)], 0.4); s.fuse(312, 97); s.tx(312, 104, 2.6); s.t(316, 103, 'SST-01\nstation service\nkVA TBC', 1.3)
    # collector system
    s.rect(10, 116, 318, 168, 0.5, BL, '2 1')
    s.t(13, 281, f"COLLECTOR SYSTEM — OUTDOOR · {nf} FEEDER{'S' if nf > 1 else ''} · LOOP-IN / LOOP-OUT · 3×1C {F['cable']} {F['metal']} 35 kV MV-105, direct buried", 1.55, c=BL, b=True)
    mx = max(loops)
    bw = min(29.0, (dx - 2) if nf > 1 else 29.0); bh = min(38.0, 148.0 / mx)
    sc = max(0.35, min(bw / 29.0, bh / 38.0))
    bcont = B.get('block_containers') or [B['cont_per_block']] * B['n_blocks']
    for i, k in enumerate(loops):
        x = fx[i]
        s.line([(x, 92), (x, 112)], 0.8)
        s.cb(x, 99, sz=3.0); s.t(x - 2.2, 99.6, f'52-F{i + 1}', 1.35, 'end', b=True); s.ct(x, 103.5)
        if sc > 0.55: s.rect(x + 2, 104.5, 6, 3, 0.3, fill='#ffffff'); s.t(x + 5, 106.6, '51', 1.3, 'middle', b=True)
        s.t(x + 1.5, 111, f'MVC-F{i + 1}', 1.35, c=BL, b=True)
        s.t(x + 1, 124, f"{k} blk · {k * F['i_block']:.0f} A · {k * F['i_block'] / F['ampacity'] * 100:.0f}%", 1.25 if sc > 0.6 else 1.0, c=BL)
        ytop = 126.0; step = 38 * sc
        s.line([(x, 112), (x, ytop + (k - 1) * step + 12 * sc)], 0.8)
        for j in range(k):
            y = ytop + j * step; num = sum(loops[:i]) + k - j
            s.push(x, y, sc)
            s.rect(-4, 2, 29, 30, 0.35, BL, '1 0.6')
            s.lbs(0, 6); s.lbs(0, 15)
            s.line([(0, 10), (8, 10), (8, 12.5)], 0.4)
            s.cb(8, 13.5, sz=2.4); s.tx(8, 21, 3.2)
            s.t(13, 7, f'BLK-{num:02d}', 1.6, c=BL, b=True); s.t(13, 10.5, f'RMU-{num:02d}', 1.25)
            s.t(13, 19, f"TX {g(D['tx_mva'])} MVA\n{g(mv)}/{g(D['lv_kv'])} kV", 1.2)
            nc = bcont[num - 1] if num - 1 < len(bcont) else B['cont_per_block']
            s.t(13, 25.5, f"{B['pcs_per_block']}×PCS {g(D['pcs_mva'])} MVA\n{nc}×BAT {g(D['cont_mwh'], 3)}", 1.15, c=PU)
            s.pop()
        s.t(x, ytop + (k - 1) * step + 32 * sc + 2.5, 'END OF LOOP', 1.2, 'middle', R, True)
    # right panel
    kr = [f"POI: {g(sp['project']['power_mw'])} MW / {g(sp['project']['energy_mwh'])} MWh · PF {g(D['pf'])} · {g(hv)} kV",
          f"Battery: {B['n_cont_final']} × {sp['equipment']['battery']} {g(D['cont_mwh'], 3)} MWh = {B['n_cont_final'] * D['cont_mwh']:,.2f} MWh",
          f"Block: {B['pcs_per_block']} PCS {g(D['pcs_mva'])} MVA + {B['cont_per_block']} BAT on 1 × {g(D['tx_mva'])} MVA TX",
          f"Blocks: {B['n_blocks']} × {B['block_mwh']:.2f} MWh · {B['n_pcs']} PCS = {B['s_total']:.1f} MVA",
          f"PCS loading at POI power: {B['pcs_loading'] * 100:.0f} %",
          f"Block current @ {g(mv)} kV: {F['i_block']:.1f} A",
          f"Feeders: {nf} ({'-'.join(map(str, loops))}) · {F['cable']} {F['metal']}",
          f"Cable: {F['ampacity']} A × {F['derate'] * 100:.0f} % = {F['usable']:.0f} A usable",
          f"Max feeder: {F['i_feeder_max']:.0f} A ({F['loading'] * 100:.0f} %) · breaker {F['breaker_a']} A",
          f"MV bus: {S['mv_bus_a']:,.0f} A · main breaker {S['main_breaker_a']} A",
          (f"GSU: existing {g(S['existing_gsu_mva'])} MVA · BESS export {S['s_export']:.1f} MVA" if existing and S.get('existing_gsu_mva')
           else 'GSU: existing — rating TBC' if existing else f"GSU: {ng} × {S['gsu_rating']}"),
          f"Design basis: {sp['design_basis']['label']}"]
    y = panel_text(s, 62, 'KEY ELECTRICAL RATINGS — PROJECT BASIS', kr, 1.38, 3.9)
    notes = ['1. Preliminary drawing for reference only — not for construction.',
             '2. Generated from the BESS Sizing Tool electrical design.',
             '3. Each feeder is looped through the block RMUs: the first block is at',
             '    the far end; the last block lands on the MV collector bus.',
             '4. Cable ampacity typical (35 kV, direct buried, 90 °C, RHO 90) —',
             '    verify by site thermal study (NEC 310.60 / IEEE 835).',
             '5. Protection functions indicative (IEEE C37.2); settings by study.',
             '6. Typical block detail: Sheet 2.',
             ('7. Existing equipment grey — ratings to be confirmed by the owner.' if existing else '7. HV arrangement subject to utility requirements.'),
             '8. Earthing, auxiliary and SCADA not shown — detailed design.']
    panel_text(s, y, 'GENERAL NOTES', notes, 1.35, 3.7)
    return s


# ----------------------------------------------------------------------------- sheet 2
def sheet2(sp):
    s = Sheet(); D = sp['design']; B, F = D['blocks'], D['feeders']
    frame(s, sp, 2, f"TYPICAL BESS BLOCK DETAIL (×{B['n_blocks']})"); legend(s)
    ppb, cpb = int(B['pcs_per_block']), int(B['cont_per_block']); mv = D['mv_kv']; lv = D['lv_kv']
    s.rect(24, 24, 296, 258, 0.5, BL, '2 1')
    s.t(27, 29, f"TYPICAL BESS BLOCK — BLK-01 … BLK-{B['n_blocks']:02d}  ·  {B['block_mwh']:.2f} MWh  ·  {g(D['tx_mva'])} MVA", 2.2, c=BL, b=True)
    X = 165
    s.line([(60, 44), (270, 44)], 0.9); s.t(58, 43, 'FROM PREVIOUS BLOCK / END', 1.5, 'end', G); s.t(272, 43, 'TO NEXT\nBLOCK / BUS', 1.5, c=G)
    s.t(60, 40, f"MVC 3×1C {F['cable']} {F['metal']} 35 kV", 1.5, c=BL)
    s.rect(100, 36, 130, 40, 0.4, OR, '1.5 1'); s.t(102, 40, f'RMU-xx · {g(mv)} kV ring main unit (OEM)', 1.6, c=OR, b=True)
    s.lbs(130, 44); s.lbs(200, 44)
    s.t(124, 49, '89-A loop-in', 1.4, 'end'); s.t(206, 49, '89-B loop-out', 1.4)
    s.line([(X, 44), (X, 80)], 0.8)
    s.cb(X, 58); s.t(X - 3, 58.6, '52-T', 1.6, 'end', b=True); s.ct(X, 63)
    s.relay(X + 6, 58, '50/51', '50N/51N · transformer protection\n(RMU relay, OEM)')
    s.tx(X, 92, 9, K, 0.5)
    s.t(X + 13, 87, 'TX-xx MV TRANSFORMER', 1.9, b=True)
    s.t(X + 13, 90.5, f"{D['tx_mva'] * 1000:,.0f} kVA · {g(mv)} kV / {lv * 1000:,.0f} V\nDy11 · ONAN · Z ≈ 6–8 % TBC\noutdoor, oil-immersed", 1.5)
    s.relay(X - 46, 92, '26/63', 'oil temp · pressure\n(TX monitoring)')
    s.gnd(X + 4, 103); s.line([(X + 3, 100), (X + 4, 100), (X + 4, 103)], 0.3)
    s.line([(X, 104), (X, 116)], 0.6)
    s.line([(60, 116), (265, 116)], 1.2); s.t(60, 114, f'LV BUS {lv * 1000:,.0f} V AC', 1.6, b=True)
    s.line([(255, 116), (255, 124)], 0.4); s.cb(255, 124, sz=2.4); s.tx(255, 132, 3); s.t(260, 131, 'AUX-xx\naux transformer\nkVA TBC', 1.35)
    span = 150.0
    px = [X] if ppb == 1 else [X - span / 2 + i * span / (ppb - 1) for i in range(ppb)]
    psz = 14 if ppb <= 4 else max(8, 56 / ppb)
    even = cpb % ppb == 0
    for i, x in enumerate(px):
        s.line([(x, 116), (x, 140)], 0.5); s.cb(x, 126, sz=2.6); s.t(x - 2.5, 126.6, f'52-L{i + 1}', 1.35, 'end', b=True)
        s.inv(x, 140, psz)
        s.t(x + psz / 2 + 1.5, 145, f"PCS-{chr(65 + i)}\n{D['pcs_mva'] * 1000:,.0f} kVA", 1.4)
        s.line([(x, 140 + psz), (x, 168)], 0.5, PU); s.fuse(x, 162, PU)
        if i == 0: s.t(x + 2, 163, 'DC fuse / disconnect', 1.25, c=PU)
    cx_span = 230.0
    cx = [X] if cpb == 1 else [X - cx_span / 2 + i * cx_span / (cpb - 1) for i in range(cpb)]
    cw = min(32.0, cx_span / max(cpb, 1) - 4)
    if even and ppb > 1:
        per = cpb // ppb
        for i, x in enumerate(px):
            grp = cx[i * per:(i + 1) * per]
            s.line([(min(grp + [x]) - 2, 168), (max(grp + [x]) + 2, 168)], 0.8, PU)
        s.t(40, 166, f'DC COLLECTION — {per} container{"s" if per > 1 else ""} per PCS', 1.5, c=PU, b=True)
    else:
        s.line([(min(cx + px) - 4, 168), (max(cx + px) + 4, 168)], 0.8, PU)
        s.t(40, 166, 'DC COLLECTION (per OEM)' + ('' if even else f' — {cpb} containers / {ppb} PCS: DC split TBC'), 1.5, c=PU, b=True)
    for i, x in enumerate(cx):
        s.line([(x, 168), (x, 182)], 0.5, PU)
        s.rect(x - cw / 2, 182, cw, 42, 0.4, K, fill='#ffffff')
        s.bat(x, 190); s.t(x, 199, f'BAT-{chr(65 + i) if i < 26 else i + 1}', 1.7, 'middle', PU, True)
        if cw >= 20:
            s.t(x, 203.5, f"{sp['equipment']['battery'][:22]}\n{D['cont_mwh'] * 1000:,.0f} kWh\nBMS · fire detection", 1.3, 'middle')
        else:
            s.t(x, 203.5, f"{D['cont_mwh'] * 1000:,.0f}\nkWh", 1.2, 'middle')
    s.rect(36, 236, 272, 40, 0.3, G, fill='#fafafa')
    s.t(40, 242, 'BLOCK SUMMARY', 1.8, b=True)
    rows = [f"{cpb} containers × {g(D['cont_mwh'], 3)} MWh = {B['block_mwh']:.2f} MWh DC (BOL)",
            f"{ppb} PCS × {D['pcs_mva'] * 1000:,.0f} kVA = {ppb * D['pcs_mva']:.2f} MVA ≤ TX {g(D['tx_mva'])} MVA",
            f"MV current at {g(mv)} kV: {F['i_block']:.1f} A",
            f"Plant: {B['n_blocks']} blocks = {B['n_cont_final']} containers, {B['n_pcs']} PCS, {B['n_blocks']} MV transformers",
            ('DC arrangement per OEM design — TBC' if even else f'{cpb} containers across {ppb} PCS: DC split per OEM design — TBC')]
    for i, r in enumerate(rows): s.t(40, 247 + i * 5, r, 1.55)
    notes = ['1. Typical for every block; quantities per block shown.', '2. RMU, MV transformer, PCS and DC equipment per OEM.',
             '3. Ratings marked TBC to be confirmed with the OEM.', '4. Aux supply, earthing and comms per detailed design.']
    panel_text(s, 62, 'NOTES', notes, 1.4, 4.0)
    return s


# ----------------------------------------------------------------------------- exporters
def _esc(t): return str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def to_svg(sh, px_w=2400):
    o = [f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {W:g} {H:g}' width='{px_w}' height='{px_w * H / W:.0f}' style='background:#fff'>"
         "<rect width='420' height='297' fill='#fff'/>"]
    for op in sh.ops:
        k = op[0]
        if k == 'line':
            _, pts, w, c, dash = op; d = f" stroke-dasharray='{dash}'" if dash else ''
            o.append(f"<polyline points='{' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)}' fill='none' stroke='{c}' stroke-width='{w:.3f}'{d}/>")
        elif k == 'rect':
            _, x, y, w, h, sw, c, dash, fill = op; d = f" stroke-dasharray='{dash}'" if dash else ''
            o.append(f"<rect x='{x:.2f}' y='{y:.2f}' width='{w:.2f}' height='{h:.2f}' fill='{fill or 'none'}' stroke='{c}' stroke-width='{sw:.3f}'{d}/>")
        elif k == 'circ':
            _, x, y, r, sw, c, fill = op
            o.append(f"<circle cx='{x:.2f}' cy='{y:.2f}' r='{r:.2f}' fill='{fill or 'none'}' stroke='{c}' stroke-width='{sw:.3f}'/>")
        else:
            _, x, y, t, sz, anc, c, b = op
            o.append(f"<text x='{x:.2f}' y='{y:.2f}' font-size='{sz:.2f}' text-anchor='{anc}' fill='{c}' font-weight='{700 if b else 400}' font-family='Arial,Helvetica,sans-serif'>{_esc(t)}</text>")
    o.append('</svg>')
    return ''.join(o)


def to_pdf(sheets, path):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.patches import Circle, Rectangle
    PT = 72 / 25.4  # points per mm
    with PdfPages(path) as pdf:
        for sh in sheets:
            fig = plt.figure(figsize=(W / 25.4, H / 25.4)); ax = fig.add_axes([0, 0, 1, 1])
            ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis('off')
            for op in sh.ops:
                k = op[0]
                if k == 'line':
                    _, pts, w, c, dash = op
                    ls = (0, tuple(float(v) * PT / max(w * PT, 0.1) for v in dash.split())) if dash else '-'
                    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=c, lw=w * PT, ls=ls, solid_capstyle='butt')
                elif k == 'rect':
                    _, x, y, w, h, sw, c, dash, fill = op
                    ax.add_patch(Rectangle((x, y), w, h, fill=bool(fill), fc=fill or 'none', ec=c, lw=sw * PT,
                                           ls=(0, tuple(float(v) / max(sw, 0.05) for v in dash.split())) if dash else '-'))
                elif k == 'circ':
                    _, x, y, r, sw, c, fill = op
                    ax.add_patch(Circle((x, y), r, fill=bool(fill), fc=fill or 'none', ec=c, lw=sw * PT))
                else:
                    _, x, y, t, sz, anc, c, b = op
                    ax.text(x, y, t, fontsize=sz * PT * 1.05, ha={'start': 'left', 'middle': 'center', 'end': 'right'}[anc], va='baseline',
                            color=c, weight='bold' if b else 'normal', family='DejaVu Sans')
            pdf.savefig(fig); plt.close(fig)
    return path


def to_dxf(sheets, path):
    o = []
    a = lambda c, v: o.extend([str(c), str(v)])
    a(0, 'SECTION'); a(2, 'ENTITIES')
    for n, sh in enumerate(sheets):
        oy = -n * (H + 20)
        Y = lambda y: oy + H - y
        for op in sh.ops:
            k = op[0]
            if k == 'line':
                pts = op[1]
                for p, q in zip(pts, pts[1:]):
                    a(0, 'LINE'); a(8, 'SLD'); a(10, f'{p[0]:.3f}'); a(20, f'{Y(p[1]):.3f}'); a(11, f'{q[0]:.3f}'); a(21, f'{Y(q[1]):.3f}')
            elif k == 'rect':
                _, x, y, w, h = op[:5]
                for p, q in (((x, y), (x + w, y)), ((x + w, y), (x + w, y + h)), ((x + w, y + h), (x, y + h)), ((x, y + h), (x, y))):
                    a(0, 'LINE'); a(8, 'SLD'); a(10, f'{p[0]:.3f}'); a(20, f'{Y(p[1]):.3f}'); a(11, f'{q[0]:.3f}'); a(21, f'{Y(q[1]):.3f}')
            elif k == 'circ':
                a(0, 'CIRCLE'); a(8, 'SLD'); a(10, f'{op[1]:.3f}'); a(20, f'{Y(op[2]):.3f}'); a(40, f'{op[3]:.3f}')
            else:
                _, x, y, t, sz, anc = op[:6]
                a(0, 'TEXT'); a(8, 'TEXT'); a(10, f'{x:.3f}'); a(20, f'{Y(y):.3f}'); a(40, f'{sz * 0.72:.3f}')
                a(1, str(t).encode('ascii', 'replace').decode());
                if anc != 'start':
                    a(72, 1 if anc == 'middle' else 2); a(11, f'{x:.3f}'); a(21, f'{Y(y):.3f}')
    a(0, 'ENDSEC'); a(0, 'EOF')
    open(path, 'w').write('\n'.join(o) + '\n')
    return path


def build(sp, outdir, stem):
    """Write <stem>.pdf (2 sheets), <stem>_Sheet1/2.svg and <stem>.dxf. Returns the paths."""
    import os
    sheets = [sheet1(sp), sheet2(sp)]
    out = {'pdf': to_pdf(sheets, os.path.join(outdir, f'{stem}.pdf')), 'dxf': to_dxf(sheets, os.path.join(outdir, f'{stem}.dxf'))}
    for i, sh in enumerate(sheets, 1):
        p = os.path.join(outdir, f'{stem}_Sheet{i}.svg'); open(p, 'w').write(to_svg(sh)); out[f'svg{i}'] = p
    return out
