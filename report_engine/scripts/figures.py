"""SunStripe-styled figures (architecture, energy path, SOH, energy capacity, energy flow, cover art)."""
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle, Polygon, FancyArrowPatch, Circle, Wedge
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

BAND = '#F92B00'; RED = '#FF0000'; DRED = '#B00000'; GREYA = '#6E6466'; TXT = '#231A1B'
SOHLINE = '#8B1E26'; SOHFILL = '#F0D0D1'; BLUE = '#1F6FB8'; GREEN = '#8BC34A'; BG = '#EBEBEB'
DIAG = 'DejaVu Sans'


def setup_fonts(font_dir):
    fam = 'DejaVu Sans'
    for f in sorted(os.listdir(font_dir)) if font_dir and os.path.isdir(font_dir) else []:
        if f.lower().startswith('helveticaneue') and f.endswith('.ttf'):
            fm.fontManager.addfont(os.path.join(font_dir, f))
            if f.endswith('Regular.ttf'): fam = fm.FontProperties(fname=os.path.join(font_dir, f)).get_name()
    plt.rcParams.update({'font.family': [fam, 'DejaVu Sans'], 'font.size': 11})


def _band(fig, title):
    ax = fig.add_axes([0, 0.915, 1, 0.085]); ax.axis('off')
    ax.add_patch(Rectangle((0, 0), 1, 1, color=BAND, transform=ax.transAxes))
    ax.text(0.5, 0.5, title, ha='center', va='center', color='white', fontsize=17, weight='bold', transform=ax.transAxes)


def _axes(ax):
    for s in ('top', 'right'): ax.spines[s].set_visible(False)
    for s in ('left', 'bottom'): ax.spines[s].set_color('#888888')
    ax.tick_params(colors='#666666', labelsize=10.5)


def fig_soh(c, out):
    yrs = [r['year'] for r in c.rows]; soh = [r['soh'] for r in c.rows]
    lo = max(0, (min(soh) // 5) * 5 - 10)
    fig = plt.figure(figsize=(14.9, 7.45), dpi=100); _band(fig, 'BATTERY STATE-OF-HEALTH (SOH) DEGRADATION')
    ax = fig.add_axes([0.065, 0.12, 0.9, 0.76])
    ax.fill_between(yrs, lo, soh, color=SOHFILL)
    ax.plot(yrs, soh, color=SOHLINE, lw=2.6, marker='o', ms=8, mfc='white', mec=SOHLINE, mew=1.8, zorder=5)
    ax.axhline(soh[-1], color=SOHLINE, ls='--', lw=1.4)
    ax.set_xlim(yrs[0], yrs[-1]); ax.set_ylim(lo, 101.5); ax.set_xticks(yrs); ax.set_yticks(np.arange(lo, 101, 5))
    ax.grid(axis='y', color='#E3E3E3'); ax.set_axisbelow(True); _axes(ax)
    ax.set_xlabel('Project Year', fontsize=12.5, weight='bold'); ax.set_ylabel('State of Health — SOH (%)', fontsize=12.5, weight='bold')
    kw = dict(fontsize=11.5, weight='bold', color='#5A1218', bbox=dict(boxstyle='round,pad=0.35', fc='white', ec=SOHLINE, lw=1.2))
    span = yrs[-1] - yrs[0]
    ax.text(yrs[0] + 0.02 * span, 100 - 0.06 * (101.5 - lo), f'BOL — Year {yrs[0]}: {soh[0]:.2f}%', **kw)
    ax.text(yrs[-1] - 0.22 * span, soh[-1] - 0.07 * (101.5 - lo), f'EOL — Year {yrs[-1]}: {soh[-1]:.2f}%', **kw)
    fig.savefig(out, dpi=100); plt.close(fig)


def fig_energy(c, out):
    yrs = np.array([r['year'] for r in c.rows]); m = [r['netm'] for r in c.rows]; a = [r['net'] for r in c.rows]
    top = max(a) * 1.08; step = max(1, round(top / 11))
    fig = plt.figure(figsize=(14.9, 9.25), dpi=100); _band(fig, 'ENERGY CAPACITY')
    ax = fig.add_axes([0.075, 0.1, 0.895, 0.74]); ax.set_facecolor(BG)
    ax.bar(yrs, m, width=0.32 * max(1, len(yrs) / 21) ** 0, color=BLUE, zorder=3, label='Usable Energy at POI with safety margin (MWh)')
    ax.plot(yrs, [c.poi_mwh] * len(yrs), color=RED, lw=2.2, marker='o', ms=7, zorder=4, label=f'POI requirement ({c.poi_mwh:g} MWh)')
    ax.plot(yrs, a, color=GREEN, lw=2.4, marker='o', ms=8, mfc=GREEN, mec='#6E9E35', zorder=5, label='Energy at POI (MWh)')
    for y, v in ((yrs[0], m[0]), (yrs[-1], m[-1])):
        ax.text(y, v + top * 0.05, f'{v:.2f}', ha='center', fontsize=10.5, weight='bold', color=BLUE)
    ax.set_ylim(0, top); ax.set_yticks(np.arange(0, top, step)); ax.set_xticks(yrs); ax.set_xlim(yrs[0] - 0.6, yrs[-1] + 0.6)
    ax.grid(axis='y', color='white', lw=1.2); ax.set_axisbelow(True); _axes(ax)
    ax.set_xlabel('Years', fontsize=12.5, weight='bold'); ax.set_ylabel('Energy (MWh)', fontsize=12.5, weight='bold')
    h, l = ax.get_legend_handles_labels(); order = [2, 0, 1]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc='upper center', bbox_to_anchor=(0.5, 0.905), ncol=3, frameon=False, fontsize=11.5)
    fig.savefig(out, dpi=100); plt.close(fig)


def fig_flow(c, out):
    stages = ['Battery Energy', 'At DC Cable Output', 'At Inverter Output', 'At MV Transformer', 'At AC Cable', 'At GSU', 'At HV Line', 'Net POI', 'Net POI After Safety']
    lname = [None, 'DC Cable Losses', 'Inverter / PCS Losses', 'MV Transformer Losses', 'AC Cable Losses', 'GSU Losses', 'HV Line Losses', 'Auxiliary Load', 'Safety-Margin Reserve']
    cols = ['#7B1C23', '#A5474E', '#D27A35', '#1B7B7B', '#4FAF84', '#5B9BD5', '#8FD48F', '#F3D5A8', '#3A7A57']
    vals = lambda r: [round(v, 2) for v in r['stages']] + [round(r['net'], 2), round(r['netm'], 2)]

    def column(ax, x0, v, title):
        w, h, d = 2.4, 1.55, 0.3
        ax.text(x0 + w / 2, 0.55, title, ha='center', va='center', fontsize=15, weight='bold', color='#521218', family=DIAG)
        for i, val in enumerate(v):
            top = 1.0 + i * (h + 0.06)
            pts = [(x0, top), (x0 + w / 2, top + (d if i else 0)), (x0 + w, top), (x0 + w, top + h), (x0 + w / 2, top + h + d), (x0, top + h)]
            if i == len(v) - 1: pts = [(x0, top), (x0 + w / 2, top + d), (x0 + w, top), (x0 + w, top + h + d * 0.6), (x0, top + h + d * 0.6)]
            ax.add_patch(Polygon(pts, closed=True, fc=cols[i], ec='white', lw=2.5))
            tc = '#222222' if i in (6, 7) else 'white'
            ax.text(x0 + w / 2, top + h / 2 + 0.12, stages[i], ha='center', va='center', fontsize=11.3, weight='bold', color=tc, family=DIAG)
            ax.text(x0 + w / 2, top + h / 2 + 0.45, f'{val:.2f} MWh', ha='center', va='center', fontsize=10.8, color=tc, family=DIAG)
            if i:
                loss = v[i - 1] - val; pct = '' if i == 7 else f' ({loss / v[i - 1] * 100:.2f}%)'
                ax.text(x0 - 0.12, top + 0.18, lname[i], ha='right', va='center', fontsize=10, weight='bold', color='#333333', family=DIAG)
                ax.text(x0 - 0.12, top + 0.45, f'−{loss:.2f} MWh{pct}', ha='right', va='center', fontsize=9.5, color='#555555', family=DIAG)
                ax.plot([x0 - 0.1, x0], [top + 0.3, top + 0.3], color='#999999', lw=0.8)

    fig, ax = plt.subplots(figsize=(13.6, 15.4), dpi=100)
    ax.set_xlim(0, 13.6); ax.set_ylim(16.3, 0); ax.axis('off')
    ax.text(6.8, 0.05, 'Energy Flow Diagram — One-Way Discharge', ha='center', va='top', fontsize=19, weight='bold', color='#1E1E1E', family=DIAG)
    column(ax, 3.2, vals(c.bol), f'Year {c.bol["year"]}'); column(ax, 10.0, vals(c.eol), f'Year {c.eol["year"]}')
    fig.subplots_adjust(0.01, 0.01, 0.99, 0.99); fig.savefig(out, dpi=100); plt.close(fig)


def _dbox(ax, x, y, w, h, lines, kind='red', fs=13):
    fc, ec, tc = {'red': (RED, '#C00000', 'white'), 'dark': (DRED, '#8A0000', 'white'), 'pale': ('#FFE8E6', RED, TXT),
                  'white': ('white', RED, TXT), 'ghost': ('white', '#BFBFBF', GREYA), 'frame': ('#FFF7F6', RED, RED)}[kind]
    ax.add_patch(Rectangle((x, y), w, h, fc=fc, ec=ec, lw=2.2, zorder=2))
    if lines:
        ax.text(x + w / 2, y + h / 2, '\n'.join(lines), ha='center', va='center', color=tc, fontsize=fs, weight='bold', family=DIAG, linespacing=1.35, zorder=3)


def _arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=22, color=GREYA, lw=3, zorder=1))


def fig_architecture(c, out):
    b = c.bat; kv = f'{c.kv:g} kV'
    fig, ax = plt.subplots(figsize=(18.85, 9.6), dpi=100); ax.set_xlim(0, 18.85); ax.set_ylim(9.6, 0); ax.axis('off')
    ax.add_patch(Rectangle((0, 0), 18.85, 0.95, color=BAND, zorder=0))
    conv = 'INTEGRATED INVERTERS' if c.arch == 'ac_block' else c.pcs['short_name'].upper()
    ax.text(9.43, 0.48, f'SYSTEM ARCHITECTURE — {c.n_blocks} BESS BLOCKS × ({c.upb} {b["short_name"].upper()} + {"MV TX" if c.arch == "ac_block" else str(c.ppb) + " " + conv})',
            ha='center', va='center', color='white', fontsize=18, weight='bold', family=DIAG)
    ax.text(5.2, 1.65, '1 × BESS BLOCK', ha='center', va='center', fontsize=17, weight='bold', color=RED, family=DIAG)
    _dbox(ax, 0.9, 2.2, 8.6, 6.9, None, 'frame')
    nshow = min(c.upb, 3)
    bw = 7.2 / nshow - 0.4
    xs = [1.6 + i * (bw + 0.4) for i in range(nshow)]
    for i, x in enumerate(xs):
        lab = f'{b["short_name"].upper()}' if not (c.upb > 3 and i == 1) else '· · ·'
        sub = f'{c.e_unit:,.0f} kWh' if not (c.upb > 3 and i == 1) else f'{c.upb} units'
        _dbox(ax, x, 2.7, bw, 1.45, [lab, sub], 'red', 11.5)
        ax.plot([x + bw / 2, x + bw / 2, 5.2], [4.15, 4.75, 4.75], color=GREYA, lw=3, zorder=3)
    ax.plot([5.2, 5.2], [4.75, 5.15], color=GREYA, lw=3, zorder=3)
    if c.arch == 'ac_block':
        _dbox(ax, 3.0, 5.15, 4.4, 1.0, ['LV AC COLLECTION'], 'white', 12.5)
        tx = c.mvtx['short_name'].upper() if c.mvtx else 'MV TRANSFORMER (TBC)'
        lines = [tx, f'{c.mvtx["kva_40"]:,} kVA · LV / {kv}' if c.mvtx else f'LV / {kv}', '+ MV switchgear / RMU']
    else:
        _dbox(ax, 3.0, 5.15, 4.4, 1.0, ['BIC · DC COLLECTION'], 'white', 12.5)
        lines = [f'{c.pcs["vendor"].upper()} {c.pcs["short_name"].upper()}', f'{c.ppb} × {c.pcs["kva_40"]:,} kVA PCS @ 40 °C',
                 f'+ {kv} MV Transformer + RMU' if c.arch == 'mv_skid' else f'+ separate {kv} MV transformer']
    ax.plot([5.2, 5.2], [6.15, 6.6], color=GREYA, lw=3, zorder=3)
    _dbox(ax, 1.6, 6.6, 7.2, 1.9, lines, 'pale', 12.5)
    ax.text(10.65, 4.35, f'× {c.n_blocks}', ha='center', fontsize=26, weight='bold', color=RED, family=DIAG)
    _arrow(ax, 10.0, 5.0, 11.4, 5.0)
    _dbox(ax, 12.3, 1.5, 5.9, 1.75, ['PLANT TOTAL', f'{c.n_units} × {b["short_name"]} · {c.e_total:,.2f} MWh', f'{c.s_total:,.1f} MVA installed AC'], 'red', 13)
    _arrow(ax, 15.25, 3.25, 15.25, 3.95)
    _dbox(ax, 12.3, 3.95, 5.9, 1.55, [f'{c.n_feeders} × {kv} FEEDER{"S" if c.n_feeders > 1 else ""} · LOOP-IN / LOOP-OUT', 'normally open at last block'], 'pale', 12)
    _arrow(ax, 15.25, 5.5, 15.25, 6.2)
    ex = c.P.get('existing_plant_name') or ''
    l1 = f'EXISTING {kv} COLLECTOR BUS' if str(c.P.get('existing_plant')).lower() != 'none' else f'{kv} COLLECTOR BUS'
    _dbox(ax, 12.3, 6.2, 5.9, 1.4, [l1, f'→ GSU → {c.poi_kv:g} kV POI'], 'white', 12.5)
    _arrow(ax, 15.25, 7.6, 15.25, 8.1)
    _dbox(ax, 12.3, 8.1, 5.9, 1.3, [f'{c.poi_mw:g} MW / {c.poi_mwh:g} MWh', 'at POINT OF INTERCONNECTION'], 'dark', 13.5)
    _dbox(ax, 9.75, 7.15, 2.1, 1.5, ['PPC / EMS', f'{c.poi_mw:g} MW limit'], 'ghost', 11)
    ax.plot([11.85, 12.3], [7.9, 8.6], color='#BFBFBF', lw=2, ls='--')
    fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100); plt.close(fig)


def fig_path(c, out):
    e = c.eff; b = c.bat; kv = f'{c.kv:g} kV'
    fig, ax = plt.subplots(figsize=(19.0, 11.85), dpi=100); ax.set_xlim(0, 19.0); ax.set_ylim(11.6, -0.25); ax.axis('off')
    ax.add_patch(Rectangle((0, -0.25), 19.0, 0.95, color=BAND, zorder=0))
    ax.text(9.5, 0.22, f'{c.P["project_name"].upper()} — SINGLE-LINE ENERGY PATH', ha='center', va='center', color='white', fontsize=19, weight='bold', family=DIAG)
    if c.arch == 'ac_block':
        conv = [f'{b["short_name"].upper()} INTEGRATED INVERTERS ({c.n_units} units)', f'DC/AC conversion  ·  η = {e["eff_pcs"] * 100:.1f}%']
        dcl = ['DC CABLING (INSIDE BATTERY UNITS)', f'DC side  ·  η = {e["eff_dc_cable"] * 100:.1f}%']
        txl = [f'{(c.mvtx["short_name"].upper() if c.mvtx else "MV TRANSFORMERS")} ({c.n_blocks})', f'LV → {kv}  ·  η = {e["eff_mvtx"] * 100:.1f}%']
    else:
        conv = [f'{c.pcs["short_name"].upper()} ({c.n_pcs} × {c.pcs["kva_40"]:,} kVA @ 40 °C)', f'DC/AC conversion  ·  η = {e["eff_pcs"] * 100:.1f}%']
        dcl = [f'DC CABLES & BIC ({c.n_blocks} × DC COLLECTION)', f'DC side  ·  η = {e["eff_dc_cable"] * 100:.1f}%']
        txn = f'{c.pcs["short_name"].upper()} MV TRANSFORMERS ({c.n_blocks})' if c.arch == 'mv_skid' else f'{(c.mvtx["short_name"].upper() if c.mvtx else "MV TRANSFORMERS")} ({c.n_blocks})'
        txl = [txn, f'LV → {kv}  ·  η = {e["eff_mvtx"] * 100:.1f}%']
    rows = [([f'{c.n_units} × {b["vendor"].upper()} {b["model"].upper()}  ·  {b["chemistry"]}', f'{c.e_unit:,.0f} kWh per unit  ·  {c.e_total:,.2f} MWh installed'], 'red', 9.4),
            (dcl, 'pale', 6.6), (conv, 'white', 7.4), (txl, 'pale', 6.6),
            ([f'{kv} BESS FEEDER{"S" if c.n_feeders > 1 else ""} · LOOP-IN / LOOP-OUT', f'{c.n_feeders} feeder(s)  ·  η = {e["eff_mv_cable"] * 100:.1f}%'], 'white', 6.6),
            ([('EXISTING ' if str(c.P.get('existing_plant')).lower() != 'none' else '') + 'COLLECTOR BUS, GSU & HV LINE', f'{kv} → {c.poi_kv:g} kV  ·  η = {e["eff_gsu"] * 100:.1f}% / {e["eff_hv_line"] * 100:.1f}%'], 'pale', 7.0),
            (['POINT OF INTERCONNECTION', f'{c.poi_kv:g} kV  ·  {c.poi_mw:g} MW  ·  PF {c.pf:g}'], 'dark', 5.6)]
    y = 1.05
    for i, (lines, kind, w) in enumerate(rows):
        h = 1.12
        _dbox(ax, 9.5 - w / 2, y, w, h, lines, kind, 13.2)
        if i < len(rows) - 1: _arrow(ax, 9.5, y + h, 9.5, y + h + 0.42)
        if i == 1: ya = y
        if i == 2: yi = y
        y += h + 0.42
    _dbox(ax, 14.9, yi + 0.12, 3.7, 0.9, ['PPC / EMS', f'POI limit {c.poi_mw:g} MW'], 'ghost', 12)
    ax.plot([13.2, 14.9], [yi + 0.56, yi + 0.56], color='#BFBFBF', lw=2, ls='--')
    _dbox(ax, 0.6, ya + 1.0, 3.7, 0.9, ['AUXILIARY LOAD', 'per Table 2 / Table 8'], 'ghost', 12)
    ax.plot([4.3, 6.2], [ya + 1.45, ya + 0.85], color='#BFBFBF', lw=2, ls='--')
    fig.subplots_adjust(0, 0, 1, 1); fig.savefig(out, dpi=100); plt.close(fig)


def fig_cover(c, out):
    DG = '#3A3A3A'; MG = '#8C8C8C'; LG = '#D9D9D9'
    fig = plt.figure(figsize=(16, 7.2), dpi=150); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 160); ax.set_ylim(0, 72); ax.axis('off')
    ax.imshow(np.linspace(0, 1, 256).reshape(-1, 1), extent=[0, 160, 14, 72], cmap=LinearSegmentedColormap.from_list('s', ['#FFFFFF', '#FDEDEB']), aspect='auto', origin='lower', zorder=0)
    for r, a in ((24, 0.07), (18, 0.10), (12, 0.13)): ax.add_patch(Wedge((134, 40), r, 0, 180, width=1.6, color=BAND, alpha=a, zorder=1))
    ax.add_patch(Circle((134, 40), 6.5, color=BAND, alpha=0.16, zorder=1))
    x = np.linspace(0, 160, 400); ax.fill_between(x, 14, 22 + 3 * np.sin(x / 14) + 2 * np.sin(x / 5.5), color='#F3E1DF', zorder=1)
    plant = str(c.P.get('existing_plant', '')).lower()
    if plant == 'wind':
        def wtg(x0, h, s, col):
            ax.add_patch(Polygon([(x0 - 0.9 * s, 14), (x0 + 0.9 * s, 14), (x0 + 0.35 * s, 14 + h), (x0 - 0.35 * s, 14 + h)], color=col, zorder=2))
            hub = (x0, 14 + h)
            for ang in (90, 210, 330):
                a = np.radians(ang + 12); L = h * 0.55; tip = (hub[0] + L * np.cos(a), hub[1] + L * np.sin(a)); n = np.array([-np.sin(a), np.cos(a)]) * 0.9 * s
                ax.add_patch(Polygon([hub, (hub[0] + n[0] + 0.3 * L * np.cos(a), hub[1] + n[1] + 0.3 * L * np.sin(a)), tip], color=col, zorder=3))
            ax.add_patch(Circle(hub, 0.9 * s, color=col, zorder=4))
        wtg(18, 34, 1.0, '#A6A6A6'); wtg(40, 28, 0.85, '#BFBFBF'); wtg(62, 24, 0.75, '#CFCFCF')
    elif plant == 'solar':
        for row in range(3):
            for k in range(6):
                x0 = 4 + k * 8.5 + row * 2; y0 = 15 + row * 4
                ax.add_patch(Polygon([(x0, y0), (x0 + 7, y0), (x0 + 8.5, y0 + 3), (x0 + 1.5, y0 + 3)], fc='#5A6B7D', ec='white', lw=0.8, zorder=2 + row))
    ax.add_patch(Rectangle((0, 0), 160, 14, color='#F2F2F2', zorder=2)); ax.add_patch(Rectangle((0, 13.4), 160, 0.6, color=LG, zorder=3))
    ax.add_patch(Polygon([(50, 3), (149, 3), (146, 13.4), (54, 13.4)], color='#E6E6E6', zorder=3))

    def cont(x, y, w=13.8, h=8.5):
        ax.add_patch(Rectangle((x + 0.6, y - 0.6), w, h, fc='#CFCFCF', ec='none', zorder=4))
        ax.add_patch(Rectangle((x, y), w, h, fc='white', ec=DG, lw=1.6, zorder=5)); ax.add_patch(Rectangle((x, y + h - 1.3), w, 1.3, fc=RED, ec=DG, lw=1.2, zorder=6))
        for k in range(4): ax.add_patch(Rectangle((x + 1.0 + k * 3.15, y + 1.2), 2.5, 4.8, fc='#EFEFEF', ec=MG, lw=0.8, zorder=6))
        ax.add_patch(Rectangle((x + w - 3.4, y + h), 2.6, 0.9, fc=MG, ec=DG, lw=0.8, zorder=6))

    def pcs(x, y):
        ax.add_patch(Rectangle((x + 0.6, y - 0.6), 14, 6.5, fc='#CFCFCF', ec='none', zorder=4))
        ax.add_patch(Rectangle((x, y), 9.5, 6.5, fc=DG, ec=DG, lw=1.2, zorder=5)); ax.add_patch(Rectangle((x + 0.8, y + 4.3), 7.9, 1.2, fc=RED, zorder=6))
        for k in range(3): ax.add_patch(Rectangle((x + 1 + k * 2.7, y + 1), 2.0, 2.6, fc='#5A5A5A', ec='#2A2A2A', lw=0.6, zorder=6))
        ax.add_patch(Rectangle((x + 9.5, y), 4.5, 5.2, fc='#BFBFBF', ec=DG, lw=1.2, zorder=5))
        for k in range(4): ax.plot([x + 10.2 + k * 1.0] * 2, [y + 0.6, y + 4.6], color=MG, lw=1, zorder=6)
    xx = 55
    for item in ('c', 'c', 'p', 'c', 'c', 'p'):
        if item == 'c': cont(xx, 5.5); xx += 15.0
        else: pcs(xx, 5.5); xx += 15.2
    ax.plot([xx - 1.5, xx + 1.5, xx + 1.5], [8, 8, 14], color=DG, lw=1.4, zorder=4)
    g = 150
    ax.plot([g, g], [14, 30], color=DG, lw=2, zorder=4); ax.plot([g + 8, g + 8], [14, 30], color=DG, lw=2, zorder=4)
    ax.plot([g - 1, g + 9], [30, 30], color=DG, lw=2.2, zorder=4); ax.plot([g - 1, g + 9], [26, 26], color=DG, lw=1.4, zorder=4)
    for k in (1.5, 4, 6.5): ax.plot([g + k] * 2, [30, 28.6], color=RED, lw=2, zorder=5)
    ax.add_patch(Rectangle((0, 0), 160, 0.9, color=RED, zorder=9))
    fig.savefig(out, dpi=150); plt.close(fig)


def make_all(c, outdir, font_dir):
    setup_fonts(font_dir)
    f = {k: os.path.join(outdir, f'{k}.png') for k in ('fig1', 'fig2', 'fig3', 'fig4', 'fig5', 'cover')}
    fig_architecture(c, f['fig1']); fig_path(c, f['fig2']); fig_soh(c, f['fig3']); fig_energy(c, f['fig4']); fig_flow(c, f['fig5']); fig_cover(c, f['cover'])
    return f
