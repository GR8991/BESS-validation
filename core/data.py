"""Library data (Data Collection) and the cascading drop-down logic (Dropdown Data).

The CSV files in data/ are maintained by the data administrators in GitHub.
"""
import json
import os

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data')
TOL = 1e-9


def _read(name, **kw):
    return pd.read_csv(os.path.join(DATA, name), keep_default_na=False, **kw)


def containers():
    df = _read('containers.csv')
    df['mwh'] = pd.to_numeric(df['mwh'], errors='coerce')
    return df.dropna(subset=['mwh']).reset_index(drop=True)


def pcs():
    df = _read('pcs.csv')
    df['mva'] = pd.to_numeric(df['mva'], errors='coerce')
    return df.dropna(subset=['mva']).reset_index(drop=True)


def soh_curves():
    """Long table: curve_id, cycles_per_day, c_rate, vendor, note, year, soh."""
    df = _read('soh_curves.csv')
    for c in ('cycles_per_day', 'c_rate', 'soh'):
        df[c] = pd.to_numeric(df[c], errors='coerce')
    df['year'] = pd.to_numeric(df['year'], errors='coerce').astype(int)
    return df.dropna(subset=['soh'])


def defaults():
    return json.load(open(os.path.join(DATA, 'defaults.json')))


def data_version():
    """Commit id and date of the data folder (shown in the admin view)."""
    import subprocess
    try:
        out = subprocess.run(['git', 'log', '-1', '--format=%h|%cd|%s', '--date=format:%d %b %Y %H:%M', '--', 'data'],
                             cwd=ROOT, capture_output=True, text=True, timeout=5).stdout.strip()
        if out:
            h, d, s = out.split('|', 2)
            return f'commit {h} · {d} · “{s}”'
    except Exception:
        pass
    import datetime
    t = max(os.path.getmtime(os.path.join(DATA, f)) for f in os.listdir(DATA))
    return 'local files · updated ' + datetime.datetime.fromtimestamp(t).strftime('%d %b %Y %H:%M')


# ---------------------------------------------------------------- drop-down logic (Dropdown_Data sheet)
def _curve_heads(df=None):
    df = soh_curves() if df is None else df
    return df.drop_duplicates('curve_id')[['curve_id', 'cycles_per_day', 'c_rate', 'vendor', 'note']]


def cycle_groups(df=None):
    return sorted(_curve_heads(df)['cycles_per_day'].unique().tolist())


def c_rate_options(cycles_per_day, df=None):
    """Dropdown_Data!A1: sorted unique C-rates of the curves whose cycle group = cycles per day."""
    h = _curve_heads(df)
    h = h[(h['cycles_per_day'] - float(cycles_per_day)).abs() < TOL]
    return sorted(h['c_rate'].unique().tolist())


def vendor_options(cycles_per_day, c_rate, df=None):
    """Dropdown_Data!B1: vendors (in library order) for the selected cycles per day and C-rate."""
    h = _curve_heads(df)
    h = h[((h['cycles_per_day'] - float(cycles_per_day)).abs() < TOL) & ((h['c_rate'] - float(c_rate)).abs() < TOL)]
    return list(dict.fromkeys(h['vendor'].tolist()))


def lookup_curve(cycles_per_day, c_rate, vendor, df=None):
    """Input!O7:O32: first matching curve -> {year: soh}. Returns ({}, None) when not found."""
    df = soh_curves() if df is None else df
    h = _curve_heads(df)
    m = h[((h['cycles_per_day'] - float(cycles_per_day)).abs() < TOL) & ((h['c_rate'] - float(c_rate)).abs() < TOL)
          & (h['vendor'] == vendor)]
    if m.empty:
        return {}, None
    cid = m.iloc[0]['curve_id']
    sub = df[df['curve_id'] == cid]
    return {int(y): float(s) for y, s in zip(sub['year'], sub['soh'])}, cid


def soh_matrix(df=None):
    """Wide view (year x curve) for the Data Collection page."""
    df = soh_curves() if df is None else df
    h = _curve_heads(df)
    label = {r.curve_id: f'{r.vendor} · {r.cycles_per_day:g} cyc/d · C {r.c_rate:g}' for r in h.itertuples()}
    w = df.pivot_table(index='year', columns='curve_id', values='soh', aggfunc='first')
    w = w[[c for c in h['curve_id'] if c in w.columns]]
    return w.rename(columns=label)
