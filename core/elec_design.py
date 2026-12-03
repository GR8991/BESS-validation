"""Preliminary electrical design (BOP) — blocks, MV feeder looping, collector bus and BESS project substation.

Reference only, NOT FOR CONSTRUCTION. Ampacities are typical published values for 35 kV MV-105 (EPR,
133 % insulation) single-conductor cables, three single-core cables directly buried, 90 °C conductor,
20 °C earth, RHO 90 — to be verified by a site-specific thermal study (NEC 310.60 / IEEE 835).
"""
import math

SQ3 = math.sqrt(3)
# typical ampacity (A) — 35 kV, direct buried, one circuit
AMPACITY = {
    'Al': {'1/0 AWG': 175, '4/0 AWG': 255, '350 kcmil': 330, '500 kcmil': 395, '750 kcmil': 485, '1000 kcmil': 550},
    'Cu': {'1/0 AWG': 220, '4/0 AWG': 320, '350 kcmil': 415, '500 kcmil': 495, '750 kcmil': 620, '1000 kcmil': 700},
}
CABLES = list(AMPACITY['Al'])
STD_GSU_MVA = [10, 15, 20, 25, 30, 40, 50, 60, 75, 80, 100, 120, 140, 150, 168, 180, 200, 240, 250, 300]
FEEDER_BREAKER_A = [1200, 2000]
MAIN_BREAKER_A = [1200, 2000, 3000, 4000]
MV_BUS_LIMIT_A = 3000          # above this the MV bus is split and a second GSU is used
LV_OPTIONS = [0.690, 0.480, 0.600, 0.630, 0.800]


def I(mva, kv):
    return mva * 1e6 / (SQ3 * kv * 1e3) if kv else 0.0


def nxt(v, seq):
    return next((x for x in seq if x >= v - 1e-9), seq[-1])


def blocks(n_cont, cont_mwh, pcs_mva, tx_mva, power_mw, pf=0.95, eta_down=1.0, allow_uneven=False):
    """Reverse block calculation from the MV transformer rating.

    PCS per block  = floor(TX MVA ÷ PCS MVA)
    Blocks needed  = ceil(required PCS MVA ÷ block MVA)  (required = POI MW ÷ pf ÷ losses PCS→POI)
    Containers/blk = largest value that still gives at least the blocks needed
    """
    ppb = max(1, int(math.floor(tx_mva / pcs_mva + 1e-9))) if pcs_mva else 1
    block_mva = min(ppb * pcs_mva, tx_mva) if pcs_mva else tx_mva
    s_req = power_mw / max(pf, 1e-6) / max(eta_down, 1e-6)
    n_min = max(1, math.ceil(s_req / block_mva - 1e-9)) if block_mva else 1
    cpb = max(1, n_cont // n_min) if n_cont >= n_min else 1
    while cpb > 1 and math.ceil(n_cont / cpb) < n_min:
        cpb -= 1
    n_blocks = math.ceil(n_cont / cpb)
    extra = n_blocks * cpb - n_cont
    issues = []
    if ppb * pcs_mva > tx_mva + 1e-9:
        issues.append('PCS rating exceeds the MV transformer rating')
    if n_blocks * block_mva < s_req - 1e-9:
        issues.append(f'Installed PCS capacity {n_blocks * block_mva:.1f} MVA is below the {s_req:.1f} MVA needed at the POI')
    if n_cont < n_min:
        issues.append(f'Only {n_cont} containers for {n_min} blocks — a block would have no battery; use a larger transformer or fewer PCS')
    return dict(pcs_per_block=ppb, block_mva=block_mva, s_required=s_req, blocks_min=n_min, cont_per_block=cpb,
                n_blocks=n_blocks, extra=0 if allow_uneven else extra, uneven=allow_uneven and extra > 0,
                n_cont_final=n_cont if allow_uneven else n_blocks * cpb, block_mwh=cpb * cont_mwh,
                n_pcs=n_blocks * ppb, s_total=n_blocks * block_mva, pcs_loading=s_req / (n_blocks * block_mva) if block_mva else None,
                issues=issues)


def feeders(n_blocks, tx_mva, mv_kv, cable='750 kcmil', metal='Al', derate=0.8, amp_override=None):
    amp = amp_override or AMPACITY[metal][cable]
    i_blk = I(tx_mva, mv_kv)
    usable = amp * derate
    bpf = max(1, int(math.floor(usable / i_blk + 1e-9))) if i_blk else n_blocks
    n_f = math.ceil(n_blocks / bpf)
    base, rem = divmod(n_blocks, n_f)                       # balanced loops, e.g. 25 → 4,4,4,4,3,3,3
    loops = [base + 1] * rem + [base] * (n_f - rem)
    i_max = max(loops) * i_blk
    return dict(cable=cable, metal=metal, ampacity=amp, derate=derate, usable=usable, i_block=i_blk, blocks_per_feeder=bpf,
                n_feeders=n_f, loops=loops, i_feeder_max=i_max, loading=i_max / amp, mva_feeder_max=max(loops) * tx_mva,
                breaker_a=nxt(i_max * 1.25, FEEDER_BREAKER_A))


def cable_options(n_blocks, tx_mva, mv_kv, metal='Al', derate=0.8):
    return [feeders(n_blocks, tx_mva, mv_kv, c, metal, derate) for c in CABLES]


def auto_cable(n_blocks, tx_mva, mv_kv, metal='Al', derate=0.8):
    """BOP-engineer choice: the fewest feeders (fewer breakers and trenches); on a tie, the smaller conductor."""
    opts = [o for o in cable_options(n_blocks, tx_mva, mv_kv, metal, derate) if o['i_block'] <= o['usable']]
    if not opts:
        return feeders(n_blocks, tx_mva, mv_kv, CABLES[-1], metal, derate)
    best = min(o['n_feeders'] for o in opts)
    return min((o for o in opts if o['n_feeders'] == best), key=lambda o: CABLES.index(o['cable']))


def substation(power_mw, s_total, mv_kv, hv_kv, pf=0.95, existing=False, n_feeders=1, existing_gsu_mva=None):
    i_bus = I(s_total, mv_kv)
    n_gsu = 1 if i_bus <= MV_BUS_LIMIT_A else math.ceil(i_bus / MV_BUS_LIMIT_A)
    gsu_each = nxt(power_mw / pf * 1.05 / n_gsu, STD_GSU_MVA)
    i_bus_sec = i_bus / n_gsu
    hv_arr = ('Single HV circuit breaker with line disconnect to the POI' if n_gsu == 1 else
              'HV ring bus (3 breakers)' if n_gsu == 2 else 'HV breaker-and-a-half')
    s_export = power_mw / pf
    headroom = None if not (existing and existing_gsu_mva) else float(existing_gsu_mva) - s_export
    return dict(existing=existing, existing_gsu_mva=existing_gsu_mva, s_export=s_export, gsu_headroom=headroom, n_gsu=n_gsu, gsu_mva=gsu_each, gsu_rating=f'{gsu_each * 0.6:.0f}/{gsu_each * 0.8:.0f}/{gsu_each:.0f} MVA ONAN/ONAF/ONAF',
                gsu_kv=f'{hv_kv:g}/{mv_kv:g} kV', mv_bus_a=i_bus, mv_sections=n_gsu, main_breaker_a=nxt(i_bus_sec * 1.25, MAIN_BREAKER_A),
                tie_breaker=n_gsu > 1, hv_arrangement=hv_arr, hv_breaker_a=nxt(I(gsu_each * n_gsu, hv_kv) * 1.25, [1200, 2000, 3000]),
                feeders_per_section=math.ceil(n_feeders / n_gsu),
                protection={
                    'MV feeder breaker (52-F)': '50/51, 50N/51N, 27/59, 81O/U (feeder relay), CT 600:5',
                    'MV main breaker (52-M)': '50/51, 51N, 87B bus differential' + (' (per bus section)' if n_gsu > 1 else ''),
                    'GSU': '87T, 63 sudden pressure, 26/49 thermal, 51G neutral, 50/51 backup',
                    'HV breaker (52-H)': '21/67 line, 50BF breaker failure, 25 sync check, 27/59, 81O/U, revenue metering at POI'})


def design(inp, n_cont, cont_mwh, pcs_mva, tx_mva, mv_kv=34.5, lv_kv=0.69, hv_kv=None, pf=0.95, cable=None, metal='Al',
           derate=0.8, existing=False, allow_uneven=False, existing_gsu_mva=None):
    hv_kv = hv_kv or float(inp.get('poi_kv') or 0)
    eta_down = (inp.get('eff_lv_cable', 1) * inp.get('eff_mv_tx', 1) * inp.get('eff_mv_cable', 1) * inp.get('eff_mv_busbar', 1)
                * inp.get('eff_hv_tx', 1) * inp.get('eff_hv_line', 1))
    B = blocks(n_cont, cont_mwh, pcs_mva, tx_mva, float(inp['power_mw']), pf, eta_down, allow_uneven)
    F = feeders(B['n_blocks'], tx_mva, mv_kv, cable, metal, derate) if cable else auto_cable(B['n_blocks'], tx_mva, mv_kv, metal, derate)
    F['auto'] = not cable
    S = substation(float(inp['power_mw']), B['s_total'], mv_kv, hv_kv, pf, existing, F['n_feeders'], existing_gsu_mva)
    return dict(blocks=B, feeders=F, substation=S, options=cable_options(B['n_blocks'], tx_mva, mv_kv, metal, derate),
                n_cont_in=n_cont, mv_kv=mv_kv, lv_kv=lv_kv, hv_kv=hv_kv, tx_mva=tx_mva, pcs_mva=pcs_mva, cont_mwh=cont_mwh, pf=pf, eta_down=eta_down)
