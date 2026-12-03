"""Figures for report v2: reuse the SunStripe SOH / energy / flow / cover charts (through a small shim) and draw the
system-architecture figure from the electrical design."""
import os

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle

import figures as F1

RED, DRED, GREY, TXT, BLUE = '#FF0000', '#B00000', '#6E6466', '#231A1B', '#2459A9'


class Shim:
    """Looks like calc.Config for figures.fig_soh / fig_energy / fig_flow / fig_cover."""
    def __init__(self, sp):
        sm = {int(r['Year']): r for r in sp['summary']}
        self.rows = []
        for r in sp['birdseye']:
            y = int(r['Year'])
            st = [float(r[k]) for k in ('After_DC_RTE', 'After_DC_Cable', 'After_PCS', 'After_TR', 'After_AC', 'After_GSU', 'After_HVLine')]
            self.rows.append(dict(year=y, soh=float(sm[y]['Vendor_SOH']) * 100, rte=None, stages=st, aux=float(r['AUX_per_cycle_MWh']),
                                  net=float(r['Net_POI_per_cycle']), netm=float(r['Net_POI_after_safety'])))
        self.bol, self.eol = self.rows[0], self.rows[-1]
        self.poi_mwh = float(sp['project']['energy_mwh'])
        ic = sp['interconnection']; t = (ic.get('plant_type') or ic.get('facility_type') or '').lower()
        self.P = {'existing_plant': 'wind' if 'wind' in t else ('solar' if 'solar' in t or 'pv' in t else 'none')}


def fig_arch(sp, out):
    D = sp['design']; B, F, S = D['blocks'], D['feeders'], D['substation']; ic = sp['interconnection']
    fig = plt.figure(figsize=(14.9, 8.6), dpi=100); F1._band(fig, 'SYSTEM ARCHITECTURE')
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.86]); ax.set_xlim(0, 150); ax.set_ylim(86, 0); ax.axis('off')
    box = lambda x, y, w, h, lines, kind='red', fs=11.5: F1._dbox(ax, x, y, w, h, lines, kind, fs)
    arrow = lambda x1, y1, x2, y2: ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle='-|>', mutation_scale=16, color=GREY, lw=2.2))
    hv = f"{D['hv_kv']:g} kV"; mv = f"{D['mv_kv']:g} kV"
    ex = ic['mode'] == 'existing'
    box(55, 2, 40, 7, [f'POINT OF INTERCONNECTION · {hv}'], 'dark', 12)
    if ex:
        box(45, 13, 60, 10, ['EXISTING GSU' + (f" {S['existing_gsu_mva']:g} MVA" if S.get('existing_gsu_mva') else ''), f"{ic['plant_name']} substation"], 'ghost', 11.5)
    else:
        hvs = 'single HV breaker' if S['n_gsu'] == 1 else S['hv_arrangement'].split(' (')[0]
        box(45, 13, 60, 10, ["BESS PROJECT SUBSTATION", f"{S['n_gsu']} × GSU {S['gsu_mva']:g} MVA · {hvs}"], 'red', 11.5)
    if ic['mode'] == 'colocated':
        box(112, 13, 34, 10, [f"{ic['facility_name']}", '(co-located, shared POI)'], 'ghost', 10)
        arrow(112, 18, 95, 6)
    arrow(75, 13, 75, 9); arrow(75, 30, 75, 23)
    ax.add_patch(Rectangle((8, 30), 134, 2.2, color=TXT))
    ax.text(10, 28.6, f"{mv} MV COLLECTOR BUS" + (' (existing)' if ex else ''), fontsize=11, weight='bold', color=TXT)
    loops = F['loops']; nf = len(loops); show = min(nf, 8)
    xs = [14 + i * (122 / max(show - 1, 1)) for i in range(show)] if show > 1 else [75]
    for i, x in enumerate(xs):
        last = (i == show - 1 and nf > show)
        k = loops[-1] if last else loops[i]
        ax.plot([x, x], [32.2, 38], color=TXT, lw=2)
        ax.add_patch(Rectangle((x - 1.3, 34), 2.6, 2.6, fc='white', ec=TXT, lw=1.6))
        ax.text(x, 41, f"F{nf if last else i + 1}", ha='center', fontsize=10.5, weight='bold', color=BLUE)
        n_draw = min(k, 6)
        for j in range(n_draw):
            y = 44 + j * 6.3
            ax.add_patch(Rectangle((x - 5, y), 10, 5, fc='#FFE8E6', ec=RED, lw=1.4))
            ax.text(x, y + 3.3, 'BLK', ha='center', fontsize=8.5, weight='bold', color=TXT)
            if j: ax.plot([x, x], [y - 1.3, y], color=TXT, lw=1.4)
        ax.text(x, 44 + n_draw * 6.3 + 2.5, f"{k} blocks", ha='center', fontsize=9.5, color=GREY)
        if last:
            ax.text((xs[-2] + x) / 2, 50, '…', fontsize=22, ha='center', color=GREY)
    ax.text(75, 84, f"{nf} feeders · {F['cable']} {F['metal']} · loop-in / loop-out · {B['n_blocks']} blocks — 1 block = 1 × {D['tx_mva']:g} MVA TX + "
                    f"{B['pcs_per_block']} × {D['pcs_mva'] * 1000:,.0f} kVA PCS + {B['cont_per_block']} × {D['cont_mwh']:g} MWh containers = {B['block_mwh']:.2f} MWh",
            ha='center', fontsize=10.5, color=TXT)
    fig.savefig(out, dpi=100); plt.close(fig)


def make_all(sp, outdir, font_dir):
    F1.setup_fonts(font_dir)
    c = Shim(sp)
    f = {k: os.path.join(outdir, f'{k}.png') for k in ('arch', 'soh', 'energy', 'flow', 'cover')}
    fig_arch(sp, f['arch']); F1.fig_soh(c, f['soh']); F1.fig_energy(c, f['energy']); F1.fig_flow(c, f['flow']); F1.fig_cover(c, f['cover'])
    return f
