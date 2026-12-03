"""Report Generator v2 — collect everything the report and SLD need into one JSON-safe spec, then run the engine.

spec = project · interconnection · doc · equipment · vendor_docs · design (core.elec_design) · design_basis · results
"""
import glob
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'report_engine', 'scripts')

PLANT_TYPES = ['Solar PV', 'Wind farm', 'Hybrid (solar + wind)', 'Hydro', 'Thermal', 'Data centre', 'Other']
SHORT = {'Solar PV': 'PV', 'Wind farm': 'WTG', 'Hybrid (solar + wind)': 'HYB', 'Hydro': 'HYD', 'Thermal': 'GEN', 'Data centre': 'DC', 'Other': 'EX'}
STATUS = ['Issued for information', 'Issued for review', 'Issued for comment', 'Issued for approval', 'Draft']


def wizard_defaults(r, user_name=''):
    import datetime
    inp = r.inp
    today = datetime.date.today().isoformat()
    name = inp.get('project_name') or 'Project'
    code = ''.join(ch for ch in name.upper() if ch.isalnum())[:6] or 'PRJ'
    return dict(
        project_name=f'{name} BESS', client='', site='', region='', country='', lat='', lon='', frequency=60.0, pf=0.95,
        amb_max=40.0, amb_min=-10.0, altitude=0.0, application='Energy shifting / capacity', application2='Ancillary services',
        existing='No', plant_type='Solar PV', plant_name='', existing_kv=34.5, existing_gsu_mva=0.0,
        sub_kind='Standalone BESS', facility_type='Wind farm', facility_name='',
        report_number=f'SS-{code}-BESS-RPT-001', report_rev='0', date=today, status=STATUS[0], classification='Confidential',
        sld_number=f'SS-{code}-BESS-SLD-001', sld_rev='0', prepared=user_name, prepared_role='BESS Engineer', reviewed='', reviewed_role='Lead Engineer',
        approved='', approved_role='Engineering Manager',
        revisions=[{'Rev': '0', 'Date': today, 'Description': 'Issued for information', 'Prepared': user_name, 'Reviewed': '', 'Approved': ''}],
        has_docs='No', n_docs=1,
        battery_name='', pcs_kva=0.0, tx_kva=0.0, mv_kv=34.5, lv_v=690, cable_mode='750 kcmil (default)', cable='750 kcmil', metal='Al',
        derate=80.0, block_fill='round')


def interconnection(W, mv_kv, hv_kv):
    kv = f'{mv_kv:g} kV collector'
    if W['existing'] == 'Yes':
        pt = W['plant_type']; pn = W['plant_name'] or f'existing {pt.lower()} plant'
        sub = f'AC-coupled to the existing {pn}  ·  {kv}  ·  {hv_kv:g} kV Point of Interconnection'
        return dict(mode='existing', plant_type=pt, plant_name=pn, plant_type_short=SHORT.get(pt, 'EX'),
                    short=f'AC-coupled to existing {pn}', cover_sub=sub,
                    table=f'AC-coupled to the existing {pn} {mv_kv:g} kV collector bus; POI at {hv_kv:g} kV')
    if W['sub_kind'] == 'Co-located with another facility':
        ft = W['facility_type']; fn = W['facility_name'] or f'{ft.lower()} facility'
        return dict(mode='colocated', facility_type=ft, facility_name=fn, plant_name=fn, plant_type_short=SHORT.get(ft, 'EX'),
                    short=f'BESS project substation co-located with {fn}',
                    cover_sub=f'BESS project substation, co-located with the {fn}  ·  {kv}  ·  {hv_kv:g} kV POI',
                    table=f'New BESS project substation co-located with the {fn}; POI at {hv_kv:g} kV')
    return dict(mode='standalone', plant_name='', plant_type_short='EX', short='Standalone BESS project substation',
                cover_sub=f'Standalone BESS with dedicated project substation  ·  {kv}  ·  {hv_kv:g} kV POI',
                table=f'Standalone BESS; new project substation; POI at {hv_kv:g} kV')


def _num(v):
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def build_spec(r, W, Dz, docs=None, equipment=None):
    """r = engine Result, W = wizard answers, Dz = core.elec_design.design(...) output, docs = confirmed vendor-doc extraction."""
    inp, d = r.inp, r.d
    hv = float(inp['poi_kv']); dc = r.design_check()
    loc = ', '.join(x for x in (W.get('site'), W.get('region'), W.get('country')) if x) or 'TBC'
    sm = r.summary; be = r.birdseye
    docs = docs or []
    types = {x['type'] for x in docs}
    eq = dict(battery=r.res.container_name, battery_mwh=r.res.container_mwh, pcs=r.res.pcs_name, soh_label=f"{inp.get('soh_vendor') or 'custom'} · {inp.get('soh_c_rate') or ''} C".strip(' ·'))
    eq.update(equipment or {})
    B = Dz['blocks']
    if B.get('uneven'):
        n = Dz['n_cont_in']; cpb = B['cont_per_block']
        bc = [cpb] * B['n_blocks']
        short = B['n_blocks'] * cpb - n
        for i in range(short): bc[-1 - (i % B['n_blocks'])] -= 1
        B['block_containers'] = bc
    else:
        B['block_containers'] = [B['cont_per_block']] * B['n_blocks']
    rows = lambda df: json.loads(df.to_json(orient='records'))
    spec = dict(
        project=dict(name=W['project_name'], code=inp.get('project_name'), client=W['client'] or 'TBC', location=loc, site=W.get('site', ''),
                     region=W.get('region', ''), country=W.get('country', ''), lat=W.get('lat', ''), lon=W.get('lon', ''),
                     frequency=float(W['frequency']), pf=float(W['pf']), amb_max=W['amb_max'], amb_min=W['amb_min'], altitude=W['altitude'],
                     application=W['application'], application2=W['application2'],
                     power_mw=float(inp['power_mw']), energy_mwh=float(inp['energy_mwh']), hours=float(d['hours']), years=int(inp['years']),
                     poi_kv=hv, cycles_per_day=float(inp['cycles_per_day'])),
        interconnection=interconnection(W, Dz['mv_kv'], hv) | dict(existing_kv=W.get('existing_kv'), existing_gsu_mva=_num(W.get('existing_gsu_mva')) or None),
        doc=dict(report_number=W['report_number'], report_rev=str(W['report_rev']), date=str(W['date']), status=W['status'], classification=W['classification'],
                 sld_number=W['sld_number'], sld_rev=str(W['sld_rev']),
                 prepared=W['prepared'] or 'TBC', reviewed=W['reviewed'] or 'TBC', approved=W['approved'] or 'TBC',
                 prepared_role=W['prepared_role'], reviewed_role=W['reviewed_role'], approved_role=W['approved_role'],
                 revisions=[[str(x.get(k) or '') for k in ('Rev', 'Date', 'Description', 'Prepared', 'Reviewed', 'Approved')]
                            for x in W['revisions'] if any(str(v or '').strip() for v in x.values())]),
        equipment=eq,
        vendor_docs=docs, has_battery_doc='Battery' in types, has_pcs_doc='PCS' in types, has_tx_doc='MV transformer' in types,
        design=Dz,
        design_basis=dict(dc, label=dc['label']),
        inputs={k: inp.get(k) for k in ('eff_dc_cable', 'eff_pcs', 'eff_mv_tx', 'eff_lv_cable', 'eff_mv_cable', 'eff_mv_busbar', 'eff_hv_tx', 'eff_hv_line',
                                        'aux_kwh_per_day', 'site_aux_kwh_per_day', 'safety_margin', 'eol_fraction', 'dod', 'dc_rte', 'bol_mwh', 'days_per_year')},
        derived={k: (float(v) if isinstance(v, (int, float)) else v) for k, v in d.items()},
        summary=rows(sm), birdseye=rows(be),
        rte=rows(r.rte) if getattr(r, 'rte', None) is not None else [],
    )
    return spec


def generate(spec, make_pdf=True):
    work = tempfile.mkdtemp(prefix='bess_report_')
    out = os.path.join(work, 'out'); os.makedirs(out)
    sp = os.path.join(work, 'spec.json'); json.dump(spec, open(sp, 'w'), default=str)
    code = 'import sys; sys.path.insert(0, sys.argv[1]); import generate2; generate2.main(sys.argv[2], sys.argv[3], sys.argv[4] == "1")'
    p = subprocess.run([sys.executable, '-c', code, SCRIPTS, sp, out, '1' if make_pdf else '0'], capture_output=True, text=True, timeout=900)
    if p.returncode != 0:
        raise RuntimeError((p.stderr or p.stdout)[-3000:])
    summary = open(os.path.join(out, 'run_summary.txt')).read() if os.path.exists(os.path.join(out, 'run_summary.txt')) else p.stdout
    files = sorted(f for f in glob.glob(os.path.join(out, '*')) if not os.path.basename(f).startswith('_'))
    zp = os.path.join(work, 'BESS_report_package.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in files:
            z.write(f, os.path.basename(f))
    return {'files': files, 'summary': summary, 'zip': zp, 'workdir': work}


def tools_available():
    return {'pdf': bool(shutil.which('soffice') or shutil.which('libreoffice'))}
