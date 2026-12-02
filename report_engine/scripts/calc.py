"""Read the input workbook and compute all sizing quantities used by the report and the SLD."""
import math
from openpyxl import load_workbook

SQ3 = math.sqrt(3)


def _kv(ws):
    out = {}
    for row in ws.iter_rows(min_row=4, values_only=True):
        if row and row[0]:
            out[str(row[0]).strip()] = row[2] if row[2] is not None else ''
    return out


def _lib(ws):
    rows = list(ws.iter_rows(min_row=3, values_only=True))
    cols = [str(c).strip() if c else '' for c in rows[0]]
    lib = {}
    for r in rows[1:]:
        if r and r[0]:
            lib[str(r[0]).strip()] = {c: ('' if v is None else v) for c, v in zip(cols, r) if c}
    return lib


def num(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def fmt(v, d=2):
    return f'{v:,.{d}f}'


def load(path):
    wb = load_workbook(path, data_only=True)
    P = _kv(wb['1_Project']); S = _kv(wb['2_Design'])
    deg = []
    for r in wb['3_Degradation'].iter_rows(min_row=4, values_only=True):
        if r and r[0] is not None and r[1] is not None:
            deg.append((int(r[0]), float(r[1]), num(r[2]) if len(r) > 2 else None))
    bats = _lib(wb['4_Battery_Library']); pcss = _lib(wb['5_PCS_Library'])
    holds = [r[:3] for r in wb['6_Holds'].iter_rows(min_row=4, values_only=True) if r and r[0]]
    return P, S, deg, bats, pcss, holds


class Config:
    def __init__(self, path):
        P, S, deg, bats, pcss, holds = load(path)
        self.P, self.S, self.deg, self.holds = P, S, deg, holds
        self.warn = []
        bid = str(S['battery_id']).strip()
        if bid not in bats: raise SystemExit(f'battery_id "{bid}" not found in 4_Battery_Library')
        self.bat = bats[bid]
        self.pcs = pcss.get(str(S.get('pcs_id') or '').strip())
        self.mvtx = pcss.get(str(S.get('mvtx_id') or '').strip())
        self.bat_type = str(self.bat['type']).strip().lower()           # 'dc block' | 'ac block'
        if self.bat_type == 'dc block' and not self.pcs:
            raise SystemExit('DC-block battery selected: choose a PCS (pcs_id) on 2_Design')
        self.pcs_type = str(self.pcs['type']).strip().lower() if self.pcs else ''
        if self.bat_type == 'ac block':
            self.arch = 'ac_block'
            if not self.mvtx: self.warn.append('AC-block battery without a separate MV transformer (mvtx_id) — MV transformer shown as TBC')
        elif self.pcs_type == 'mv skid':
            self.arch = 'mv_skid'
        else:
            self.arch = 'lv_inverter'
            if not self.mvtx: self.warn.append('LV inverter selected without a separate MV transformer (mvtx_id) — MV transformer shown as TBC')
        self._compute()

    # ------------------------------------------------------------------
    def _compute(self):
        P, S, b = self.P, self.S, self.bat
        self.n_units = int(num(S['n_battery_units']))
        self.upb = int(num(S['units_per_block']))
        if self.n_units % self.upb:
            raise SystemExit(f'n_battery_units ({self.n_units}) is not a multiple of units_per_block ({self.upb})')
        self.n_blocks = self.n_units // self.upb
        self.e_unit = num(b['energy_kwh'])
        self.e_total = self.n_units * self.e_unit / 1000
        self.e_block = self.upb * self.e_unit / 1000
        self.kv = num(P['collector_kv'], 34.5); self.poi_kv = num(P['poi_kv']); self.freq = num(P['frequency'], 60)
        self.poi_mw = num(P['poi_mw']); self.poi_mwh = num(P['poi_mwh']); self.pf = num(P['pf'], 1.0)
        self.duration = self.poi_mwh / self.poi_mw
        if self.arch == 'ac_block':
            self.ppb = 0
            ak = num(b.get('ac_kva'))
            if ak is None: self.warn.append('AC-block battery AC rating (ac_kva) is TBC — block MVA cannot be calculated')
            self.s_block = (ak or 0) * self.upb / 1000
            self.n_pcs = 0
        else:
            self.ppb = int(num(S.get('pcs_per_block'), 1))
            self.s_block = self.ppb * num(self.pcs['kva_40']) / 1000
            self.n_pcs = self.n_blocks * self.ppb
        self.s_total = self.s_block * self.n_blocks
        self.i_total = self.I(self.s_total); self.i_block = self.I(self.s_block)
        self.bpf = int(num(S.get('blocks_per_feeder'), self.n_blocks))
        self.n_feeders = math.ceil(self.n_blocks / self.bpf)
        self.feeder_blocks = [min(self.bpf, self.n_blocks - k * self.bpf) for k in range(self.n_feeders)]
        # efficiencies
        e = {k: num(S[k]) for k in ('eff_dc_cable', 'eff_pcs', 'eff_mvtx', 'eff_mv_cable', 'eff_gsu', 'eff_hv_line')}
        self.eff = e
        self.eta_oneway = math.prod(e.values())
        self.eta_down = e['eff_mvtx'] * e['eff_mv_cable'] * e['eff_gsu'] * e['eff_hv_line']
        self.aux = num(S['aux_per_cycle_mwh'], 0); self.margin = num(S['safety_margin'], 0)
        # cascade per year
        self.rows = []
        for y, soh, rte in self.deg:
            be = self.e_total * soh / 100
            st = [be]
            for k in ('eff_dc_cable', 'eff_pcs', 'eff_mvtx', 'eff_mv_cable', 'eff_gsu', 'eff_hv_line'):
                st.append(st[-1] * e[k])
            net = st[-1] - self.aux; netm = net * (1 - self.margin)
            self.rows.append(dict(year=y, soh=soh, rte=rte, stages=st, aux=self.aux, net=net, netm=netm))
        self.eol = self.rows[-1]; self.bol = self.rows[0]
        self.life = self.eol['year']
        self.meets = all(r['netm'] >= self.poi_mwh - 1e-9 for r in self.rows)
        self.min_row = min(self.rows, key=lambda r: r['netm'])
        # interconnection
        self.s_poi = self.poi_mw / self.pf
        self.q_poi = self.poi_mw * math.tan(math.acos(self.pf))
        self.p_inv_tot = self.poi_mw / self.eta_down
        nconv = self.n_pcs if self.arch != 'ac_block' else self.n_units
        self.n_conv = max(nconv, 1)
        self.p_conv = self.p_inv_tot / self.n_conv
        self.q_conv = self.q_poi / self.n_conv
        conv_rating = (num(self.pcs['kva_40']) / 1000) if self.arch != 'ac_block' else ((num(b.get('ac_kva')) or 0) / 1000)
        self.conv_rating = conv_rating
        self.load_pct = math.hypot(self.p_conv, self.q_conv) / conv_rating * 100 if conv_rating else None
        # DC interface check
        self.dc = None
        if self.arch != 'ac_block':
            bmin, bmax = num(b['dc_v_min']), num(b['dc_v_max'])
            pmin, pmax = num(self.pcs['dc_v_min']), num(self.pcs['dc_v_max'])
            imax = num(self.pcs['dc_i_max'])
            ok_window = None if None in (bmin, bmax, pmin, pmax) else (bmin >= pmin and bmax <= pmax)
            import re as _re
            m = _re.search(r'([0-9]+(?:\.[0-9]+)?)\s*%', str(self.pcs.get('eff_max', '')))
            self.pcs_eff = float(m.group(1)) / 100 if m else 0.98
            i_rated = (num(self.pcs['kva_40']) * 1000 / self.pcs_eff / bmin) if bmin else None
            i_op = (self.p_conv * 1e6 / self.pcs_eff / bmin) if bmin else None
            iu = num(b.get('i_max_unit')); pu = num(b.get('p_max_kw'))
            ub = self.upb / max(self.ppb, 1)
            i_batt = iu * ub if iu else None
            p_batt = pu * ub if pu else None
            self.dc = dict(bmin=bmin, bmax=bmax, pmin=pmin, pmax=pmax, imax=imax, imax_txt=self.pcs['dc_i_max'], ok_window=ok_window,
                           i_rated=i_rated, i_op=i_op, i_ok=(None if (imax is None or i_rated is None) else i_rated <= imax),
                           i_batt=i_batt, i_batt_ok=(None if (imax is None or i_batt is None) else i_batt <= imax), units_per_pcs=ub,
                           p_batt=p_batt, p_batt_ok=(None if p_batt is None else p_batt >= num(self.pcs['kva_40'])), eff=self.pcs_eff)
            if ok_window is False:
                self.warn.append(f'DC WINDOW NOT COMPATIBLE: battery {bmin}–{bmax} V vs PCS {pmin}–{pmax} V')
            if self.dc['i_batt_ok'] is False:
                self.warn.append(f'BATTERY MAX DC CURRENT ({i_batt:,.0f} A) EXCEEDS PCS DC CURRENT LIMIT ({imax:,.0f} A)')
            if self.dc['i_ok'] is False:
                self.warn.append(f'DC CURRENT EXCEEDS PCS LIMIT: {i_rated:,.0f} A vs {imax:,.0f} A')
        if not self.meets:
            self.warn.append(f'POI ENERGY SHORTFALL: {self.min_row["netm"]:.2f} MWh in year {self.min_row["year"]} < {self.poi_mwh} MWh')
        if self.s_total and self.s_total < self.s_poi:
            self.warn.append(f'Installed AC capacity {self.s_total:.1f} MVA is below the POI apparent power {self.s_poi:.2f} MVA')

    def I(self, mva, kv=None):
        kv = kv or self.kv
        return mva * 1e6 / (SQ3 * kv * 1e3)

    # convenience labels ----------------------------------------------
    @property
    def bat_name(self): return f"{self.bat['vendor']} {self.bat['model']}"

    @property
    def pcs_name(self):
        if self.arch == 'ac_block': return f"integrated inverters of the {self.bat['short_name']}"
        return f"{self.pcs['vendor']} {self.pcs['model']}"

    @property
    def pcs_short(self):
        return self.bat['short_name'] + ' inverter' if self.arch == 'ac_block' else self.pcs['short_name']
