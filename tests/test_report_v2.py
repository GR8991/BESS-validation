"""Report Generator v2: electrical design, vendor-document reading, SLD and report build."""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'report_engine', 'scripts'))

from core import data as lib  # noqa: E402
from core import elec_design as E, engine, report_spec as RS, vendor_docs as V  # noqa: E402


def _case(existing=False, n=75, basis='overbuild', docs=None):
    inp = dict(lib.defaults(), project_name='Example', power_mw=100.0, energy_mwh=200.0, poi_kv=230, bol_mwh=n * 5.015,
               design_basis=basis, design_year=0 if basis == 'bol' else 20)
    r = engine.compute(inp)
    W = RS.wizard_defaults(r, 'Tester')
    W.update(client='Client', site='Site', country='Chile')
    if existing:
        W.update(existing='Yes', plant_name='Atacama Solar PV', existing_gsu_mva=150)
    Dz = E.design(inp, r.d['n_containers'], 5.015, 2.5, 5.0, 34.5, 0.69, 230, cable='750 kcmil', existing=existing, existing_gsu_mva=150 if existing else None)
    return RS.build_spec(r, W, Dz, docs or []), r


def test_block_and_feeder_design():
    inp = dict(lib.defaults(), power_mw=100.0, energy_mwh=200.0)
    D = E.design(inp, 73, 5.015, 2.5, 5.0, 34.5, 0.69, 230, cable='750 kcmil')
    B, F, S = D['blocks'], D['feeders'], D['substation']
    assert B['pcs_per_block'] == 2 and B['cont_per_block'] == 3 and B['n_blocks'] == 25 and B['n_cont_final'] == 75
    assert abs(F['i_block'] - 83.674) < 0.01 and F['blocks_per_feeder'] == 4 and F['loops'] == [4, 4, 4, 4, 3, 3, 3]
    assert S['n_gsu'] == 1 and S['gsu_mva'] == 120 and S['main_breaker_a'] == 3000
    auto = E.design(inp, 73, 5.015, 2.5, 5.0, 34.5, 0.69, 230, cable=None)['feeders']
    assert auto['cable'] == '1000 kcmil' and auto['n_feeders'] == 5
    big = E.design(dict(inp, power_mw=250.0), 180, 5.015, 2.5, 5.0, 34.5, 0.69, 230, cable='750 kcmil')['substation']
    assert big['n_gsu'] == 2 and big['tie_breaker']


def test_vendor_doc_extraction():
    t = b'Rated energy capacity 5,015 kWh LFP 314Ah DC voltage range 1040 - 1500 V IP55 UL 9540A, IEC 62619'
    x = V.extract('bat.txt', t, 'Battery'); f = {k['label']: k['value'] for k in x['fields']}
    assert f['Container energy'] == '5,015 kWh' and f['Cell chemistry'] == 'LFP' and f['DC voltage range'] == '1,040 – 1,500 V' and 'UL 9540A' in f['Certifications']
    assert f['Weight'] == ''
    assert V.guess_type('PCS_2500_datasheet.pdf') == 'PCS' and V.guess_type('MVTX_5MVA.pdf') == 'MV transformer'


def test_sld_and_report_build():
    import generate2
    sp, _ = _case(existing=True)
    tmp = tempfile.mkdtemp(); p = os.path.join(tmp, 'spec.json'); json.dump(sp, open(p, 'w'), default=str)
    out = os.path.join(tmp, 'out')
    generate2.main(p, out, make_pdf=False)
    files = os.listdir(out)
    assert any(f.endswith('.docx') for f in files) and any(f.endswith('_Sheet1.svg') for f in files) and any(f.endswith('.dxf') for f in files)
    svg = open(os.path.join(out, [f for f in files if f.endswith('_Sheet1.svg')][0])).read()
    assert 'EXISTING' in svg and 'BLK-25' in svg and 'END OF LOOP' in svg


def test_texts_follow_design_basis():
    import texts2
    sp, _ = _case(basis='bol', n=58)
    D = texts2.texts(sp)
    assert 'Beginning-of-Life (BOL)' in D['exec'][1] and 'falls below' in D['exec'][2] and D['t7_hl'] == [0]
    assert not D['t_bat'] and not D['t_pcs']            # no documents → sections 3 and 5 skipped
    sp, _ = _case()
    D = texts2.texts(sp)
    assert '**Overbuild**' in D['exec'][1] and D['t7_hl'] == [20] and 'all 21 years' in D['exec'][2]
    assert len(D['t7'][0]) == 5
