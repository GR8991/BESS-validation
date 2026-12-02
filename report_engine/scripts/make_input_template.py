"""Create the BESS report input workbook (pre-filled with the Chile BESS example).

Usage: python make_input_template.py OUT.xlsx
"""
import sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

RED = 'FF0000'; PINK = 'FDECEA'; GREY = 'F2F2F2'; YEL = 'FFF9DB'
thin = Side(style='thin', color='BFBFBF'); BOX = Border(top=thin, bottom=thin, left=thin, right=thin)

PROJECT = [
    ('project_name', 'Project name (used in titles)', 'Chile BESS', ''),
    ('project_title_line', 'Cover sub-title', 'Chile BESS Project — 8 MW / 32 MWh', ''),
    ('location', 'Location', 'Chile, Anderson County, South Carolina, USA', ''),
    ('coordinates', 'Site coordinates (Lat / Long)', '34.534180, ‒82.488818', ''),
    ('site_area', 'Site area', '7.5 acres', ''),
    ('primary_application', 'Primary application', 'Utility-scale energy storage', ''),
    ('secondary_application', 'Secondary application', 'Energy shifting', ''),
    ('poi_kv', 'POI voltage', 100, 'kV'),
    ('poi_mw', 'POI active power requirement (discharge)', 8, 'MW'),
    ('poi_mwh', 'POI energy requirement', 32, 'MWh'),
    ('pf', 'Power factor requirement at POI', 0.95, '—'),
    ('collector_kv', 'MV collector voltage', 34.5, 'kV'),
    ('frequency', 'System frequency', 60, 'Hz'),
    ('design_ambient', 'Design ambient temperature', '40 °C', ''),
    ('temp_range', 'Site temperature range', '−15 °C to 40 °C', ''),
    ('altitude', 'Site altitude', '265 m', ''),
    ('design_life', 'Evaluated design life', 20, 'years'),
    ('existing_plant', 'Existing plant at POI (wind / solar / none)', 'wind', 'wind = AC-coupled to wind farm; solar = PV plant; none = standalone BESS'),
    ('existing_plant_name', 'Existing plant description', 'wind farm', 'e.g. wind farm, solar PV plant'),
    ('poi_location_note', 'POI location assumption', 'HV side of the existing GSU', ''),
    ('client', 'Client name', 'Sunstripe', ''),
    ('consultant', 'Consultant / engineer', 'SunStripe, Inc.', ''),
    ('developer', 'Project developer', 'Sunstripe', ''),
    ('report_ref', 'Report reference no.', 'US/AC/SC/CHILE/01072026', ''),
    ('report_rev', 'Report revision', '0', ''),
    ('report_date', 'Report date', '17 November 2026', ''),
    ('rev_description', 'Revision description', 'Initial issue — preliminary sizing basis of design', ''),
    ('author_initials', 'Author (revision table)', 'G. Pilly', ''),
    ('approved_initials', 'Approved (revision table)', 'RPSB', ''),
    ('prepared_by', 'Prepared by', 'Gangaraju Pilly', ''),
    ('reviewed_by', 'Reviewed by', 'RPSB', ''),
    ('approved_by', 'Approved by', 'Ashish Verma', ''),
    ('classification', 'Classification', 'Confidential', ''),
    ('sld_number', 'SLD drawing number', 'BESS-SLD-001', ''),
    ('sld_rev', 'SLD revision', '0', ''),
    ('degradation_tool', 'Degradation model source', 'Storlytics simulation software', 'text used in methodology'),
]
DESIGN = [
    ('battery_id', 'Battery model (ID from Battery_Library)', 'TRINA-E2-5015-H-U', 'select'),
    ('n_battery_units', 'Total battery units (containers)', 12, 'no.'),
    ('units_per_block', 'Battery units per block', 2, 'no.'),
    ('pcs_id', 'PCS / inverter (ID from PCS_Library; blank for AC-integrated battery)', 'PE-FREEMAQ-PCSM-FP4200M', 'select'),
    ('pcs_per_block', 'PCS units per block', 1, 'no.'),
    ('mvtx_id', 'Separate MV transformer (ID from PCS_Library; blank if PCS is an MV skid)', '', 'select'),
    ('blocks_per_feeder', 'Max blocks per 34.5 kV feeder (loop-in / loop-out)', 6, 'no.'),
    ('eff_dc_cable', 'DC cable efficiency', 0.996, 'p.u.'),
    ('eff_pcs', 'PCS / inverter efficiency', 0.95, 'p.u.'),
    ('eff_mvtx', 'MV transformer efficiency', 0.997, 'p.u.'),
    ('eff_mv_cable', 'MV AC cable efficiency', 0.997, 'p.u.'),
    ('eff_gsu', 'GSU efficiency', 0.99, 'p.u.'),
    ('eff_hv_line', 'HV line efficiency', 0.997, 'p.u.'),
    ('aux_text', 'Auxiliary load (as stated in Table 2)', '468 kWh/day', ''),
    ('aux_text_comment', 'Auxiliary load comment (Table 2)', 'As per Trina Elementa 2 Pro data sheet', 'V0 wording retained'),
    ('aux_per_cycle_mwh', 'Auxiliary energy deducted per discharge cycle', 12.48, 'MWh'),
    ('safety_margin', 'Safety margin', 0.03, 'p.u.'),
    ('cell_format', 'Cell format comment (Table 2)', 'Prismatic cells', ''),
    ('c_gsu', 'Table 2 comment — GSU', '', ''),
    ('c_hv', 'Table 2 comment — HV line', 'Approximate', ''),
    ('c_mvc', 'Table 2 comment — MV cable', '~0.3–1% loss', ''),
    ('c_mvtx', 'Table 2 comment — MV transformer', '~98–99% efficiency', ''),
    ('c_pcs', 'Table 2 comment — PCS', '', ''),
    ('c_dc', 'Table 2 comment — DC cable', '—', ''),
]
SOH = [100, 96.83, 95.56, 94.73, 94.01, 93.31, 92.63, 91.95, 91.27, 90.61, 89.94, 89.28, 88.63, 87.98, 87.34, 86.70, 86.06, 85.43, 84.81, 84.19, 83.57]
RTE = [72.3, 71.9, 71.7, 71.6, 71.5, 71.4, 71.4, 71.3, 71.2, 71.1, 71.0, 70.9, 70.8, 70.7, 70.6, 70.5, 70.4, 70.3, 70.2, 70.1, 70.0]

BAT_COLS = ['id', 'vendor', 'model', 'short_name', 'type', 'chemistry', 'cell', 'configuration', 'energy_kwh', 'dc_v_min', 'dc_v_max',
            'ac_kva', 'ac_kw', 'ac_voltage', 'rated_power', 'duration', 'cooling', 'cycle_life', 'aux_consumption', 'communication',
            'enclosure', 'protection', 'temp_range', 'altitude', 'dimensions', 'weight', 'fire_safety', 'corrosion', 'seismic',
            'certifications', 'datasheet_ref', 'datasheet_image', 'status',
            'nominal_voltage', 'i_nominal', 'i_max_unit', 'p_max_kw', 'c_rate', 'aux_max_kw', 'aux_detail', 'altitude_note', 'bic_detail']
BATS = [
    dict(id='TRINA-E2-5015-H-U', vendor='Trina Storage', model='Elementa 2 (TSMG5015-H-U, 0.5P)', short_name='Elementa 2', type='DC block', chemistry='LFP',
         cell='3.2 V / 314 Ah prismatic cell (TS71173204-314A)', configuration='1P416S12P — 12 racks in parallel (rack: 4 × 104S modules + HV box)', energy_kwh=5015,
         dc_v_min=1123.2, dc_v_max=1497.6, ac_kva='', ac_kw='', ac_voltage='', rated_power='2,507.5 kW max sustainable (0.5P)', duration='2 – 4 hours',
         cooling='Liquid cooling, 50% ethylene glycol (TMS: 60 kW cooling / 24 kW heating)', cycle_life='Up to 10,000 cycles (brochure; test conditions TBC)',
         aux_consumption='Max 54.3 kVA / 43.44 kW per unit (480 V ±10%, 60 Hz)', communication='CAN / Modbus TCP', enclosure='Standard 20-ft HC container',
         protection='IP55 (excl. TMS), IP67 (pack)', temp_range='−30 °C to 50 °C', altitude='≤ 2,000 m', dimensions='6,058 × 2,438 × 2,896 mm (W × D × H)', weight='42.5 ± 1.5 t',
         fire_safety='Heat & smoke sensors, fire-resistant enclosure, gas sensor & active ventilation, aerosol FSS; water-based FSS optional', corrosion='C4-M (C5-M optional)',
         seismic='Not stated in OEM documents — TBC', certifications='UL 9540 (system), UL 9540A, UL 1973 (rack), UL 60730-1; IEC 62619, IEC 62477-1, IEC 63056; EN/IEC 61000-6-2/-4; UN 38.3 / UN 3536',
         datasheet_ref='Trina Storage Elementa 2 (5 MWh) System Configuration V9.0 (11/2024) and Elementa 2 5 MWh brochure', datasheet_image='trina_elementa2_5mwh_specs.png',
         status='OEM system configuration V9.0', nominal_voltage='1,331.2 V DC', i_nominal=1884, i_max_unit=2232.4, p_max_kw=2507.5, c_rate='0.5P',
         aux_max_kw=43.44, aux_detail='Heating 36 kVA / 29 kW (10 °C); cooling 35 kVA / 28 kW (45 °C); stand-by 6.3 kVA / 5.0 kW; max 54.3 kVA / 43.44 kW',
         altitude_note='Brochure lists 1,040 – 1,497.6 V and 52 kVA max aux; System Configuration V9.0 values used',
         bic_detail='Trina BIC for 2 units: 1,760 × 995 × 2,196 mm; 2,232.4 A / 1,497.6 V max; 3,000 A fuse, 250 kA; SPD Type 2'),
    dict(id='TRINA-E2PRO-5015', vendor='Trina Storage', model='Elementa 2 Pro 5015', short_name='Elementa 2 Pro', type='DC block', chemistry='LFP',
         cell='3.2 V / 314 Ah prismatic cell', configuration='416S12P', energy_kwh=5015, dc_v_min=1123.2, dc_v_max=1497.6, ac_kva='', ac_kw='', ac_voltage='',
         rated_power='TBC', duration='2 – 8 hours', cooling='Liquid cooling', cycle_life='Up to 12,000 cycles (test conditions TBC)', aux_consumption='TBC',
         communication='CAN / Modbus TCP', enclosure='20-ft high-cube container', protection='IP55 (container), IP67 (module)',
         temp_range='−30 °C to 55 °C (derating > 50 °C)', altitude='≤ 4,000 m', dimensions='6,058 × 2,896 × 2,438 mm (W × H × D)', weight='40.5 t',
         fire_safety='Heat & smoke detection, H₂ sensor, active ventilation, aerosol suppression; deflagration panel optional', corrosion='C4 (C5 optional)',
         seismic='IEEE 693 high level (per OEM)', certifications='UL 9540, UL 9540A, UL 1973, IEC 62619, IEC 62933-5-2; NFPA 855/68/69 design',
         datasheet_ref='Trina Storage Elementa 2 Pro 5 MWh datasheet, Version 2025_A', datasheet_image='trina_elementa2pro_5015.png', status='Public datasheet — verify'),
    dict(id='SUNGROW-ST5015UX-4H-US', vendor='Sungrow', model='PowerTitan 2.0 ST5015UX-4H-US', short_name='PowerTitan 2.0', type='AC block', chemistry='LFP',
         cell='3.2 V / 314 Ah', configuration='416S12P', energy_kwh=5015, dc_v_min=1123.2, dc_v_max=1497.6, ac_kva='TBC', ac_kw='TBC', ac_voltage='TBC',
         rated_power='TBC (integrated 210 kVA PCS modules — confirm 4H rating)', duration='4 hours', cooling='Intelligent liquid cooling', cycle_life='TBC', aux_consumption='TBC',
         communication='Ethernet', enclosure='20-ft container (transformerless AC block)', protection='Type 3S', temp_range='−30 °C to 50 °C (derating > 45 °C)',
         altitude='≤ 3,000 m', dimensions='6,058 × 2,896 × 2,438 mm (W × H × D)', weight='42.0 – 42.5 t (variant TBC)',
         fire_safety='NFPA 68 vent panel, smoke & heat detectors, FACP; NFPA 69 ventilation optional', corrosion='C4', seismic='TBC',
         certifications='UL 9540, UL 9540A, UL 1973, UL 1741 SB, IEEE 1547, NFPA 855', datasheet_ref='Sungrow ST5015UX-2H/4H-US datasheet, Version 5 (2024)',
         datasheet_image='', status='Public datasheet — AC rating TBC'),
    dict(id='TESLA-MEGAPACK3-4H', vendor='Tesla', model='Megapack 3 (4-hour)', short_name='Megapack 3', type='AC block', chemistry='LFP',
         cell='TBC', configuration='TBC', energy_kwh=4826, dc_v_min='', dc_v_max='', ac_kva=1500, ac_kw=1206, ac_voltage='480 V AC (3-wire, Wye)',
         rated_power='1,206 kW / 1,500 kVA', duration='4 hours', cooling='TBC', cycle_life='TBC', aux_consumption='TBC', communication='TBC',
         enclosure='Integrated unit', protection='IP66 / NEMA 3R; IK09', temp_range='−40 °C to 50 °C', altitude='≤ 3,000 m', dimensions='8,550 × 2,100 × 2,785 mm (W × D × H)',
         weight='39,010 kg', fire_safety='TBC', corrosion='ISO 12944 C5-I / C5-M', seismic='IEEE 693-2018 (High); ICC-ES AC156',
         certifications='UL 9540, UL 9540A, UL 1973; IEEE 1547-2018 / IEEE 2800-2022 configurable', datasheet_ref='Tesla Megablock System Specification (per SunStripe V0 report)',
         datasheet_image='', status='From SunStripe V0 report — verify'),
]
PCS_COLS = ['id', 'vendor', 'model', 'short_name', 'type', 'kva_40', 'kva_50', 'mv_voltage', 'lv_voltage', 'dc_v_min', 'dc_v_max', 'dc_i_max', 'n_dc_inputs',
            'eff_max', 'eff_cec', 'pf_range', 'thd', 'frequency', 'temp_range', 'altitude', 'enclosure', 'dimensions', 'weight', 'mv_switchgear',
            'transformer', 'dc_protection', 'communication', 'certifications', 'datasheet_ref', 'status', 'dc_sc', 'datasheet_image']
PCSS = [
    dict(id='PE-FREEMAQ-PCSM-FP4200M', vendor='Power Electronics', model='FREEMAQ PCSM Gen3 FP4200M', short_name='FREEMAQ PCSM', type='MV skid', kva_40=4200, kva_50=3900,
         mv_voltage='34.5 kV ±10%', lv_voltage='TBC', dc_v_min=934, dc_v_max=1500, dc_i_max=4590, n_dc_inputs='TBC', eff_max='97.80% (incl. MV TX, preliminary)',
         eff_cec='97.51% Euroeta (incl. MV TX, preliminary)', pf_range='0.5 leading – 0.5 lagging; four-quadrant', thd='THDi < 3% (IEEE 519)', frequency='60 Hz',
         temp_range='−25 °C to 60 °C (> 50 °C derating; −35 °C option)', altitude='≤ 2,000 m (consult PE > 1,000 m)', enclosure='NEMA 3R, forced-air cooling',
         dimensions='6.5 × 2.0 × 2.2 m (W × D × H)', weight='14,000 kg', mv_switchgear='MV switchgear, 20 or 25 kA', transformer='Integral MV transformer (rating TBC)',
         dc_protection='DC switch-disconnectors; battery short-circuit disconnection on battery side; insulation monitoring', communication='Modbus TCP; PPC optional',
         certifications='UL 1741 / CSA C22.2 No. 107.1-16; UL 1741 SA & SB; IEEE 1547:2018; NEC 2020', datasheet_ref='Power Electronics FREEMAQ PCSM datasheet, Rev. 1-9 (2022-10-11)',
         status='OEM datasheet Rev. 1-9', dc_sc='250 kA (time constant 3 ms)', datasheet_image='pe_freemaq_pcsm_gen3_fp4200m.png'),
    dict(id='PE-FREEMAQ-PCSM-4200', vendor='Power Electronics', model='FREEMAQ PCSM (FP4200M series)', short_name='FREEMAQ PCSM', type='MV skid', kva_40=4200, kva_50=3900,
         mv_voltage='34.5 kV ±10% (13.8 / 12.47 kV options)', lv_voltage='TBC', dc_v_min=934, dc_v_max=1500, dc_i_max=4590, n_dc_inputs='TBC', eff_max='98.00% (incl. MV TX)',
         eff_cec='97.53% (incl. MV TX)', pf_range='0.5 leading – 0.5 lagging; four-quadrant', thd='THDi < 3% (IEEE 519)', frequency='60 Hz',
         temp_range='−40 °C to 60 °C (derating > 40 °C)', altitude='≤ 2,000 m (consult PE > 1,000 m)', enclosure='NEMA 3R', dimensions='6.5 × 2.0 × 2.3 m (W × D × H)',
         weight='14,000 kg', mv_switchgear='38 kV class (configuration TBC)', transformer='Integral MV transformer (rating TBC)',
         dc_protection='High-speed fuses; motorized DC disconnect', communication='Modbus TCP; PPC optional', certifications='UL 1741 SA/SB, IEEE 1547.1-2020, CSA C22.2 No. 107.1-16',
         datasheet_ref='Power Electronics FREEMAQ PCSM UL datasheet, V1.4.4', status='Public datasheet — verify'),
    dict(id='SUNGROW-SC5000UD-MV-US', vendor='Sungrow', model='SC5000UD-MV-US', short_name='SC5000UD-MV', type='MV skid', kva_40=5000, kva_50='TBC',
         mv_voltage='34.5 kV (0.9 kV LV)', lv_voltage='0.9 kV', dc_v_min=1300, dc_v_max=1500, dc_i_max='1,958 A × 2', n_dc_inputs=2, eff_max='98.3% (incl. transformer)',
         eff_cec='TBC', pf_range='1 leading – 1 lagging', thd='< 3% at nominal power', frequency='60 Hz', temp_range='−35 °C to 60 °C (derating > 40 °C)',
         altitude='1,000 m standard', enclosure='Type 3R', dimensions='6,058 × 2,896 × 2,438 mm (W × H × D)', weight='18,000 kg', mv_switchgear='MV load switch + fuse',
         transformer='Integral, Dy1 / Dy11, forced air + KNAN', dc_protection='DC load switch + fuse', communication='RS485, CAN, Ethernet, optical fibre',
         certifications='UL 1741 SA/SB, IEEE 1547-2018, Rule 21, CSA C22.2 No. 107.1-16', datasheet_ref='Sungrow SC5000UD-MV-US datasheet, Version 18', status='Public datasheet — verify'),
    dict(id='SMA-SCS4600-UP-S-US', vendor='SMA', model='Sunny Central Storage SCS 4600 UP-S-US', short_name='SCS 4600 UP-S', type='LV inverter', kva_40=4447, kva_50=4140,
         mv_voltage='— (separate MV transformer)', lv_voltage='690 V', dc_v_min=1003, dc_v_max=1500, dc_i_max=4750, n_dc_inputs='22 per pole (fused busbar)', eff_max='99.2%',
         eff_cec='TBC', pf_range='0.0 overexcited – 0.0 underexcited', thd='< 3% at nominal power', frequency='60 Hz', temp_range='−25 °C to 60 °C',
         altitude='1,000 m standard (2,000 m optional)', enclosure='IP54 electronics / IP34', dimensions='2,815 × 2,318 × 1,588 mm (W × H × D)', weight='< 3,700 kg',
         mv_switchgear='Separate (SMA MV solution)', transformer='Separate', dc_protection='DC load-break switch; insulation monitoring', communication='Ethernet, Modbus',
         certifications='UL 1741 SA/SB, IEEE 1547-2018, IEEE 1547.1-2020, CSA C22.2 107.1', datasheet_ref='SMA SCS2.9-4.6-UP-S-US datasheet, rev. 05/2025', status='Public datasheet — verify'),
    dict(id='TESLA-MV-ASSEMBLY-6360', vendor='Tesla', model='Megablock MV assembly (6,360 kVA)', short_name='Tesla MV assembly', type='MV transformer', kva_40=6360, kva_50='',
         mv_voltage='34.5 kV (ANSI)', lv_voltage='480 V', dc_v_min='', dc_v_max='', dc_i_max='', n_dc_inputs='', eff_max='', eff_cec='', pf_range='', thd='', frequency='60 Hz',
         temp_range='TBC', altitude='TBC', enclosure='TBC', dimensions='TBC', weight='TBC', mv_switchgear='38 kV (ANSI), 25 kA, arc-resistant; SEL-751 relay',
         transformer='6,360 kVA; 480 V → 34.5 kV; Z 8% ±10%; KNAN; less-flammable fluid', dc_protection='', communication='Field Communicator', certifications='TBC',
         datasheet_ref='Tesla Megablock System Specification (per SunStripe V0 report)', status='From SunStripe V0 report — verify'),
]
HOLDS = [
    ('H1', 'Battery-to-PCS DC connection compatibility', 'Full-power DC window, DC inputs, BIC configuration, DC fault current — battery OEM + PCS OEM'),
    ('H2', 'DC current and voltage limits', 'Max/min DC voltage and current per battery unit and per PCS input; DC cable and fuse ratings — battery OEM + PCS OEM'),
    ('H3', 'MV package interface & switching', 'RMU functions, earthing switches, interlocks, transformer rating — PCS / MV OEM'),
    ('H4', 'MV cable sizes and ampacity', 'Load basis, installation method, voltage drop, losses — design engineer'),
    ('H5', 'Feeder short-circuit rating', 'Fault levels at collector bus incl. grid, generator and BESS contributions — design engineer / utility'),
    ('H6', 'Protection coordination and relay settings', 'Protection study and settings — protection engineer'),
    ('H7', 'Grounding and earthing', 'MV system earthing, BESS earth grid, step & touch study — design engineer'),
    ('H8', 'Auxiliary power demand and supply', 'Aux loads, source, MADB / UPS ratings — battery OEM, PCS OEM, design engineer'),
    ('H9', 'Transformer and PCS temperature derating', 'Site derating vs rated power at design ambient — PCS OEM'),
    ('H10', 'PPC reactive capability and POI compliance', 'Q capability at POI, control modes, grid-code tests — PPC vendor / utility'),
    ('H11', 'Collector bus fault duty and spare bay', 'Spare bay availability, bus rating, switchgear fault duty — owner'),
    ('H12', 'POI location, metering and export limits', 'POI, combined export limit, metering ownership — utility / owner'),
    ('H13', 'Communications architecture', 'Topology, redundancy, protocols, cybersecurity — design engineer / vendors'),
    ('H14', 'Usable energy, degradation and augmentation', 'DoD, efficiency chain, SOH at end of life, augmentation — battery OEM / owner'),
]


def header(ws, cols, widths):
    ws.append(cols)
    for c in ws[ws.max_row]:
        c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', fgColor=RED); c.alignment = Alignment(vertical='center', wrap_text=True); c.border = BOX
    for i, w in enumerate(widths): ws.column_dimensions[chr(65 + i) if i < 26 else 'A' + chr(65 + i - 26)].width = w
    ws.freeze_panes = ws.cell(row=ws.max_row + 1, column=2)


def kv_sheet(wb, name, rows, title):
    ws = wb.create_sheet(name)
    ws.append([title]); ws['A1'].font = Font(bold=True, size=13, color=RED); ws.append([])
    header(ws, ['Key', 'Description', 'Value', 'Unit / notes'], [24, 58, 52, 40])
    for k, d, v, u in rows:
        ws.append([k, d, v, u])
        r = ws.max_row
        for c in ws[r]: c.border = BOX; c.alignment = Alignment(wrap_text=True, vertical='top')
        ws.cell(r, 1).font = Font(color='808080'); ws.cell(r, 3).fill = PatternFill('solid', fgColor=YEL)
    return ws


def lib_sheet(wb, name, cols, rows, title):
    ws = wb.create_sheet(name)
    ws.append([title]); ws['A1'].font = Font(bold=True, size=13, color=RED); ws.append([])
    header(ws, cols, [26] + [20] * (len(cols) - 1))
    for r in rows:
        ws.append([r.get(c, '') for c in cols])
        for c in ws[ws.max_row]: c.border = BOX; c.alignment = Alignment(wrap_text=True, vertical='top')
    for _ in range(6):
        ws.append([''] * len(cols))
        for c in ws[ws.max_row]: c.border = BOX
    return ws


def main(out):
    wb = Workbook(); ws = wb.active; ws.title = 'README'
    lines = [
        ('BESS Sizing Report — input workbook', True),
        ('Fill the yellow cells on sheets 1–3, choose the battery and PCS from the libraries, then ask Claude to generate the report.', False),
        ('', False),
        ('1_Project     — project, POI, site and document-control data', False),
        ('2_Design      — equipment selection, block arrangement, efficiencies, auxiliary load, safety margin', False),
        ('3_Degradation — annual SOH (%) from the degradation model. Optional AC RTE column is shown in Table 7 when filled.', False),
        ('4_Battery_Library / 5_PCS_Library — reusable vendor data. Add a row for a new vendor; reference it by ID on sheet 2.', False),
        ('6_Holds       — hold points listed in the report and on the SLD (edit freely).', False),
        ('', False),
        ('Battery type: "DC block" needs a PCS (MV skid or LV inverter). "AC block" has integrated inverters and needs a separate MV transformer (type "MV transformer").', False),
        ('PCS type: "MV skid" includes MV transformer + RMU. "LV inverter" needs a separate MV transformer selected in mvtx_id.', False),
        ('Library values come from public datasheets and must be verified against project-specific OEM documents.', False),
    ]
    for t, b in lines:
        ws.append([t]); ws.cell(ws.max_row, 1).font = Font(bold=b, size=13 if b else 11, color=RED if b else '000000')
    ws.column_dimensions['A'].width = 140
    kv_sheet(wb, '1_Project', PROJECT, 'Project & document data')
    d = kv_sheet(wb, '2_Design', DESIGN, 'Equipment selection, losses and margins')
    dvb = DataValidation(type='list', formula1="='4_Battery_Library'!$A$4:$A$40", allow_blank=False); d.add_data_validation(dvb); dvb.add('C4')
    dvp = DataValidation(type='list', formula1="='5_PCS_Library'!$A$4:$A$40", allow_blank=True); d.add_data_validation(dvp); dvp.add('C7'); dvp.add('C9')
    g = wb.create_sheet('3_Degradation')
    g.append(['Annual state of health (from degradation model)']); g['A1'].font = Font(bold=True, size=13, color=RED); g.append([])
    header(g, ['Year', 'SOH (%)', 'AC RTE (%) (optional, Table 7)'], [10, 14, 30])
    for y, (s, r) in enumerate(zip(SOH, RTE)):
        g.append([y, s, r])
        for c in g[g.max_row]: c.border = BOX
        g.cell(g.max_row, 2).fill = PatternFill('solid', fgColor=YEL); g.cell(g.max_row, 3).fill = PatternFill('solid', fgColor=YEL)
    lib_sheet(wb, '4_Battery_Library', BAT_COLS, BATS, 'Battery library (one row per model)')
    lib_sheet(wb, '5_PCS_Library', PCS_COLS, PCSS, 'PCS / inverter / MV transformer library (one row per model)')
    h = wb.create_sheet('6_Holds')
    h.append(['Hold points (shown in Appendix C and on the SLD)']); h['A1'].font = Font(bold=True, size=13, color=RED); h.append([])
    header(h, ['Hold', 'Item', 'Required input / responsible'], [8, 46, 90])
    for r in HOLDS:
        h.append(list(r))
        for c in h[h.max_row]: c.border = BOX; c.alignment = Alignment(wrap_text=True, vertical='top')
    wb.save(out); print('saved', out)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'BESS_Report_Input.xlsx')
