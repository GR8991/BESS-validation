"""Design sizing — BOL design and Overbuild (v1).  Augmentation is planned for v2.

BOL design : the required POI energy must be met in Year 0 only (design year fixed at 0).
Overbuild  : the required POI energy must be met in design year N (and every year 0…N).

Replaces the manual loop: start BOL at a value, raise it step by step, and stop at
the first BOL where the net POI energy (after aux and safety margin) in design
year N is >= the required POI energy.
"""
import math

from core.engine import net_poi_year

STEP_CONTAINER = 'container'
STEP_1MWH = '1mwh'
STEP_EXACT = 'exact'


def overbuild(inp, res, design_year, step=STEP_CONTAINER, start_bol=0.0, max_bol=500.0):
    req = float(inp['energy_mwh'])
    r = res.container_mwh
    if r <= 0:
        return {'ok': False, 'message': 'Container rating is zero — select a container first.', 'log': []}
    if res.soh.get(design_year) is None:
        return {'ok': False, 'message': f'No SOH value for year {design_year}.', 'log': []}
    log = []

    def trial(B):
        v, n = net_poi_year(inp, res, B, design_year)
        log.append({'Step': len(log) + 1, 'Containers': n, 'BOL_MWh': B,
                    'Aux_per_cycle_MWh': inp['aux_kwh_per_day'] / 1000 / max(0.001, inp['cycles_per_day']) * n,
                    f'Net_POI_year_{design_year}': v, 'Pass': v is not None and v >= req - 1e-9})
        return v

    if step == STEP_CONTAINER:
        n = max(1, math.floor(start_bol / r + 1e-9))   # start at 1 container → Step = containers
        found = None
        while n * r <= max_bol + 1e-9:
            v = trial(round(n * r, 6))
            if v is not None and v >= req - 1e-9:
                found = round(n * r, 6); break
            n += 1
    elif step == STEP_1MWH:
        B = float(start_bol); found = None
        while B <= max_bol + 1e-9:
            v = trial(B)
            if v is not None and v >= req - 1e-9:
                found = B; break
            B += 1.0
    else:  # exact: whole-container search to fix the container count, then solve the linear equation inside it
        sub = overbuild(inp, res, design_year, STEP_CONTAINER, start_bol, max_bol)
        if not sub['ok']:
            return sub
        log = sub['log']
        n = sub['containers']
        aux = inp['aux_kwh_per_day'] / 1000 / max(0.001, inp['cycles_per_day']) * n
        k = net_poi_year(dict(inp, aux_kwh_per_day=0), res, 1.0, design_year)[0] / inp['safety_margin']  # MWh at POI per MWh BOL
        B = (req / inp['safety_margin'] + aux) / k
        # the exact BOL may fall into the previous container count -> re-check
        while math.ceil(round(B / r, 9)) < n:
            n -= 1; aux = inp['aux_kwh_per_day'] / 1000 / max(0.001, inp['cycles_per_day']) * n
            B = (req / inp['safety_margin'] + aux) / k
        found = B
        trial(B)
    if found is None:
        return {'ok': False, 'message': f'Requirement not met up to {max_bol:g} MWh BOL — check SOH curve, losses or the stop value.',
                'log': log}
    v, n = net_poi_year(inp, res, found, design_year)
    yearly = []
    for y in range(0, design_year + 1):
        vy, _ = net_poi_year(inp, res, found, y)
        yearly.append({'Year': y, 'Net_POI_after_safety': vy, 'Pass': vy is not None and vy >= req - 1e-9})
    return {'ok': True, 'bol': found, 'containers': n, 'net_design_year': v, 'margin': v - req, 'log': log,
            'yearly': yearly, 'all_years_pass': all(x['Pass'] for x in yearly), 'design_year': design_year,
            'step': step, 'iterations': len(log)}


def bol_design(inp, res, step=STEP_CONTAINER, start_bol=0.0, max_bol=500.0):
    """BOL design = the same loop with the design year fixed at Year 0, plus the life profile."""
    out = overbuild(inp, res, 0, step, start_bol, max_bol)
    if out.get('ok'):
        prof = life_profile(inp, res, out['bol'])
        out.update(prof, basis='bol')
    return out


def life_profile(inp, res, bol):
    """Net POI after safety for every project year at a given BOL (information for the BOL design)."""
    req = float(inp['energy_mwh'])
    rows = []
    for y in range(0, int(inp['years']) + 1):
        v, _ = net_poi_year(inp, res, bol, y)
        rows.append({'Year': y, 'Net_POI_after_safety': v, 'Vs_requirement': None if v is None else v - req,
                     'Pass': v is not None and v >= req - 1e-9})
    first = next((x['Year'] for x in rows if not x['Pass']), None)
    last = rows[-1]
    return {'life': rows, 'first_below': first, 'years_meeting': sum(x['Pass'] for x in rows),
            'net_last_year': last['Net_POI_after_safety'], 'shortfall_last_year': last['Vs_requirement']}
