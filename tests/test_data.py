"""Checks run on every push — protect the libraries edited by the data admins."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import data as lib  # noqa: E402


def test_containers_valid():
    c = lib.containers()
    assert len(c) > 0 and c['model'].is_unique, 'container models must be unique'
    assert (c['mwh'] > 0).all()


def test_pcs_valid():
    p = lib.pcs()
    assert len(p) > 0 and p['model'].is_unique, 'PCS models must be unique'
    assert (p['mva'] > 0).all()


def test_soh_curves_valid():
    s = lib.soh_curves()
    assert ((s['soh'] > 0) & (s['soh'] <= 1)).all(), 'SOH must be between 0 and 1 (p.u.)'
    assert (s['year'] >= 0).all()
    for cid, g in s.groupby('curve_id'):
        assert g['year'].is_unique, f'{cid}: duplicate years'
        meta = g[['cycles_per_day', 'c_rate', 'vendor']].drop_duplicates()
        assert len(meta) == 1, f'{cid}: inconsistent cycles / C-rate / vendor'


def test_defaults_resolve():
    from core import engine
    r = engine.resolve(lib.defaults())
    assert not r.issues, r.issues
