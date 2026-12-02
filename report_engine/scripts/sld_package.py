"""SLD drawing package: Sheet 1 SLD + Sheets 2-5 schedules (HTML -> PDF via Chromium), plus SVG / DXF / XLSX."""
import html, json, os, shutil, subprocess
import sld_draw as D


def esc(s): return html.escape(str(s))


def table(head, rows, widths=None, cls=''):
    o = [f'<table class="{cls}"><thead><tr>']
    for i, h in enumerate(head):
        w = f' style="width:{widths[i]}"' if widths else ''
        o.append(f'<th{w}>{esc(h)}</th>')
    o.append('</tr></thead><tbody>')
    for r in rows: o.append('<tr>' + ''.join(f'<td>{esc(c)}</td>' for c in r) + '</tr>')
    o.append('</tbody></table>'); return ''.join(o)


CSS = open(os.path.join(os.path.dirname(__file__), 'sld_sheet.css')).read()


def sheet(c, n, title, body):
    P = c.P
    return f'''<div class="sheet"><div class="frame"><div class="banner">PRELIMINARY – NOT FOR CONSTRUCTION</div><h1>{esc(title)}</h1><div class="body">{body}</div>
<div class="tb"><div class="c org"><b>SUNSTRIPE</b><span>Electrical Engineering</span></div>
<div class="c prj"><small>PROJECT</small><b>{esc(P["project_name"]).upper()}</b><span>{esc(title)}</span></div>
<div class="c"><small>DRAWING No.</small><b class="big">{esc(P["sld_number"])}</b></div><div class="c"><small>REV</small><b class="big">{esc(P["sld_rev"])}</b></div>
<div class="c"><small>SHEET</small><b>{n} OF 5</b></div><div class="c"><small>DATE</small><b>{esc(P["report_date"])}</b></div>
<div class="c st">PRELIMINARY –<br>NOT FOR CONSTRUCTION</div></div></div></div>'''


def data(c):
    g = D.g; b = c.bat; kv = g(c.kv); nb = c.n_blocks; L = lambda n: f'01…{n:02d}'
    ex = str(c.P.get('existing_plant', 'none')).lower() != 'none'
    E = [
        ('EX-UTL', 'Utility HV transmission system', '1', f'{g(c.poi_kv)} kV; fault level TBC', 'Utility', 'Existing', 'H12'),
        ('POI', 'Point of interconnection', '1', f'{c.P.get("poi_location_note")}; BESS discharge P ≤ {g(c.poi_mw)} MW', 'HV substation', 'TBC', 'H12'),
        ('EX-RM-01', 'POI revenue meter with CT/VT', '1 set', 'Accuracy class & ownership TBC', 'HV substation', 'Existing / utility', 'H12'),
        ('PPC-PM-01', 'PPC POI measurement', '1', 'V, I, P, Q, f; class TBC', 'HV substation', 'New', 'H10'),
        ('EX-T1', 'Grid step-up transformer (GSU)', '1', f'{g(c.poi_kv)} / {kv} kV; MVA, Z%, vector, earthing TBC', 'HV substation', 'Existing' if ex else 'TBC', 'H7, H11'),
        ('EX-MVB-01', f'{kv} kV collector bus', '1', 'Continuous & short-time ratings TBC', 'MV switchgear', 'Existing' if ex else 'TBC', 'H11'),
        (f'52-BF01…{c.n_feeders:02d}', 'BESS feeder circuit breaker(s)', str(c.n_feeders), f'{kv} kV; rated current ≥ {max(c.I(n * c.s_block) for n in c.feeder_blocks):,.0f} A design basis (TBC)', 'MV switchgear', 'New', 'H5, H11'),
        (f'PR-BF01…{c.n_feeders:02d}', 'Feeder protection relay', str(c.n_feeders), '50/51, 50N/51N, 50BF; 67/67N, 27/59, 81 as required (TBC)', 'Feeder bay', 'New', 'H6'),
        ('MVC-xx', f'{kv} kV loop-in / loop-out cables', str(nb), 'See Sheet 5 for section currents; size TBC', 'Site', 'New', 'H4'),
        (f'RMU-{L(nb)}', f'{kv} kV RMU (2 × line LBS + 1 × TX protection)', str(nb), 'Configuration TBC', 'Each block', 'OEM', 'H3'),
        (f'TX-{L(nb)}', 'Block MV transformer', str(nb), (f'{c.mvtx["kva_40"]:,} kVA; ' if c.mvtx else f'≥ {g(c.s_block, 2)} MVA (TBC); ') + f'{kv} kV / LV', 'Each block', 'OEM', 'H7, H9'),
    ]
    if c.arch != 'ac_block':
        E += [(f'INV-{L(nb)}', f'{c.pcs["vendor"]} {c.pcs["model"]}', str(c.n_pcs), f'{c.pcs["kva_40"]:,} kVA @ 40 °C; DC {c.pcs["dc_v_min"]}–{c.pcs["dc_v_max"]} V', 'Each block', c.pcs['vendor'], 'H1, H2, H9'),
              (f'BIC-{L(nb)}', 'DC collection / battery interface cabinet', str(nb), f'{c.upb} battery inputs; DC V/I TBC', 'Each block', 'TBC', 'H1, H2')]
    E += [('BAT-xx', f'{b["vendor"]} {b["model"]}', str(c.n_units), f'{c.e_unit:,.0f} kWh nominal each; {c.e_total:,.2f} MWh total', 'Each block', b['vendor'], 'H2, H14'),
          (f'SW-{L(nb)}', 'Block network switch', str(nb), 'Fibre-optic; spec TBC', 'Each block', 'New', 'H13'),
          ('PPC-01 / EMS-01', 'Power plant controller / energy management system', '1 / 1', f'POI P ≤ {g(c.poi_mw)} MW; {g(c.poi_mwh)} MWh / {g(c.duration)} h dispatch', 'Control building', 'New', 'H10, H14'),
          ('MADB-01 / UPS-01', 'Main aux board / UPS', '1 / 1', 'Rating & autonomy TBC', 'Control building', 'New', 'H8')]
    A = assumptions(c)
    Hd = [list(h) + ['OPEN'] for h in c.holds]
    PROT = [('52-BF0x / PR-BF0x', 'BESS feeder(s)', '50/51, 50N/51N, 50BF; 67/67N, 27/59, 81 as required', 'Trip feeder CB', 'Settings TBC by study (H6)'),
            ('52-xxT / PR-xxT', 'Block transformer (RMU)', '50/51, 50N/51N', 'Trip 52-xxT', 'OEM package; settings TBC (H3, H6)'),
            ('INV / PCS', 'Converter internal', '27/59, 81O/U, anti-islanding, DC protection (per OEM)', 'Converter disconnect', 'Ride-through per grid code (H10)'),
            ('BMS', 'Battery protection', 'Cell OV/UV/OT, string OC, contactor control (per OEM)', 'Open DC contactor; PCS stop', 'Interlocks TBC (H1, H2)'),
            ('Existing CBs / GSU', 'Existing protection', 'Existing scheme', 'Existing', 'Review for BESS contribution (H6, H11)')]
    CTRL = [('BMS', 'PCS / inverter', 'SOC, SOH, limits, alarms', 'Modbus TCP / CAN TBC', 'H1, H13'), ('PCS / inverter', 'PPC-01', 'P/Q setpoints, status', 'Fibre, Modbus TCP TBC', 'H10, H13'),
            ('PPC-PM-01', 'PPC-01', 'POI V, I, P, Q, f', 'Hardwired CT/VT; fast link TBC', 'H10, H12'), ('EMS-01', 'PPC-01', 'Dispatch schedule, SOC targets', 'Ethernet TBC', 'H14'),
            ('PPC-01 / EMS-01', 'Utility SCADA', 'Dispatch, telemetry, status', 'DNP3 / IEC 60870-5-104 TBC', 'H12, H13'), ('Relays', 'SCADA / PPC', 'CB status, trips', 'IEC 61850 / DNP3 TBC', 'H6, H13')]
    CALC = [('C1', 'Installed battery energy (nominal)', f'{c.n_units} × {c.e_unit:,.0f} kWh', f'{c.e_total:,.2f} MWh'),
            ('C2', 'Installed AC capacity', f'{nb} blocks × {g(c.s_block, 3)} MVA', f'{g(c.s_total, 2)} MVA'),
            ('C3', f'Rated current at {kv} kV', 'I = S / (√3 × V)', f'{c.i_total:,.1f} A'),
            ('C4', 'Rated current per block', f'{g(c.s_block, 3)} MVA / (√3 × {kv} kV)', f'{c.i_block:,.1f} A'),
            ('C5', 'POI energy requirement', f'{g(c.poi_mw)} MW × {g(c.duration)} h', f'{g(c.poi_mwh)} MWh'),
            ('C6', f'Current at POI power, PF 1.0 ({kv} kV equiv.)', f'{g(c.poi_mw)} MW', f'{c.I(c.poi_mw):,.1f} A'),
            ('C7', f'Current at POI power, PF {g(c.pf, 2)}', f'S = {c.s_poi:.2f} MVA', f'{c.I(c.s_poi):,.1f} A'),
            ('C8', 'Installed AC / POI limit', f'{g(c.s_total, 2)} / {g(c.poi_mw)}', f'{c.s_total / c.poi_mw:.2f}'),
            ('C9', 'Installed / required POI energy', f'{c.e_total:,.2f} / {g(c.poi_mwh)}', f'{c.e_total / c.poi_mwh:.2f}'),
            ('C10', 'Minimum overall energy factor', f'{g(c.poi_mwh)} / {c.e_total:,.2f}', f'{c.poi_mwh / c.e_total:.3f}')]
    SECT = []
    for f, n in enumerate(c.feeder_blocks):
        for i in range(n):
            k = n - i
            SECT.append((f'BF{f + 1:02d}', f'MVC-{f + 1}{i:02d}', 'Collector bus → B1' if i == 0 else f'B{i} → B{i + 1}', k, f'{k * c.s_block:.2f}', f'{c.I(k * c.s_block):,.1f}'))
    return E, A, Hd, PROT, CTRL, CALC, SECT


def assumptions(c):
    g = D.g; kv = g(c.kv)
    a = [f'Architecture: {c.n_blocks} blocks × ({c.upb} × {c.bat["vendor"]} {c.bat["model"]}' + (f' + {c.ppb} × {c.pcs["vendor"]} {c.pcs["model"]})' if c.arch != 'ac_block' else ' with integrated inverters + 1 MV transformer)'),
         f'System frequency {g(c.freq, 0)} Hz; MV collector {kv} kV, 3-phase.',
         'Converter ratings are at 40 °C ambient (OEM rating basis); site derating TBC (H9).',
         (f'MV transformer and RMU are integral to the {c.pcs["short_name"]} MV package.' if c.arch == 'mv_skid' else ('LV inverter with separate MV transformer and RMU per block.' if c.arch == 'lv_inverter' else 'Battery units have integrated inverters; one MV transformer and RMU per block.')),
         f'{c.n_feeders} × {kv} kV feeder(s), loop-in / loop-out, last block outgoing switch normally open; no ring.',
         f'POI assumed at {c.P.get("poi_location_note")}; existing revenue metering retained (H12).',
         f'The {g(c.poi_mw)} MW POI limit applies to BESS discharge active power; combined export limit TBC (H12).',
         f'PPC enforces the POI limit; installed {g(c.s_total, 2)} MVA is not export capability.',
         f'{c.e_total:,.2f} MWh is nominal BOL energy; usable energy, efficiency and augmentation TBC (H14).',
         'Charging source and charge power limit TBC.',
         f'Currents calculated at {kv} kV nominal, balanced 3-phase.']
    return [(f'A{i + 1}', t) for i, t in enumerate(a)]


def build(c, outdir, stem):
    D.build(c)
    svg = D.to_svg(); open(os.path.join(outdir, f'{stem}_Sheet1.svg'), 'w').write(svg)
    open(os.path.join(outdir, f'{stem}_Sheet1.dxf'), 'w').write(D.to_dxf())
    E, A, Hd, PROT, CTRL, CALC, SECT = data(c)
    pages = [f'<div class="sheet">{D.to_svg(standalone=False)}</div>']
    pages.append(sheet(c, 2, 'EQUIPMENT SCHEDULE', table(['Tag', 'Description', 'Qty', 'Rating / key data', 'Location', 'Scope / status', 'Hold'], E, ['11%', '24%', '5%', '33%', '10%', '11%', '6%'])))
    pages.append(sheet(c, 3, 'DESIGN ASSUMPTIONS & TBC / HOLD REGISTER', '<h2>Design assumptions</h2>' + table(['Ref', 'Assumption'], A, ['5%', '95%']) +
                       '<h2>TBC / hold register</h2>' + table(['Hold', 'Item', 'Required input / responsible', 'Status'], Hd, ['5%', '28%', '60%', '7%'])))
    pages.append(sheet(c, 4, 'PROTECTION & CONTROL INTERFACE SCHEDULE', '<h2>Protection interfaces (indicative, no settings)</h2>' +
                       table(['Device', 'Protected item', 'Functions', 'Trip / action', 'Remarks'], PROT, ['15%', '17%', '30%', '16%', '22%']) +
                       '<h2>Control & communication interfaces</h2>' + table(['From', 'To', 'Signals', 'Medium / protocol', 'Hold'], CTRL, ['16%', '16%', '34%', '26%', '8%'])))
    pages.append(sheet(c, 5, 'ENGINEERING CALCULATION SHEET (PRELIMINARY)', '<div class="cols"><div><h2>Project-level ratings</h2>' +
                       table(['Ref', 'Quantity', 'Expression', 'Result'], CALC, ['7%', '38%', '33%', '22%'], 'formula') + '</div><div><h2>Feeder section loading at installed rating</h2>' +
                       table(['Feeder', 'Cable', 'Section', 'Blocks downstream', 'S (MVA)', 'I (A)'], SECT[:40], ['12%', '14%', '30%', '16%', '13%', '15%']) + '</div></div>'))
    doc = f'<!DOCTYPE html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{"".join(pages)}</body></html>'
    hp = os.path.join(outdir, f'_{stem}.html'); open(hp, 'w').write(doc)
    pdf = os.path.join(outdir, f'{stem}.pdf')
    js = f"""const {{chromium}}=require('playwright');(async()=>{{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://{os.path.abspath(hp)}');await p.pdf({{path:'{os.path.abspath(pdf)}',width:'420mm',height:'297mm',printBackground:true,preferCSSPageSize:true}});await b.close();}})();"""
    jp = os.path.join(outdir, '_pdf.js'); open(jp, 'w').write(js)
    ok = False
    if shutil.which('node'):
        try:
            subprocess.run(['node', jp], check=True, capture_output=True, timeout=120); ok = os.path.exists(pdf)
        except Exception:
            ok = False
    if not ok and shutil.which('rsvg-convert'):
        # Streamlit Cloud fallback (no Node/Chromium): sheet 1 (the SLD) as PDF; schedules go to the XLSX
        subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', pdf, os.path.join(outdir, f'{stem}_Sheet1.svg')], check=True)
        ok = True
    for f in (jp, hp):
        if os.path.exists(f): os.remove(f)
    if not ok:
        D.to_matplotlib(pdf)   # pure-Python fallback: sheet 1 (the SLD) as PDF
    D.to_matplotlib(os.path.join(outdir, f'_{stem}_sld.png'), dpi=220)
    # schedules workbook
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook(); wb.remove(wb.active)
    for name, head, rows in (('Equipment', ['Tag', 'Description', 'Qty', 'Rating', 'Location', 'Scope', 'Hold'], E), ('Assumptions', ['Ref', 'Assumption'], A),
                             ('Holds', ['Hold', 'Item', 'Required input', 'Status'], Hd), ('Protection', ['Device', 'Item', 'Functions', 'Trip', 'Remarks'], PROT),
                             ('Control', ['From', 'To', 'Signals', 'Protocol', 'Hold'], CTRL), ('Calculations', ['Ref', 'Quantity', 'Expression', 'Result'], CALC),
                             ('Feeder sections', ['Feeder', 'Cable', 'Section', 'Blocks', 'S (MVA)', 'I (A)'], SECT)):
        ws = wb.create_sheet(name); ws.append(head)
        for cl in ws[1]: cl.font = Font(bold=True, color='FFFFFF'); cl.fill = PatternFill('solid', fgColor='FF0000')
        for r in rows: ws.append(list(r))
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width = 28
    wb.save(os.path.join(outdir, f'{stem}_Schedules.xlsx'))
    return pdf
