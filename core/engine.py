"""Calculation engine — a line-by-line copy of the validation workbook formulas.

Sheet / cell references are kept in the comments so every number can be traced
back to the Excel workbook.  Aux_site estimation and Augmentation are not part
of this version.
"""
import math
from dataclasses import dataclass, field

import pandas as pd

from core import data as lib

MAX_YEAR_EXCEL = 25  # Input!O7:O32 holds years 0..25


# ---------------------------------------------------------------- resolved inputs
@dataclass
class Resolved:
    inp: dict
    container_name: str
    container_mwh: float
    pcs_name: str
    pcs_mva: float
    soh: dict                      # {year: soh p.u.}
    soh_label: str
    issues: list = field(default_factory=list)


def resolve(inp, curves=None, conts=None, pcss=None):
    """Turn the Input-page selections into numbers (VLOOKUPs + SOH curve lookup)."""
    issues = []
    conts = lib.containers() if conts is None else conts
    pcss = lib.pcs() if pcss is None else pcss
    # container  (Input!K8 = VLOOKUP(J8, Data_collection!B6:C46))
    if inp.get('container_source') == 'custom':
        cname = inp.get('container_custom_name') or 'Custom container'
        cmwh = _f(inp.get('container_custom_mwh'))
    else:
        cname = inp.get('container_model')
        row = conts[conts['model'] == cname]
        cmwh = float(row.iloc[0]['mwh']) if len(row) else None
        if not len(row):
            issues.append(f'Container “{cname}” not found in the library')
    # PCS  (Input!K14 = VLOOKUP(J14, Data_collection!F6:G41))
    if inp.get('pcs_source') == 'custom':
        pname = inp.get('pcs_custom_name') or 'Custom PCS'
        pmva = _f(inp.get('pcs_custom_mva'))
    else:
        pname = inp.get('pcs_model')
        row = pcss[pcss['model'] == pname]
        pmva = float(row.iloc[0]['mva']) if len(row) else None
        if not len(row):
            issues.append(f'PCS “{pname}” not found in the library')
    # SOH curve  (Input!O7:O32)
    if inp.get('soh_source') == 'custom':
        soh = {int(k): _f(v) for k, v in (inp.get('soh_custom') or {}).items() if _f(v) is not None}
        label = 'Custom curve'
    else:
        soh, cid = lib.lookup_curve(inp['cycles_per_day'], inp.get('soh_c_rate'), inp.get('soh_vendor'), curves)
        label = f'{inp.get("soh_vendor")} · {inp["cycles_per_day"]:g} cyc/d · C-rate {inp.get("soh_c_rate")}'
        if cid is None:
            issues.append('No library SOH curve for the selected cycles per day / C-rate / vendor')
    if cmwh is None or cmwh <= 0:
        issues.append('Container rating (MWh) is missing')
    if pmva is None or pmva <= 0:
        issues.append('PCS rating (MVA) is missing')
    return Resolved(inp, cname, cmwh or 0.0, pname, pmva or 0.0, soh, label, issues)


def _f(v):
    try:
        return None if v is None or v == '' else float(v)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- derived input cells
def derived(inp, container_mwh):
    d = {}
    d['hours'] = inp['energy_mwh'] / inp['power_mw'] if inp['power_mw'] else 0.0          # Input!D13 = D11/D10
    d['c_rate'] = inp['power_mw'] / inp['energy_mwh'] if inp['energy_mwh'] else 0.0       # Input!D14 = D10/D11
    d['eff_ac_cable'] = inp['eff_lv_cable'] * inp['eff_mv_cable']                          # Input!D23 = D21*D22
    d['eff_gsu'] = inp['eff_mv_busbar'] * inp['eff_hv_tx']                                 # Input!D26 = D24*D25
    d['n_containers'] = math.ceil(round(inp['bol_mwh'] / container_mwh, 9)) if container_mwh else 0   # Summary!F17
    d['eta_chain'] = (inp['eff_dc_cable'] * inp['eff_pcs'] * inp['eff_mv_tx'] * d['eff_ac_cable']
                      * d['eff_gsu'] * inp['eff_hv_line'])
    d['aux_per_cycle'] = (inp['aux_kwh_per_day'] / 1000 / max(0.001, inp['cycles_per_day'])) * d['n_containers']  # BirdsEye!M
    d['site_aux_per_cycle'] = inp['site_aux_kwh_per_day'] / 1000 / max(0.001, inp['cycles_per_day'])             # BirdsEye!M30
    d['oversize_ratio'] = inp['bol_mwh'] / inp['energy_mwh'] if inp['energy_mwh'] else 0.0                       # Summary!F15
    d['total_ac_power_mw'] = (container_mwh / d['hours']) * d['n_containers'] if d['hours'] else 0.0             # Summary!F20
    return d


EFF_KEYS = ('eff_dc_cable', 'eff_pcs', 'eff_mv_tx', 'eff_ac_cable', 'eff_gsu', 'eff_hv_line', 'dod', 'dc_rte')


def efficiencies_valid(inp, d):
    v = dict(inp, **d)
    return all(0 < float(v[k]) <= 1 for k in EFF_KEYS)


# ---------------------------------------------------------------- result
@dataclass
class Result:
    inp: dict
    res: Resolved
    d: dict
    birdseye: pd.DataFrame
    site: pd.DataFrame
    duty: pd.DataFrame
    rte: pd.DataFrame
    summary: pd.DataFrame
    header: dict
    rte_trace: pd.DataFrame = None

    def net_year(self, y):
        r = self.birdseye[self.birdseye['Year'] == y]
        return float(r['Net_POI_after_safety'].iloc[0]) if len(r) and pd.notna(r['Net_POI_after_safety'].iloc[0]) else None

    def design_check(self):
        """PASS rule follows the design basis saved by Design Sizing:
        BOL design → Year 0 only;  Overbuild → Years 0…N (N = design year);  not set → every project year."""
        req = self.inp['energy_mwh']
        basis = self.inp.get('design_basis') or 'all'
        life = int(self.inp['years'])
        n = 0 if basis == 'bol' else int(self.inp.get('design_year') or life) if basis == 'overbuild' else life
        be = self.birdseye
        vals = {int(y): v for y, v in zip(be['Year'], be['Net_POI_after_safety'])}
        checked = [vals.get(y) for y in range(0, n + 1)]
        ok = all(v is not None and v == v and v >= req - 1e-9 for v in checked)
        below = [y for y in range(0, life + 1) if vals.get(y) is None or vals.get(y) != vals.get(y) or vals[y] < req - 1e-9]
        label = {'bol': 'BOL design — Year 0', 'overbuild': f'Overbuild — Years 0–{n}', 'all': f'All years 0–{life}'}[basis]
        return {'basis': basis, 'design_year': n, 'ok': ok, 'label': label, 'first_below': below[0] if below else None,
                'years_meeting': life + 1 - len(below)}

    @property
    def meets(self):
        return self.design_check()['ok']


def compute(inp, res=None):
    res = res or resolve(inp)
    d = derived(inp, res.container_mwh)
    life = int(inp['years'])
    I = dict(inp, **d)
    bol = I['bol_mwh']
    eff_full = I['eff_dc_cable'] * I['eff_pcs'] * I['eff_mv_tx'] * I['eff_ac_cable'] * I['eff_gsu'] * I['eff_hv_line']
    ok_eff = efficiencies_valid(inp, d)

    # ------------------------------------------------ BirdsEye (rows 2.., one per SOH year)
    be, site = [], []
    for y in range(0, life + 1):
        s = res.soh.get(y)
        r = {'Year': y, 'Nameplate_MWh': bol, 'SoH': s}
        if s is None:
            be.append(r); site.append({'Year': y}); continue
        r['E_batt_term_MWh'] = D = bol * s                      # D = B*C
        r['After_DoD'] = E = D * I['dod']                       # E = D*Input!D35
        r['After_DC_RTE'] = F = E * I['dc_rte']                 # F = E*Input!D36
        r['After_DC_Cable'] = G = I['eff_dc_cable'] * F         # G
        r['After_PCS'] = H = G * I['eff_pcs']                   # H
        r['After_TR'] = Ix = H * I['eff_mv_tx']                 # I
        r['After_AC'] = J = Ix * I['eff_ac_cable']              # J
        r['After_GSU'] = K = J * I['eff_gsu']                   # K
        r['After_HVLine'] = L = K * I['eff_hv_line']            # L
        r['AUX_per_cycle_MWh'] = M = d['aux_per_cycle']         # M
        r['Net_POI_per_cycle'] = N = L - M                      # N
        r['Net_POI_after_safety'] = O = N * I['safety_margin']  # O
        r['BoL_POI_capacity'] = P = bol * eff_full - M          # P
        r['EoL_threshold'] = Q = P * I['eol_fraction']          # Q
        r['Reached_EOL'] = O <= Q                               # R
        be.append(r)
        # site-aux block (BirdsEye L29:R55)
        Ms = d['site_aux_per_cycle']
        Ns = N - Ms; Os = Ns * I['safety_margin']; Ps = bol * eff_full - Ms; Qs = Ps * I['eol_fraction']
        site.append({'Year': y, 'Site_Aux_per_cycle_MWh': Ms, 'Net_POI_per_cycle': Ns, 'Net_POI_after_safety': Os,
                     'BoL_POI_capacity': Ps, 'EoL_threshold': Qs, 'Reached_EOL': Os <= Qs})
    birdseye = pd.DataFrame(be); site = pd.DataFrame(site)

    # ------------------------------------------------ DutyCycle (rows 2..21: Year 1..N uses SOH of year 0..N-1)
    du = []
    Q = bol * eff_full * I['cycles_per_day'] * I['days_per_year']
    for i in range(life):
        s = res.soh.get(i)
        r = {'Year': i + 1, 'SoH': s, 'Cycles_per_Day': I['cycles_per_day'], 'Annual_cycles': I['days_per_year']}
        if s is not None:
            E = bol * s; F = r['Annual_cycles'] * E
            G = F * I['eff_dc_cable']; H = G * I['eff_pcs']; Ix = H * I['eff_mv_tx']; J = Ix * I['eff_ac_cable']
            K = J * I['eff_gsu']; L = K * I['eff_hv_line']; N = I['aux_kwh_per_day'] / 1000 * I['days_per_year']
            O = L - N; P = O * I['safety_margin']
            r.update({'E_batt_term_MWh': E, 'Annual_throughput_DC': F, 'After_DC_Cable': G, 'After_PCS': H, 'After_TR': Ix,
                      'After_AC': J, 'GSU': K, 'HV_line': L, 'Gross_POI_Annual': L, 'AUX_Annual': N, 'Net_POI_Annual': O,
                      'Net_POI_after_safety': P, 'BoL_POI_capacity': Q, 'EoL_threshold': Q * I['eol_fraction'],
                      'Reached_EOL': P <= Q * I['eol_fraction']})
        du.append(r)
    duty = pd.DataFrame(du)

    # ------------------------------------------------ RTE (rows 18..: Year 0..)
    rt = []
    down = I['eff_mv_tx'] * I['eff_ac_cable'] * I['eff_gsu'] * I['eff_hv_line']
    for y in range(0, life + 1):
        s = res.soh.get(y)
        if y > life: st = 'OUTSIDE PROJECT LIFE'
        elif s is None: st = 'SOH NOT PROVIDED'
        elif s <= 0 or s > 1: st = 'INVALID SOH'
        elif not ok_eff: st = 'INVALID INPUT / EFFICIENCY'
        else: st = 'VALID'
        r = {'Year': y, 'SOH': s, 'Status': st}
        if st == 'VALID':
            D = bol * s * I['dod']; E = D * I['eff_dc_cable'] * I['eff_pcs']; F = E * down
            O = D / (I['eff_dc_cable'] * I['eff_pcs'] * I['dc_rte']); P = O / down
            aux = d['aux_per_cycle']; R = P + aux
            r.update({'Usable_DC_MWh': D, 'PCS_AC_out_MWh': E, 'Gross_POI_out_MWh': F, 'Gross_RTE_PCS': E / O if O > 0 else None,
                      'Net_RTE_POI': F / R if R > 0 else None, 'Aux_reference_MWh': aux, 'Usable_DC_target_MWh': D,
                      'PCS_AC_input_MWh': O, 'Gross_POI_in_MWh': P, 'Aux_added_MWh': aux, 'Total_POI_in_MWh': R,
                      'DC_RTE_input': I['dc_rte']})
        rt.append(r)
    rte = pd.DataFrame(rt)
    rte_trace = pd.DataFrame([loss_trace(I, r['Usable_DC_MWh'], r['Year']) if r['Status'] == 'VALID' else {'Year': r['Year']} for r in rt])

    # ------------------------------------------------ Summary
    sm = []
    b0 = be[0] if be else {}
    s0 = site.iloc[0].to_dict() if len(site) else {}
    for y in range(0, life + 1):
        b = be[y]; st = site.iloc[y].to_dict() if y < len(site) else {}
        if b.get('SoH') is None:
            sm.append({'Year': y}); continue
        sm.append({'Year': y, 'Vendor_SOH': b['SoH'], 'With_safety_margin': b['Net_POI_after_safety'],
                   'MWh_exclude_aux': b['After_HVLine'], 'MWh_include_aux': b['Net_POI_per_cycle'],
                   'SOH_exclude_aux': b['After_HVLine'] / b0.get('After_HVLine', 1),
                   'SOH_include_aux': b['Net_POI_per_cycle'] / b0.get('Net_POI_per_cycle', 1),
                   'SOH_with_safety_margin': b['Net_POI_after_safety'] / b0.get('Net_POI_after_safety', 1),
                   'Site_with_safety_margin': st.get('Net_POI_after_safety'), 'Site_MWh_with_aux': st.get('Net_POI_per_cycle'),
                   'Site_SOH_with_safety_margin': st.get('Net_POI_after_safety') / s0.get('Net_POI_after_safety', 1) if st.get('Net_POI_after_safety') is not None else None,
                   'Site_SOH_with_aux': st.get('Net_POI_per_cycle') / s0.get('Net_POI_per_cycle', 1) if st.get('Net_POI_per_cycle') is not None else None})
    summary = pd.DataFrame(sm)
    header = {'Project Name': inp['project_name'], 'Power (MW)': inp['power_mw'], 'Energy (MWh)': inp['energy_mwh'],
              'Energy (MWh) BoL': bol, 'C rate': d['c_rate'], 'Cycles': inp['cycles_per_day'], 'No of Hours': d['hours'],
              'No of years': life, 'Usable Capacity (MWh)': b0.get('Net_POI_after_safety'),
              'Over capacity ratio': d['oversize_ratio'], 'Container rating (MWh)': res.container_mwh,
              'No of containers': d['n_containers'], 'Total AC Power (MW)': d['total_ac_power_mw']}
    return Result(inp, res, d, birdseye, site, duty, rte, summary, header, rte_trace)


# RTE!A58:X84 — detailed energy-loss trace (individual stages; aggregates C23 / C26 are not multiplied again)
STAGES = [('DC cable', 'eff_dc_cable'), ('PCS', 'eff_pcs'), ('MV transformer', 'eff_mv_tx'), ('LV cable', 'eff_lv_cable'),
          ('MV cable', 'eff_mv_cable'), ('MV busbar', 'eff_mv_busbar'), ('HV transformer', 'eff_hv_tx'), ('HV line', 'eff_hv_line')]


def loss_trace(I, D, year):
    """One row of the loss trace. I = inputs + derived; D = usable DC MWh (RTE!D)."""
    r = {'Year': year, 'D_Battery_DC_available': D}
    rem = D
    for n, k in STAGES:                                   # RTE!C..J  (each stage on the remaining energy)
        l = rem * (1 - I[k]); r[f'D_{n}_loss'] = l; rem -= l
    prod = 1.0
    for _, k in STAGES:
        prod *= I[k]
    r['D_POI_export'] = D * prod                          # RTE!K
    r['C_Battery_DC_stored_target'] = D                   # RTE!N
    prev = D / I['dc_rte'] if I['dc_rte'] > 0 else None
    r['C_Battery_DC_RTE_loss'] = prev - D if prev is not None else None   # RTE!O
    cum = I['dc_rte']
    for n, k in STAGES:                                   # RTE!P..W (reverse path: each stage grossed up)
        cum *= I[k]
        cur = D / cum if cum > 0 else None
        r[f'C_{n}_loss'] = (cur - prev) if cur is not None and prev is not None else None
        prev = cur
    r['C_POI_import'] = prev                              # RTE!X
    return r


def net_poi_year(inp, res, bol, year):
    """Year-N net POI after safety for a trial BOL (used by the overbuild loop)."""
    trial = dict(inp, bol_mwh=bol)
    d = derived(trial, res.container_mwh)
    s = res.soh.get(year)
    if s is None:
        return None, d['n_containers']
    L = bol * s * trial['dod'] * trial['dc_rte'] * d['eta_chain']
    return (L - d['aux_per_cycle']) * trial['safety_margin'], d['n_containers']
