"""Regression tests: the tool must reproduce the validation workbook (Chile case).

Expected values were read from the workbook's cached results
(tests/fixtures/chile_workbook_expected.json).  Tolerance 1e-6.
Run:  python -m pytest -q
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import data as lib  # noqa: E402
from core import engine, sizing  # noqa: E402

FX = json.load(open(os.path.join(ROOT, 'tests', 'fixtures', 'chile_workbook_expected.json')))
TOL = 1e-6


@pytest.fixture(scope='module')
def result():
    inp = lib.defaults()
    return engine.compute(inp)


def close(a, b):
    return abs(float(a) - float(b)) <= TOL * max(1.0, abs(float(b)))


def test_input_derived(result):
    d = result.d
    assert close(d['hours'], FX['input']['D13'])
    assert close(d['c_rate'], FX['input']['D14'])
    assert close(d['eff_ac_cable'], FX['input']['D23'])
    assert close(d['eff_gsu'], FX['input']['D26'])
    assert close(result.res.container_mwh, FX['input']['K8'])
    assert close(result.res.pcs_mva, FX['input']['K14'])


BE_MAP = {'C': 'SoH', 'D': 'E_batt_term_MWh', 'E': 'After_DoD', 'F': 'After_DC_RTE', 'G': 'After_DC_Cable', 'H': 'After_PCS',
          'I': 'After_TR', 'J': 'After_AC', 'K': 'After_GSU', 'L': 'After_HVLine', 'M': 'AUX_per_cycle_MWh',
          'N': 'Net_POI_per_cycle', 'O': 'Net_POI_after_safety', 'P': 'BoL_POI_capacity', 'Q': 'EoL_threshold'}


def test_birdseye_all_cells(result):
    for i, row in enumerate(FX['birdseye']):
        got = result.birdseye.iloc[i]
        for col, name in BE_MAP.items():
            assert close(got[name], row[col]), (i, name, got[name], row[col])
        assert bool(got['Reached_EOL']) == bool(row['R'])


def test_birdseye_site_block(result):
    m = {'M': 'Site_Aux_per_cycle_MWh', 'N': 'Net_POI_per_cycle', 'O': 'Net_POI_after_safety', 'P': 'BoL_POI_capacity', 'Q': 'EoL_threshold'}
    for i, row in enumerate(FX['site']):
        got = result.site.iloc[i]
        for col, name in m.items():
            assert close(got[name], row[col]), (i, name)
        assert bool(got['Reached_EOL']) == bool(row['R'])


def test_duty_cycle_all_cells(result):
    m = {'B': 'SoH', 'C': 'Cycles_per_Day', 'D': 'Annual_cycles', 'E': 'E_batt_term_MWh', 'F': 'Annual_throughput_DC',
         'G': 'After_DC_Cable', 'H': 'After_PCS', 'I': 'After_TR', 'J': 'After_AC', 'K': 'GSU', 'L': 'HV_line',
         'M': 'Gross_POI_Annual', 'N': 'AUX_Annual', 'O': 'Net_POI_Annual', 'P': 'Net_POI_after_safety',
         'Q': 'BoL_POI_capacity', 'R': 'EoL_threshold'}
    assert len(result.duty) == len(FX['duty'])
    for i, row in enumerate(FX['duty']):
        got = result.duty.iloc[i]
        assert got['Year'] == row['A']
        for col, name in m.items():
            assert close(got[name], row[col]), (i, name)
        assert bool(got['Reached_EOL']) == bool(row['S'])


def test_rte_all_cells(result):
    m = {'B': 'SOH', 'D': 'Usable_DC_MWh', 'E': 'PCS_AC_out_MWh', 'F': 'Gross_POI_out_MWh', 'G': 'Gross_RTE_PCS',
         'H': 'Net_RTE_POI', 'I': 'Aux_reference_MWh', 'N': 'Usable_DC_target_MWh', 'O': 'PCS_AC_input_MWh',
         'P': 'Gross_POI_in_MWh', 'Q': 'Aux_added_MWh', 'R': 'Total_POI_in_MWh', 'S': 'DC_RTE_input'}
    for i, row in enumerate(FX['rte']):
        got = result.rte.iloc[i]
        assert got['Status'] == row['C'] == 'VALID'
        for col, name in m.items():
            assert close(got[name], row[col]), (i, name)


def test_summary_all_cells(result):
    m = {'J': 'Vendor_SOH', 'K': 'With_safety_margin', 'L': 'MWh_exclude_aux', 'M': 'MWh_include_aux', 'N': 'SOH_exclude_aux',
         'O': 'SOH_include_aux', 'P': 'SOH_with_safety_margin', 'R': 'Site_with_safety_margin', 'S': 'Site_MWh_with_aux',
         'T': 'Site_SOH_with_safety_margin', 'U': 'Site_SOH_with_aux'}
    for i, row in enumerate(FX['summary']):
        got = result.summary.iloc[i]
        assert got['Year'] == row['I']
        for col, name in m.items():
            assert close(got[name], row[col]), (i, name)
    h = result.header; H = FX['header']
    pairs = {'F6': 'Power (MW)', 'F7': 'Energy (MWh)', 'F8': 'Energy (MWh) BoL', 'F9': 'C rate', 'F10': 'Cycles',
             'F11': 'No of Hours', 'F12': 'No of years', 'F14': 'Usable Capacity (MWh)', 'F15': 'Over capacity ratio',
             'F16': 'Container rating (MWh)', 'F17': 'No of containers', 'F20': 'Total AC Power (MW)'}
    for k, name in pairs.items():
        assert close(h[name], H[k]), name


def test_dropdowns_match_workbook():
    assert lib.c_rate_options(0.45) == [0.45]          # Dropdown_Data!A1 for 0.45 cycles/day (rows with data)
    assert lib.vendor_options(0.45, 0.45) == ['stry']  # Dropdown_Data!B1
    assert 'Trina_2Pro' in lib.containers()['model'].tolist()
    assert 'Trina' in lib.pcs()['model'].tolist()


def test_overbuild_container_step():
    inp = lib.defaults()
    res = engine.resolve(inp)
    out = sizing.overbuild(inp, res, 20, sizing.STEP_CONTAINER)
    assert out['ok'] and out['containers'] == 12
    assert close(out['bol'], 60.18)
    assert close(out['net_design_year'], FX['birdseye'][20]['O'])
    assert out['all_years_pass']


def test_overbuild_1mwh_and_exact():
    inp = lib.defaults()
    res = engine.resolve(inp)
    one = sizing.overbuild(inp, res, 20, sizing.STEP_1MWH)
    assert one['ok'] and one['bol'] == 59.0
    ex = sizing.overbuild(inp, res, 20, sizing.STEP_EXACT)
    assert ex['ok'] and abs(ex['net_design_year'] - 32.0) < 1e-6
    assert 58.60 < ex['bol'] < 58.62


def test_overbuild_not_met():
    inp = dict(lib.defaults(), energy_mwh=10_000)
    res = engine.resolve(inp)
    out = sizing.overbuild(inp, res, 20, sizing.STEP_CONTAINER, max_bol=100)
    assert not out['ok']


def test_custom_equipment_and_soh():
    inp = dict(lib.defaults(), container_source='custom', container_custom_name='X', container_custom_mwh=5.015,
               pcs_source='custom', pcs_custom_mva=4.2, soh_source='custom',
               soh_custom={str(y): s for y, s in engine.resolve(lib.defaults()).soh.items()})
    r = engine.compute(inp)
    assert close(r.net_year(20), FX['birdseye'][20]['O'])
    assert r.res.pcs_mva == 4.2


TRACE_D = {'B': 'D_Battery_DC_available', 'C': 'D_DC cable_loss', 'D': 'D_PCS_loss', 'E': 'D_MV transformer_loss',
           'F': 'D_LV cable_loss', 'G': 'D_MV cable_loss', 'H': 'D_MV busbar_loss', 'I': 'D_HV transformer_loss',
           'J': 'D_HV line_loss', 'K': 'D_POI_export'}
TRACE_C = {'N': 'C_Battery_DC_stored_target', 'O': 'C_Battery_DC_RTE_loss', 'P': 'C_DC cable_loss', 'Q': 'C_PCS_loss',
           'R': 'C_MV transformer_loss', 'S': 'C_LV cable_loss', 'T': 'C_MV cable_loss', 'U': 'C_MV busbar_loss',
           'V': 'C_HV transformer_loss', 'W': 'C_HV line_loss', 'X': 'C_POI_import'}


def test_rte_loss_trace_all_cells(result):
    """RTE!A59:X79 — detailed energy-loss trace, discharge and charge."""
    assert len(result.rte_trace) == len(FX['rte_trace'])
    for i, row in enumerate(FX['rte_trace']):
        got = result.rte_trace.iloc[i]
        assert got['Year'] == row['A'] == row['M']
        for col, name in {**TRACE_D, **TRACE_C}.items():
            assert close(got[name], row[col]), (i, col, name, got[name], row[col])


def test_rte_register(result):
    """RTE!C90:D99 — loss assumption register."""
    from core import rte_views
    reg = rte_views.register(result)
    assert len(reg) == len(FX['rte_register'])
    for got, row in zip(reg, FX['rte_register']):
        assert got['stage'] == row['A'] and got['cell'] == row['B']
        assert close(got['eff'], row['C']) and close(got['loss'], row['D'])


def test_rte_rows_follow_project_life():
    inp = dict(lib.defaults(), years=15)
    r = engine.compute(inp)
    assert r.rte['Year'].tolist() == list(range(16)) and len(r.rte_trace) == 16
    assert (r.rte['Status'] == 'VALID').all()


def test_rte_visual_numbers_match_excel(result):
    """The Visual-insights figures are built from the same engine rows as the Excel view."""
    from core import rte_views
    y0 = rte_views.year_data(result, 0)
    assert close(y0['exp'], FX['rte'][0]['F']) and close(y0['tot'], FX['rte'][0]['R'])
    assert close(y0['net'], FX['rte'][0]['H']) and close(y0['g_pcs'], FX['rte'][0]['G'])
    y20 = rte_views.year_data(result, 20)
    assert close(y20['net'], FX['rte'][20]['H'])


def test_birdseye_duty_views_build(result):
    """Visual insights + Excel views build and use the engine numbers."""
    from core import be_dc_excel, be_dc_views
    k, cards, cmp_df = be_dc_views.birdseye_visual(result, 0, 20)
    assert len(cards) == 6 and '<svg' in cards[0][1]
    assert close(cmp_df.iloc[5]['Year 20'], FX['birdseye'][20]['O'])
    k, cards = be_dc_views.duty_visual(result, 1)
    assert len(cards) == 6 and close(cards[0][2].iloc[0]['Net POI after safety (MWh)'], FX['duty'][0]['P'])
    assert 'Reached_EOL' in be_dc_views.birdseye_excel_html(result) and 'Annual_throughput_DC' in be_dc_views.duty_excel_html(result)
    assert be_dc_excel.birdseye_workbook(result)[:2] == b'PK' and be_dc_excel.duty_workbook(result)[:2] == b'PK'


def test_excel_view_blocks(result):
    """Excel views: every table block is a native table whose values equal the engine numbers."""
    from core import excel_tables
    for blocks in (excel_tables.rte_blocks(result), excel_tables.birdseye_blocks(result), excel_tables.duty_blocks(result)):
        tables = [b for b in blocks if b[0] == 'table'] + [t for b in blocks if b[0] == 'pair' for t in b[1]]
        assert tables
        for t in tables:
            df = t[3]
            assert len(df) > 0 and all(' · ' in c for c in df.columns)
    rb = excel_tables.rte_blocks(result)
    pair = [b for b in rb if b[0] == 'pair'][0][1]
    assert close(pair[0][3].iloc[0]['H · Net RTE\n@ POI'.replace('\n', ' ')], FX['rte'][0]['H'])
    bb = excel_tables.birdseye_blocks(result)
    assert close(bb[1][3].iloc[20]['O · Net_POI_after_safety'], FX['birdseye'][20]['O'])


def test_bol_design_chile():
    inp = lib.defaults()
    res = engine.resolve(inp)
    out = sizing.bol_design(inp, res, sizing.STEP_CONTAINER)
    assert out['ok'] and out['basis'] == 'bol' and out['design_year'] == 0
    assert out['net_design_year'] >= inp['energy_mwh']
    assert out['containers'] <= 12            # never larger than the Year-20 overbuild
    assert len(out['life']) == int(inp['years']) + 1
    assert out['life'][0]['Pass']


def test_bol_design_100mw_200mwh():
    inp = dict(lib.defaults(), power_mw=100.0, energy_mwh=200.0)
    res = engine.resolve(inp)
    b = sizing.bol_design(inp, res, sizing.STEP_CONTAINER)
    o = sizing.overbuild(inp, res, 20, sizing.STEP_CONTAINER)
    assert b['ok'] and o['ok'] and b['containers'] < o['containers']
    assert b['life'][0]['Net_POI_after_safety'] >= 200
    assert b['first_below'] is not None and b['first_below'] >= 1
    assert o['all_years_pass']


def test_design_check_bases():
    inp = dict(lib.defaults(), power_mw=100.0, energy_mwh=200.0)
    res = engine.resolve(inp)
    b = sizing.bol_design(inp, res, sizing.STEP_CONTAINER)
    r = engine.compute(dict(inp, bol_mwh=b['bol'], design_basis='bol', design_year=0))
    dc = r.design_check()
    assert dc['ok'] and dc['basis'] == 'bol' and dc['first_below'] == b['first_below']
    r2 = engine.compute(dict(inp, bol_mwh=b['bol'], design_basis='overbuild', design_year=20))
    assert not r2.design_check()['ok']
    r3 = engine.compute(dict(inp, bol_mwh=b['bol']))   # no basis saved → all years
    assert not r3.design_check()['ok'] and not r3.meets
