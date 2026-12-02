"""All report wording, generated from the calculated configuration (calc.Config)."""


def g(v, d=2):
    if not isinstance(v, (int, float)): return str(v)
    s = f'{v:,.{d}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


def texts(c):
    P, b, S = c.P, c.bat, c.S
    kv = g(c.kv); hv = g(c.poi_kv); mw = g(c.poi_mw); mwh = g(c.poi_mwh); dur = g(c.duration)
    pl = str(P.get('existing_plant', 'none')).lower(); pname = P.get('existing_plant_name') or 'existing plant'
    coupled = pl != 'none'
    bat = f'{b["vendor"]} {b["model"]}'; bshort = b['short_name']
    life = c.life; eol = c.eol; bol = c.bol
    arch = c.arch
    if arch == 'ac_block':
        conv_long = f'the integrated inverters of the {bshort} units'
        conv_count = f'{c.n_units} integrated inverters'
        pcs_line = f'{c.n_units} × {g(c.conv_rating * 1000, 0)} kVA (integrated)'
        mvtx_desc = (f'one {c.mvtx["vendor"]} {c.mvtx["model"]} per block' if c.mvtx else 'one MV transformer per block (rating TBC)')
        block_desc = f'{c.upb} {bshort} units with integrated inverters, an LV AC collection board and {mvtx_desc}'
    else:
        pcs = c.pcs; pshort = pcs['short_name']
        conv_long = f'{c.n_pcs} {pcs["vendor"]} {pcs["model"]} units rated {pcs["kva_40"]:,} kVA at 40 °C'
        conv_count = f'{c.n_pcs} {pshort} units'
        pcs_line = f'{c.n_pcs} × {pcs["kva_40"]:,} kVA at 40 °C'
        if arch == 'mv_skid':
            block_desc = f'{c.upb} battery units, one DC collection / battery interface cabinet (BIC) and {c.ppb} {pshort} MV package{"s" if c.ppb > 1 else ""} (PCS, {kv} kV MV transformer and RMU)'
        else:
            mv = f'{c.mvtx["vendor"]} {c.mvtx["model"]}' if c.mvtx else 'a separate MV transformer (TBC)'
            block_desc = f'{c.upb} battery units, one BIC, {c.ppb} {pshort} LV inverter{"s" if c.ppb > 1 else ""} and {mv} with RMU'
    feeders = f'{c.n_feeders} {kv} kV feeders' if c.n_feeders > 1 else f'one {kv} kV feeder'
    conn = (f'connects to the existing {kv} kV collector bus of the {pname} through {feeders} and exports through the existing generator step-up (GSU) transformer to the {hv} kV Point of Interconnection (POI)'
            if coupled else f'connects to a {kv} kV collector bus through {feeders} and a generator step-up (GSU) transformer to the {hv} kV Point of Interconnection (POI)')
    D = {}
    D['cover'] = [['Location', P['location']], ['Project Capacity', f'{mw} MW / {mwh} MWh BESS'],
                  ['Interconnection', (f'AC-coupled to existing {pname} {kv} kV collector bus; POI at {hv} kV' if coupled else f'Standalone BESS; {kv} kV collector; POI at {hv} kV')],
                  ['Project Developer', P['developer']], ['Report Reference No.', P['report_ref']], ['Report Version / Date', f'Rev {P["report_rev"]} · {P["report_date"]}'],
                  ['Related Drawing', f'{P["sld_number"]} Rev {P["sld_rev"]} — Preliminary Electrical Single-Line Diagram'], ['Prepared By', P['consultant']]]
    D['cover_sub2'] = (f'AC-coupled to the existing {pname}  ·  {kv} kV collector  ·  {hv} kV Point of Interconnection' if coupled else f'Standalone BESS  ·  {kv} kV collector  ·  {hv} kV Point of Interconnection')
    D['docctl'] = [['Client Name', P['client']], ['Consultant / Engineer', P['consultant']], ['Report Title', 'Preliminary BESS Sizing & Performance Report'],
                   ['Project Name', f'{P["project_name"]} Project'], ['Project Location', P['location']], ['Report Reference', P['report_ref']], ['Report Version', f'Rev {P["report_rev"]}'],
                   ['Report Date', P['report_date']], ['Related Drawing', f'{P["sld_number"]} Rev {P["sld_rev"]}'], ['Classification', P['classification']]]
    D['rev'] = [str(P['report_rev']), P['report_date'], f'{P["rev_description"]}, aligned to SLD {P["sld_number"]} Rev {P["sld_rev"]}', P['author_initials'], P['approved_initials']]
    D['approvals'] = [P['prepared_by'], P['reviewed_by'], P['approved_by']]
    D['exec_intro'] = [
        f'This report presents the preliminary sizing basis and lifecycle performance assessment for the {P["project_name"]} Battery Energy Storage System (BESS), a {mw} MW / {mwh} MWh storage facility in {P["location"]}. '
        f'The BESS {"is AC-coupled to the existing " + pname + ": it " if coupled else ""}{conn}. The assessment sets out the design basis, quantifies the energy-delivery cascade from the battery terminals to the POI, and evaluates the {life}-year capacity-retention trajectory against the contracted energy requirement.',
        f'The design is based on {c.n_units} {bat} {b["chemistry"]} battery units ({c.e_unit:,.0f} kWh nominal each) and {conv_long}. The plant is arranged as {c.n_blocks} identical BESS blocks, consistent with the preliminary single-line diagram {P["sld_number"]} Rev {P["sld_rev"]}.']
    D['keyparams'] = [['Rated power at POI', f'{mw} MW'], ['Rated energy at POI', f'{mwh} MWh'], ['POI voltage', f'{hv} kV'], ['Duration', f'{dur}-hour'], ['Power factor', g(c.pf)],
                      ['Battery technology', f'{bat} ({b["chemistry"]})'], ['Installed energy (beginning of life)', f'{c.e_total:,.2f} MWh'], ['System count', f'{c.n_units} {bshort}'],
                      ['Evaluated design life', f'{life} years'], [f'Net energy at POI, Year {life}', f'{eol["netm"]:.2f} MWh ({eol["soh"]:.2f}% SOH)']]
    meet = (f'above the {mwh} MWh contractual requirement throughout the evaluated design life' if c.meets
            else f'**below the {mwh} MWh requirement from Year {next(r["year"] for r in c.rows if r["netm"] < c.poi_mwh)}** — additional energy or augmentation is required')
    D['findings'] = [
        f'The facility comprises **{c.n_units} {bat}** units in **{c.n_blocks} BESS blocks**. Each block has {block_desc}. Installed beginning-of-life energy is **{c.e_total:,.2f} MWh** and installed AC capacity is **{g(c.s_total)} MVA** ({pcs_line}).',
        f'The blocks are connected by **{feeders} in a loop-in / loop-out arrangement**, each normally open at its last block so that it operates as a single-ended radial circuit.',
        f'The installed AC capacity ({g(c.s_total)} MVA) {"is well above" if c.s_total > c.s_poi else "is compared with"} the {mw} MW POI requirement. The **Power Plant Controller (PPC) limits BESS export at the POI to {mw} MW**' + (f'; at that operating point each converter runs at about {c.load_pct:.0f}% of its rating.' if c.load_pct else '.'),
        f'After DC-cable, PCS, MV-transformer, MV-cable, GSU and HV-line losses plus auxiliary consumption, the modelled **net Year-{bol["year"]} energy at the POI is {bol["netm"]:.2f} MWh** (including the {g(c.margin * 100)}% safety margin).',
        f'Applying the {life}-year degradation profile, the system retains **{eol["netm"]:.2f} MWh at the POI at Year {life} ({eol["soh"]:.2f}% SOH)**, {meet}.']
    if c.dc:
        dc = c.dc
        ok = 'lies within' if dc['ok_window'] else ('is **not within**' if dc['ok_window'] is False else 'is to be compared with')
        D['findings'].append(f'The battery DC voltage window ({g(dc["bmin"], 1)}–{g(dc["bmax"], 1)} V) {ok} the {c.pcs["short_name"]} DC input range ({g(dc["pmin"], 0)}–{g(dc["pmax"], 0)} V), based on public datasheets. Full-power window, DC current limits and the MV package configuration are to be confirmed by the OEMs.')
    D['findings'].append(f'Product certifications per OEM datasheets — battery: {b["certifications"]}' + (f'; PCS: {c.pcs["certifications"]}' if arch != 'ac_block' else '') + '. Plant-level compliance with NFPA 855, NEC Article 706 and IEEE 2800 is to be demonstrated during detailed design.')
    D['s11'] = [f'This report documents the design basis, assumptions, and technical justification for the sizing of the {P["project_name"]}. It summarizes the design philosophy, defines the loss and efficiency assumptions used in the lifecycle energy model, and presents the resulting capacity retention and POI energy availability over a {life}-year horizon. The report is intended to support conceptual sizing, technology evaluation, and early-stage design development.',
                f'The electrical arrangement described in this report is consistent with the preliminary single-line diagram {P["sld_number"]} Rev {P["sld_rev"]}. Items that the SLD identifies as hold points requiring OEM confirmation or detailed engineering are listed in Appendix C.']
    conv_sent = ('' if arch == 'ac_block' else f' and the {c.pcs["vendor"]} {c.pcs["model"]} power conversion system')
    D['s12'] = [f'The capacity sizing uses the {bat} battery unit{conv_sent} as the design basis. The {bshort} is a liquid-cooled {b["chemistry"]} system ({b["cell"]}) listed to {b["certifications"]}.'
                + (f' The {c.pcs["short_name"]} integrates the PCS, the {kv} kV MV transformer and the MV switchgear on one skid, so no separate block transformer is required.' if arch == 'mv_skid' else ''),
                'The selected products are commercially deployed and have published specifications and certification packages. This gives a credible, auditable basis of design for near-term layout and POI sizing. OEM data in this report is taken from public datasheets (Section 3) and must be confirmed against project-specific OEM documentation.']
    D['table1'] = [['Project Name', P['project_name']], ['Location', P['location']], ['Site Coordinates (Lat / Long)', P['coordinates']], ['Site Area', P['site_area']],
                   ['Substation / POI Voltage Level', f'{hv} kV'], ['Primary Application', P['primary_application']], ['Secondary Application', P['secondary_application']],
                   ['POI Power Requirement', f'{mw} MW'], ['POI Energy Requirement', f'{mwh} MWh'], ['Installed Energy (Beginning of Life)', f'{c.e_total:,.2f} MWh'],
                   ['Power Factor Requirement', g(c.pf)], ['Design Ambient Temperature', P['design_ambient']], ['Temperature Range', P['temp_range']], ['Site Altitude', P['altitude']]]
    D['s13_after'] = 'Table 1 establishes the baseline POI targets against the installed system capacity and serves as the foundational reference for the technical and performance modelling presented in this report.'
    if arch == 'ac_block':
        s14a = f'The BESS consists of {c.n_units} {bat} units with integrated inverters, {c.n_blocks} MV transformers with RMUs, and the associated balance of plant, controls and auxiliary systems. The plant is arranged as {c.n_blocks} identical blocks (Figure 1). In each block, {c.upb} battery units connect through an LV AC collection board to {mvtx_desc}.'
    else:
        s14a = (f'The BESS consists of {c.n_units} {bat} battery units, {c.n_blocks} DC collection / battery interface cabinets (BIC), {conv_long}, and the associated balance of plant, controls and auxiliary systems. '
                f'The plant is arranged as {c.n_blocks} identical blocks (Figure 1). In each block, {c.upb} battery units feed one BIC, which connects to the DC input of the {c.pcs["short_name"]}.'
                + (f' Each {c.pcs["short_name"]} package contains the inverter, the {kv} kV MV transformer and a loop-in / loop-out ring main unit (RMU).' if arch == 'mv_skid' else f' Each block has a separate {kv} kV MV transformer and RMU.'))
    D['s14'] = [s14a,
                f'The block RMUs are connected by {feeders} in a loop-in / loop-out arrangement ({", ".join(str(n) for n in c.feeder_blocks)} blocks). Each feeder starts at a new feeder circuit breaker on the {"existing " if coupled else ""}{kv} kV collector bus and ends normally open at its last block, so it operates as a single-ended radial circuit, not a ring. '
                + (f'BESS and {pname} energy combine on the collector bus and are stepped up to {hv} kV by the existing GSU for export at the POI.' if coupled else f'Energy is stepped up to {hv} kV by the GSU for export at the POI.'),
                f'A Power Plant Controller (PPC) measures active and reactive power at the POI and dispatches the converters, so that BESS export at the POI is limited to {mw} MW even though {g(c.s_total)} MVA of AC capacity is installed. An Energy Management System (EMS) schedules the {mwh} MWh / {dur}-hour discharge and manages state of charge. The design will be developed to the U.S. codes and standards listed in Section 7.']
    D['fig1_cap'] = f'{P["project_name"]} system architecture — {c.n_blocks} BESS blocks on {feeders}, connected to the {kv} kV collector bus and {hv} kV POI.'
    D['s21'] = 'The lifecycle energy model applies the performance parameters and stage-wise loss factors summarized in Table 2. These conservative boundary conditions, spanning electrochemical characteristics and balance-of-plant electrical losses, govern the net-energy-delivery analysis at the POI.'
    e = c.eff; p = lambda v: f'{v * 100:.2f}%'
    D['table2'] = [['Battery Chemistry', f'Lithium-Ion {b["chemistry"]}', S.get('cell_format', '')], ['EoL Capacity Retention', f'{eol["netm"]:.2f} MWh', f'{eol["soh"]:.2f} % SOH at Year {life}'],
                   ['GSU Efficiency', p(e['eff_gsu']), S.get('c_gsu', '')], ['HV line Efficiency', p(e['eff_hv_line']), S.get('c_hv', '')], ['MV AC Cable Efficiency', p(e['eff_mv_cable']), S.get('c_mvc', '')],
                   ['MV Transformer Efficiency', p(e['eff_mvtx']), S.get('c_mvtx', '')], ['PCS / Inverter Efficiency', p(e['eff_pcs']), S.get('c_pcs', '')], ['DC Cable Efficiency', p(e['eff_dc_cable']), S.get('c_dc', '')],
                   ['Auxiliary Load', S.get('aux_text', ''), S.get('aux_text_comment', '')], ['Safety Margin', p(c.margin), '']]
    D['s21_after'] = []
    if arch != 'ac_block' and c.pcs.get('eff_max'):
        D['s21_after'].append(f'The PCS efficiency of {e["eff_pcs"] * 100:.1f}% is the planning value used in the model. The {c.pcs["short_name"]} OEM datasheet quotes a maximum efficiency of {c.pcs["eff_max"]}' + (f' and a weighted efficiency of {c.pcs["eff_cec"]}' if c.pcs.get('eff_cec') and 'TBC' not in str(c.pcs['eff_cec']) else '') + '. As the datasheet values include the MV transformer, the model (PCS and MV transformer applied separately) is conservative; the margin may be released once project-specific OEM loss data is available.')
    if b.get('aux_max_kw') not in ('', None):
        ak = float(b['aux_max_kw']); tot = ak * c.n_units / 1000
        hrs = c.aux / tot if tot else 0
        D['s21_after'].append(f'The {b["vendor"]} OEM documentation ({b["datasheet_ref"]}) gives the {bshort} auxiliary power as {b["aux_detail"]}. For {c.n_units} units the maximum auxiliary demand is {tot * 1000:,.0f} kW; '
                              f'over a {dur}-hour discharge this is {tot * c.duration:.2f} MWh. The per-cycle deduction of {c.aux:.2f} MWh used in Table 8 is equivalent to about {hrs:.0f} hours at maximum auxiliary demand and is therefore conservative. The auxiliary-load basis is to be confirmed (hold point H8).')
    elif 'TBC' in str(b.get('aux_consumption', 'TBC')):
        D['s21_after'].append(f'The {bshort} public datasheet does not state an auxiliary consumption figure. The auxiliary load and the per-cycle auxiliary deduction of {c.aux:.2f} MWh applied in Table 8 are to be confirmed against {b["vendor"]} project-specific data (hold point H8).')
    D['s22'] = [f'The capacity-degradation curve was developed using a hybrid approach: {P.get("degradation_tool")} was used to generate the electrochemical aging profile of the cells, and SunStripe’s stage-wise efficiency assumptions were integrated to produce the lifecycle energy trajectory. Net usable energy at the POI is derived by applying the one-way discharge energy cascade (Section 4.2) to the degraded battery energy at each annual step, then deducting auxiliary consumption and applying a conservative safety margin.',
                f'The analysis considers one {dur}-hour discharge at the {mw} MW POI limit. Converter loading is set by the PPC export limit, not by the installed {g(c.s_total)} MVA AC capacity.']
    D['s23'] = [f'The design references the U.S. installation codes and product-safety standards listed in Section 7. As the plant is transmission-connected at {hv} kV, ride-through and interconnection performance will be configured to IEEE 2800-2022 and the utility’s interconnection requirements; IEEE 2800 conformance of the selected converters is to be confirmed with the OEM.']
    refs = [b['datasheet_ref']] + ([c.pcs['datasheet_ref']] if arch != 'ac_block' else []) + ([c.mvtx['datasheet_ref']] if c.mvtx else [])
    D['s3_title'] = f'3   Technology Basis — {bshort}' + (f' & {c.pcs["short_name"]}' if arch != 'ac_block' else '')
    D['s3'] = [f'This section summarizes the OEM data relevant to sizing and interconnection, taken from: {"; ".join(refs)}. Values marked TBC are not stated in these documents and are to be confirmed by the OEMs.']
    src = b.get('status') or 'OEM datasheet'
    D['table3_title'] = f'{bat} battery unit ratings'
    D['table3'] = [['Battery chemistry / cell', f'{b["chemistry"]}, {b["cell"]}', src], ['Battery configuration', str(b['configuration']), src], ['Nominal energy', f'{c.e_unit:,.0f} kWh per unit', src],
                   ['DC voltage range', f'{g(b["dc_v_min"], 1)} – {g(b["dc_v_max"], 1)} V' if b['dc_v_min'] != '' else 'TBC', src], ['Typical duration', str(b['duration']), src],
                   ['Rated power / maximum C-rate', str(b['rated_power']), src], ['Cooling', str(b['cooling']), src], ['Cycle life', str(b['cycle_life']), src],
                   ['Auxiliary consumption', str(b['aux_consumption']), src], ['Communication', str(b['communication']), src], ['Quantity (this project)', f'{c.n_units} units — {c.e_total:,.2f} MWh nominal', 'Project basis']]
    extra = []
    if b.get('nominal_voltage'): extra.append(['Nominal DC voltage', str(b['nominal_voltage']), src])
    if b.get('i_nominal'): extra.append(['Nominal / max sustainable DC current', f'{g(b["i_nominal"], 1)} A / {g(b["i_max_unit"], 1)} A' + (f' ({b["c_rate"]} @ 2.7 V/cell)' if b.get('c_rate') else ''), src])
    if b.get('p_max_kw'): extra.append(['Max sustainable charge / discharge power', f'{g(b["p_max_kw"], 1)} kW per unit ({b.get("c_rate") or "C-rate TBC"})', src])
    if b.get('aux_detail'): extra.append(['Auxiliary power (480 V)', str(b['aux_detail']), src])
    if b.get('altitude_note'): extra.append(['Note', str(b['altitude_note']), 'Document comparison'])
    if extra:
        t = {r[0]: r for r in D['table3']}
        ex = {r[0]: r for r in extra}
        order = ['Battery chemistry / cell', 'Battery configuration', 'Nominal energy', 'Nominal DC voltage', 'DC voltage range', 'Nominal / max sustainable DC current',
                 'Max sustainable charge / discharge power', 'Typical duration', 'Cooling', 'Cycle life', 'Auxiliary power (480 V)', 'Communication', 'Quantity (this project)', 'Note']
        D['table3'] = [ex.get(k) or t.get(k) for k in order if (ex.get(k) or t.get(k))]
    if arch == 'ac_block':
        D['table3'].insert(5, ['AC rating (integrated inverter)', f'{b["ac_kva"]} kVA / {b["ac_kw"]} kW; {b["ac_voltage"]}', src])
    conv = c.pcs if arch != 'ac_block' else c.mvtx
    D['table4_title'] = (f'{c.pcs["vendor"]} {c.pcs["model"]} ratings' if arch != 'ac_block' else (f'{c.mvtx["vendor"]} {c.mvtx["model"]} ratings' if c.mvtx else 'MV transformer ratings (TBC)'))
    if conv:
        s2 = conv.get('status') or 'OEM datasheet'
        D['table4'] = [['Model', f'{conv["vendor"]} {conv["model"]}', s2], ['Type', str(conv['type']), s2], ['AC power', f'{g(conv["kva_40"], 0)} kVA at 40 °C' + (f'; {g(conv["kva_50"], 0)} kVA at 50 °C' if conv.get('kva_50') not in ('', None) else ''), s2],
                       ['MV / LV voltage', f'{conv["mv_voltage"]} / {conv["lv_voltage"]}', s2], ['Frequency', str(conv['frequency']), s2]]
        if conv['type'].lower() != 'mv transformer':
            D['table4'] += [['DC voltage range', f'{g(conv["dc_v_min"], 0)} – {g(conv["dc_v_max"], 0)} V', s2], ['Maximum DC current', f'{g(conv["dc_i_max"], 0)} A' if isinstance(conv['dc_i_max'], (int, float)) else str(conv['dc_i_max']), s2],
                            ['Power factor / reactive', str(conv['pf_range']), s2], ['Efficiency', f'Max {conv["eff_max"]}; {conv["eff_cec"]}', s2], ['Current harmonics', str(conv['thd']), s2],
                            ['DC protection', str(conv['dc_protection']), s2]]
            if conv.get('dc_sc'): D['table4'].insert(7, ['Max DC short-circuit current', str(conv['dc_sc']), s2])
            D['table4'].insert(3, ['Operating temperature / derating', str(conv['temp_range']), s2])
        D['table4'] += [['MV switchgear', str(conv['mv_switchgear']), s2], ['Transformer', str(conv['transformer']), s2], ['Communication / control', str(conv['communication']), s2],
                        ['Quantity (this project)', f'{c.n_pcs if arch != "ac_block" else c.n_blocks} units', 'Project basis']]
    else:
        D['table4'] = [['MV transformer', 'TBC — select mvtx_id on the input sheet', 'TBC']]
    D['table5_h'] = ['Specification', bshort, conv['short_name'] if conv else 'MV equipment']
    cv = (lambda k: str(conv.get(k, 'TBC')) if conv else 'TBC')
    D['table5'] = [['Enclosure', str(b['enclosure']), cv('enclosure')], ['Degree of protection', str(b['protection']), cv('enclosure')], ['Operating temperature', str(b['temp_range']), cv('temp_range')],
                   ['Maximum altitude', str(b['altitude']), cv('altitude')], ['Dimensions', str(b['dimensions']), cv('dimensions')], ['Weight', str(b['weight']), cv('weight')],
                   ['Fire safety', str(b['fire_safety']), 'Not applicable'], ['Corrosion class', str(b['corrosion']), 'TBC'], ['Seismic', str(b['seismic']), 'TBC'], ['Cooling', str(b['cooling']), ('Forced-air cooling' if 'forced' in cv('enclosure').lower() else 'TBC')]]
    import re as _re
    _alt = _re.findall(r'[0-9][0-9,]*', str(P['altitude'])); _alt = float(_alt[0].replace(',', '')) if _alt else None
    _tmax = _re.findall(r'(-?[0-9]+)\s*°C', str(P['temp_range']).replace('−', '-')); _tmax = max(map(float, _tmax)) if _tmax else None
    ok_site = (_alt is not None and _alt <= 1000) and (_tmax is not None and _tmax <= 40)
    D['s33_after'] = (f'The site conditions in Table 1 ({P["altitude"]} altitude, {P["temp_range"]}) ' + ('fall within the operating ranges of both products and below the 1,000 m altitude at which converter derating must be reviewed. ' if ok_site else 'are to be checked against the operating ranges above. ')
                      + f'Converter ratings are quoted at 40 °C; site-specific derating is to be confirmed with the OEM (hold point H9).')
    if c.dc:
        dc = c.dc
        D['s34_title'] = '3.4   Battery–PCS Interface & MV Package Summary'
        D['s34'] = 'Table 6 checks the battery-to-PCS DC interface and summarizes the MV equipment of each block, as shown on the SLD.'
        win = ('Battery window within PCS range. Full-power window to be confirmed (H1)' if dc['ok_window'] else ('NOT COMPATIBLE — battery window outside PCS DC range (H1)' if dc['ok_window'] is False else 'TBC (H1)'))
        D['table6'] = [['DC voltage window', f'{g(dc["bmin"], 1)} – {g(dc["bmax"], 1)} V', f'{g(dc["pmin"], 0)} – {g(dc["pmax"], 0)} V', win],
                       ['Maximum DC voltage', f'{g(dc["bmax"], 1)} V', f'{g(dc["pmax"], 0)} V', (f'Within limit; {dc["pmax"] - dc["bmax"]:.1f} V margin (H2)' if dc['bmax'] <= dc['pmax'] else 'EXCEEDS PCS limit (H2)')],
                       ['PCS DC current at rated output, minimum battery voltage', f'≈ {dc["i_rated"]:,.0f} A (indicative)', (f'{dc["imax"]:,.0f} A' if dc['imax'] else str(dc['imax_txt'])),
                        (f'Within limit (PF 1.0, η {dc["eff"] * 100:.1f}%) (H2)' if dc['i_ok'] else ('EXCEEDS PCS limit (H2)' if dc['i_ok'] is False else 'Compare per DC input (H2)'))],
                       ['DC current at POI operating point', f'≈ {dc["i_op"]:,.0f} A per PCS', (f'{dc["imax"]:,.0f} A' if dc['imax'] else str(dc['imax_txt'])), 'For information'],
                       *([['Battery max sustainable DC current per PCS', f'{g(dc["units_per_pcs"], 0)} × {g(b["i_max_unit"], 1)} A = {dc["i_batt"]:,.1f} A', (f'{dc["imax"]:,.0f} A' if dc['imax'] else str(dc['imax_txt'])),
                          (f'Within limit; {dc["imax"] - dc["i_batt"]:,.0f} A ({(dc["imax"] - dc["i_batt"]) / dc["imax"] * 100:.1f}%) margin (H2)' if dc['i_batt_ok'] else 'EXCEEDS PCS limit — PCS must limit battery current (H2)')]] if dc.get('i_batt') else []),
                       *([['Battery max sustainable power per PCS', f'{g(dc["units_per_pcs"], 0)} × {g(b["p_max_kw"], 1)} kW = {dc["p_batt"]:,.0f} kW', f'{c.pcs["kva_40"]:,} kVA', ('Battery not limiting at PCS rating' if dc['p_batt_ok'] else 'Battery limits block power below PCS rating')]] if dc.get('p_batt') else []),
                       *([['Battery interface cabinet (BIC)', str(b['bic_detail']), f'PCS DC SC: {c.pcs.get("dc_sc") or "TBC"}', 'One BIC per block matches the 2-unit block; fuse breaking capacity to be coordinated with PCS DC fault level (H1, H2)']] if b.get('bic_detail') else []),
                       ['Battery units per PCS', f'{g(dc["units_per_pcs"], 0)} (via one BIC)', f'DC inputs: {c.pcs["n_dc_inputs"] or "TBC"}', 'BIC configuration to be confirmed (H1)'],
                       ['MV transformer', f'≥ {g(c.s_block)} MVA, {kv} kV / LV', 'Integral to PCS skid' if arch == 'mv_skid' else (f'{c.mvtx["kva_40"]:,} kVA' if c.mvtx else 'TBC'), 'Rating, impedance and vector group TBC (H3, H9)'],
                       ['MV switchgear (RMU)', '2 × line switch + 1 × transformer protection', str(c.pcs['mv_switchgear']), 'Loop-in / loop-out configuration to be confirmed (H3)'],
                       ['Auxiliary supply', 'Block aux distribution', 'TBC', 'Source and rating TBC (H8)']]
        D['s34_after'] = ('On the OEM data the battery and PCS are electrically compatible: the battery voltage window lies within the PCS DC range and the combined battery current per PCS is within the PCS DC current rating. ' if dc['ok_window'] and dc['i_ok'] is not False and dc.get('i_batt_ok') is not False else
                          '**On the public data the battery and PCS are NOT fully compatible — see Table 6.** ') + 'The DC interface, protection coordination between battery-side and PCS-side DC devices, and the RMU configuration remain hold points for OEM confirmation.'
    else:
        D['s34_title'] = '3.4   Block AC Interface & MV Package Summary'
        D['s34'] = 'Table 6 summarizes the AC interface of each block, as shown on the SLD.'
        D['table6'] = [['Battery units per block', f'{c.upb}', f'{g(c.s_block)} MVA per block', 'Integrated inverters (AC block)'],
                       ['MV transformer', f'≥ {g(c.s_block)} MVA', f'{c.mvtx["kva_40"]:,} kVA' if c.mvtx else 'TBC', ('Rating adequate' if c.mvtx and c.mvtx['kva_40'] / 1000 >= c.s_block else 'Check rating') + ' (H3, H9)'],
                       ['LV AC collection', 'Per block', 'TBC', 'Rating and protection TBC (H3)'], ['Auxiliary supply', 'Block aux distribution', 'TBC', 'Source and rating TBC (H8)']]
        D['s34_after'] = 'The LV AC collection, MV transformer and RMU configuration remain hold points for OEM confirmation.'
    D['s41'] = f'Battery capacity degrades over the operating life. The degradation profile derived for this assessment (Section 2.2) gives a remaining state of health of approximately {eol["soh"]:.2f}% at Year {life}. For this preliminary report, the beginning-of-life capacity is sized so that the energy requirement at the POI is {"met" if c.meets else "assessed"} throughout the {life}-year design life.'
    D['t7'] = [[str(r['year']), f'{r["soh"]:.2f}%', (f'{r["rte"]:.1f}%' if r['rte'] is not None else '—'), f'{r["net"]:.2f}', f'{r["stages"][-1]:.2f}', f'{r["netm"]:.2f}'] for r in c.rows]
    D['t8'] = [[str(r['year']), f'{r["soh"]:.2f}%'] + [f'{v:.2f}' for v in r['stages']] + [f'{r["aux"]:.2f}', f'{r["net"]:.2f}', f'{r["netm"]:.2f}'] for r in c.rows]
    D['fig3_cap'] = f'{life}-year battery State-of-Health (SOH) degradation profile, with beginning- and end-of-life reference points.'
    D['fig4_cap'] = f'Projected usable energy at the POI over {life} years, showing the safety-margin reserve and the {mwh} MWh contractual requirement.'
    D['fig5_cap'] = f'Year-{bol["year"]} & Year-{life} energy flows through the BESS components.'
    D['s42'] = [f'The one-way discharge energy flow traces the degraded battery energy through each item of plant equipment — DC cabling, converters, MV transformers, {kv} kV feeder cables, GSU and HV line — to the net energy delivered at the POI. Figure 5 presents the Year-{bol["year"]} and Year-{life} energy flows; Table 8 gives the full annual schedule. At Year {life}, the system delivers a net {eol["netm"]:.2f} MWh at the POI against an installed beginning-of-life battery energy of {c.e_total:,.2f} MWh.']
    D['s42_after'] = [f'Table 8 shows that, after cumulative stage losses and auxiliary consumption, the end-of-life net energy at the POI (Year {life}) is {eol["netm"]:.2f} MWh, ' + ('satisfying' if c.meets else '**not satisfying**') + f' the {mwh} MWh requirement.']
    if c.load_pct:
        D['s42_after'].append(f'At the POI operating point each converter delivers about {c.p_conv:.2f} MW, roughly {c.load_pct:.0f}% of its {g(c.conv_rating)} MVA rating, so the energy cascade is not limited by converter capacity.' if c.load_pct < 100 else f'**At the POI operating point the converters would be loaded to {c.load_pct:.0f}% — converter capacity is insufficient.**')
    D['s5'] = f'Table 9 summarizes the electrical parameters at the POI, at the {kv} kV collector and at converter level. Converter-level values are the share of the POI requirement carried by each of the {c.n_conv} converters, grossed up for the downstream losses in Table 2 (combined efficiency {c.eta_down * 100:.2f}%).'
    D['table9'] = [['Voltage at POI', 'kV', hv], ['Active power required at POI (discharge)', 'MW', mw], ['Power factor required at POI', '—', g(c.pf)],
                   [f'Apparent power at POI ({mw} MW, PF {g(c.pf)})', 'MVA', f'{c.s_poi:.2f}'], [f'Reactive power at POI (PF {g(c.pf)})', 'MVAr', f'± {c.q_poi:.2f}'],
                   [f'Current at POI ({hv} kV)', 'A', f'{c.I(c.s_poi, c.poi_kv):.1f}'], ['MV collector voltage', 'kV', kv], [f'Equivalent current at {kv} kV ({c.s_poi:.2f} MVA)', 'A', f'{c.I(c.s_poi):.1f}'],
                   ['Number of converters', '—', str(c.n_conv)], ['Converter rating, each (at 40 °C)', 'MVA', g(c.conv_rating, 3)], ['Aggregate installed AC rating', 'MVA', g(c.s_total)],
                   [f'Rated current at {kv} kV, {g(c.s_total)} MVA', 'A', f'{c.i_total:.1f}'], ['Active power at converter level (each)', 'MW', f'{c.p_conv:.2f}'],
                   ['Reactive power at converter level (each, before reactive losses)', 'MVAr', f'{c.q_conv:.2f} (TBC)'], ['Converter loading at POI operating point', '%', f'≈ {c.load_pct:.0f}' if c.load_pct else 'TBC'],
                   ['Converter power factor capability (datasheet)', '—', str(c.pcs['pf_range']) if arch != 'ac_block' else 'TBC']]
    if arch != 'ac_block' and c.pcs.get('kva_50') not in ('', None):
        D['table9'].insert(10, ['Converter rating, each (at 50 °C)', 'MVA', g(float(c.pcs['kva_50']) / 1000, 3) if isinstance(c.pcs['kva_50'], (int, float)) else str(c.pcs['kva_50'])])
    if c.dc:
        D['table9'].append(['DC current per PCS at POI operating point (min. battery voltage)', 'A', f'≈ {c.dc["i_op"]:,.0f}'])
        D['table9'].append(['PCS maximum DC continuous current (datasheet)', 'A', g(c.dc['imax'], 0) if c.dc['imax'] else str(c.dc['imax_txt'])])
    D['s5_after'] = [f'**Export control.** The PPC closes the loop on the POI measurement and curtails the converter setpoints so that BESS discharge at the POI does not exceed {mw} MW. The {g(c.s_total)} MVA installed AC capacity is not export capability.'
                     + (f' The combined {pname} + BESS export limit and the coordination between the BESS PPC and the existing plant controls are to be confirmed with the utility (hold points H10, H12).' if coupled else ' The export limit is to be confirmed with the utility (hold points H10, H12).'),
                     *([f'**PCS operating envelope.** The {c.pcs["short_name"]} is rated {c.pcs["kva_40"]:,} kVA at 40 °C and {c.pcs["kva_50"]:,} kVA at 50 °C (operating range {c.pcs["temp_range"]}). At the {P["design_ambient"]} design ambient the converters operate at about {c.load_pct:.0f}% of rating, so derating does not constrain the {mw} MW POI requirement. Each PCS draws about {c.dc["i_op"]:,.0f} A DC at minimum battery voltage against a {g(c.dc["imax"], 0) if c.dc["imax"] else c.dc["imax_txt"]} A continuous rating.'] if (c.dc and c.load_pct and isinstance(c.pcs.get('kva_50'), (int, float))) else []),
                     f'**Reactive power.** Meeting PF {g(c.pf)} at the POI requires about {c.q_poi:.2f} MVAr, i.e. about {c.q_conv:.2f} MVAr per converter before the reactive losses of the MV transformers, {kv} kV cables and GSU. Reactive capability at the POI is to be confirmed by load-flow study (H10).']
    D['s61'] = [f'The energy storage facility uses a standardized, modular architecture based on {bat} battery units. The facility comprises {c.n_units} battery units, each with a nominal energy capacity of {c.e_unit:,.0f} kWh ({c.e_total:,.2f} MWh in total).',
                f'Each BESS block groups {block_desc}. The complete facility consists of {c.n_blocks} blocks connected to the {kv} kV collector system by {feeders}.']
    D['table10'] = [['Battery units', f'{c.n_units} × {bat} ({c.e_unit:,.0f} kWh each; {c.e_total:,.2f} MWh total)']]
    if arch != 'ac_block':
        D['table10'] += [['DC collection / BIC', f'{c.n_blocks} (one per block)'], [f'PCS — {c.pcs["vendor"]} {c.pcs["short_name"]}', f'{c.n_pcs} × {c.pcs["kva_40"]:,} kVA at 40 °C ({g(c.s_total)} MVA total)']]
    else:
        D['table10'] += [['Integrated inverters', f'{c.n_units} × {b["ac_kva"]} kVA ({g(c.s_total)} MVA total)']]
    D['table10'] += [['MV transformers', f'{c.n_blocks} ' + ('(integral to PCS skid, ' + kv + ' kV)' if arch == 'mv_skid' else (f'× {c.mvtx["model"]}' if c.mvtx else '(rating TBC)'))],
                     ['MV switchgear (RMU)', f'{c.n_blocks} (loop-in / loop-out)'], ['BESS blocks', str(c.n_blocks)],
                     [f'{kv} kV BESS feeders', f'{c.n_feeders} (loop-in / loop-out; normally open at last block)'], ['Feeder circuit breakers at collector bus', f'{c.n_feeders}'], ['Plant controls', '1 × PPC, 1 × EMS']]
    D['s62'] = f'Table 11 shows the composition of each BESS block and the plant totals. All {c.n_blocks} blocks are identical.'
    D['table11'] = [['Battery units', str(c.upb), str(c.n_units)], ['Installed energy, nominal (MWh)', f'{c.e_block:,.2f}', f'{c.e_total:,.2f}']]
    if arch != 'ac_block':
        D['table11'] += [['DC collection / BIC', '1', str(c.n_blocks)], [f'{c.pcs["short_name"]}', str(c.ppb), str(c.n_pcs)]]
    D['table11'] += [['AC rating at 40 °C (MVA)', g(c.s_block, 3), g(c.s_total)], [f'Rated current at {kv} kV (A)', f'{c.i_block:.1f}', f'{c.i_total:.1f}'],
                     ['Share of POI requirement', f'{c.poi_mw / c.n_blocks:.2f} MW / {c.poi_mwh / c.n_blocks:.2f} MWh', f'{mw} MW / {mwh} MWh']]
    D['s63'] = [f'The blocks are connected by {feeders}. Each block RMU has an incoming and an outgoing line switch (loop-in / loop-out) and a transformer protection function. Each feeder starts at a new feeder circuit breaker on the {kv} kV collector bus, runs through its blocks and ends at the outgoing line switch of its last block, which is normally open. There is no return connection to the collector bus, so each feeder is a single-ended radial circuit and not a ring.',
                'Feeder protection will include phase and earth overcurrent and breaker-failure functions, with directional, voltage and frequency elements as required by the protection study; no settings are defined at this stage. Metering comprises the POI revenue meter, a PPC measurement point at the POI and a BESS feeder check meter.',
                'Because each feeder is loop-in / loop-out, the cable section nearest the collector bus carries the current of all blocks on that feeder (Table 12).']
    D['table12'] = []
    for f, n in enumerate(c.feeder_blocks):
        for i in range(n):
            k = n - i
            D['table12'].append([f'BF{f + 1:02d} / MVC-{i:02d}', 'Collector bus → Block 1' if i == 0 else f'Block {i} → Block {i + 1}', str(k), f'{k * c.s_block:.2f}', f'{c.I(k * c.s_block):.1f}'])
    D['s63_after'] = 'Cable sizing basis — installed rating or PPC-limited operation, including charging — is a design decision for detailed engineering, together with ampacity, voltage drop and short-circuit withstand (SLD hold points H4, H5). The availability and rating of the collector bus bays and the fault duty of the switchgear are to be verified (H11).'
    D['s64'] = [f'**Battery management:** each battery unit has its own BMS, which reports state of charge, state of health, voltage, current, temperature and charge/discharge limits to the converters and EMS ({b["communication"]} per OEM).',
                '**Converter control:** each converter receives active and reactive power setpoints from the PPC over the BESS fibre network.',
                f'**PPC:** closed-loop control of BESS active and reactive power at the POI, enforcing the {mw} MW export limit and the PF / voltage control mode required by the utility.',
                f'**EMS:** dispatch scheduling for the {mwh} MWh / {dur}-hour discharge, state-of-charge management, data historian and reporting.',
                '**SCADA and utility interface:** status and protection signals from the feeder and block relays, and telemetry and dispatch to the utility; protocols TBC (H12, H13).',
                '**Auxiliary supply:** each block has an auxiliary LV distribution board for battery HVAC, BMS, fire detection and converter auxiliaries. A BESS main auxiliary board and UPS supply the control, protection and communications systems. The auxiliary source and ratings are TBC (H8).']
    D['s65'] = f'Figure 6 reproduces the preliminary single-line diagram {P["sld_number"]} Rev {P["sld_rev"]} at reduced scale. The A3 drawing, with its equipment schedule, TBC register, protection and control interface schedule and calculation sheet, is the controlling reference for the electrical arrangement.'
    D['fig6_cap'] = f'Preliminary electrical single-line diagram {P["sld_number"]} Rev {P["sld_rev"]} (reduced). Refer to the A3 drawing for legibility.'
    D['s7'] = 'The BESS will be designed to the following U.S. codes and standards. Product certifications are taken from the OEM public datasheets; plant-level compliance is to be demonstrated during detailed design and confirmed through the OEM certification packages.'
    bc = str(b['certifications']); pc = str(c.pcs['certifications']) if arch != 'ac_block' else bc
    has = lambda txt, key: key.replace(' ', '').lower() in txt.replace(' ', '').lower()
    D['table13'] = [['NFPA 855', 'Installation of stationary energy storage systems (2023 / 2026 ed.)', 'To be demonstrated in plant design (layout, separation, fire protection)'],
                    ['UL 9540', 'Energy storage systems and equipment (system-level)', 'Listed per OEM datasheet' if has(bc, 'UL 9540') else 'To be confirmed with OEM'],
                    ['UL 9540A', 'Thermal-runaway fire-propagation test method', 'Listed per OEM datasheet; test report to be obtained' if has(bc, '9540A') else 'Test report to be obtained'],
                    ['UL 1973', 'Batteries for use in stationary applications', 'Listed per OEM datasheet' if has(bc, '1973') else 'To be confirmed with OEM'],
                    ['UL 1741 (SA / SB)', 'Inverters and interconnection equipment', 'Converter listed per OEM datasheet' if has(pc, '1741') else 'To be confirmed with OEM'],
                    ['IEEE 1547-2018 / 1547.1-2020', 'Interconnection of distributed energy resources', 'Converter tested per OEM; reference only for a transmission-connected plant' if has(pc, '1547') else 'Reference only for a transmission-connected plant'],
                    ['IEEE 2800-2022', 'Interconnection of inverter-based resources to transmission', 'Per OEM datasheet; confirm by plant studies' if has(pc, '2800') else 'To be confirmed with the OEM and by plant-level studies'],
                    ['NEC Article 706', 'Energy storage systems (NEC 2023)', 'To be demonstrated in design'], ['IEEE 519', 'Harmonic control', 'Plant-level harmonic study TBC'],
                    ['IEEE 80', 'Substation grounding', 'Detailed design (H7)'], ['UN 38.3', 'Transportation safety of lithium batteries', 'Per OEM documents' if has(bc, '38.3') else 'OEM certificate to be obtained'],
                    ['IEEE 693', 'Seismic qualification', str(b['seismic'])]]
    D['s8'] = [f'This report has established the preliminary sizing basis and key performance assumptions for the {mw} MW / {mwh} MWh {P["project_name"]}' + (f', AC-coupled to the existing {pname} {kv} kV collector system' if coupled else '') + f' and interconnecting at {hv} kV. The plant comprises {c.n_units} {bat} units' + (f' and {conv_long}' if arch != 'ac_block' else ' with integrated inverters') + f' in {c.n_blocks} blocks on {feeders} (loop-in / loop-out), consistent with SLD {P["sld_number"]} Rev {P["sld_rev"]}.',
               f'A one-way discharge and a {life}-year degradation profile were assumed, giving an end-of-life net energy at the POI of {eol["netm"]:.2f} MWh ({eol["soh"]:.2f}% SOH), ' + (f'above the {mwh} MWh contractual requirement throughout the evaluated design life.' if c.meets else f'**below the {mwh} MWh requirement — the battery quantity or an augmentation strategy must be revised.**')
               + f' The installed AC capacity of {g(c.s_total)} MVA ' + ('provides active and reactive margin; ' if c.s_total > c.s_poi else 'must be reviewed against the POI requirement; ') + f'the PPC limits BESS export to {mw} MW at the POI and supports the {g(c.pf)} power-factor requirement.',
               f'The capacity-degradation curve was developed through a hybrid approach, combining {P.get("degradation_tool")} electrochemical aging simulation with SunStripe’s stage-wise loss assumptions to generate the lifecycle trajectory.']
    D['s8_rec'] = [f'Obtain project-specific {b["vendor"]}' + (f' and {c.pcs["vendor"]}' if arch != 'ac_block' else '') + ' documentation to confirm the DC / AC interface, current and voltage limits, and the MV package configuration (H1–H3).',
                   f'Confirm the auxiliary-load basis and per-cycle deduction with {b["vendor"]} (H8).',
                   f'Confirm usable depth of discharge and the project-specific degradation warranty, and define an augmentation strategy if required to preserve margin at Year {life} (H14).',
                   'Carry out load-flow, short-circuit, protection-coordination, cable-sizing and grounding studies, and confirm collector bus bay availability and fault duty (H4–H7, H10, H11).',
                   'Confirm the POI location, combined export limit and utility telemetry requirements (H12).']
    D['appA_title'] = f'Appendix A   {b["vendor"]} {bshort} Data Sheet'
    D['appA'] = [f'[Insert {b["datasheet_ref"]}, or the project-specific revision issued by {b["vendor"]}.]']
    D['appB_title'] = (f'Appendix B   {c.pcs["vendor"]} {c.pcs["short_name"]} Data Sheet' if arch != 'ac_block' else ('Appendix B   ' + (f'{c.mvtx["vendor"]} {c.mvtx["short_name"]} Data Sheet' if c.mvtx else 'MV Equipment Data Sheet')))
    D['appB_image'] = (c.pcs.get('datasheet_image') if arch != 'ac_block' else '') or ''
    D['appB'] = [f'[Insert {(c.pcs if arch != "ac_block" else (c.mvtx or {"datasheet_ref": "MV equipment datasheet"}))["datasheet_ref"]}, or the project-specific revision.]']
    D['appC_intro'] = f'The following hold points are carried on SLD {P["sld_number"]} Rev {P["sld_rev"]} and must be closed during detailed engineering. They are referenced in this report as H1–H{len(c.holds)}.'
    D['appC'] = [list(map(str, h)) for h in c.holds]
    D['tables'] = ['Table 1. Project information and site design conditions', 'Table 2. Efficiency, loss, and auxiliary-consumption assumptions', f'Table 3. {D["table3_title"]}',
                   f'Table 4. {D["table4_title"]}', 'Table 5. Enclosure, environmental and physical data', f'Table 6. {"Battery–PCS interface check" if c.dc else "Block AC interface"} and MV package summary',
                   'Table 7. Annual state-of-health and usable-energy-at-POI schedule', 'Table 8. Battery energy flow and system-efficiency degradation schedule (MWh)',
                   'Table 9. System power ratings and interconnection requirements', 'Table 10. Modular system architecture', 'Table 11. BESS block configuration and component quantities',
                   f'Table 12. {kv} kV feeder section loading at installed rating', 'Table 13. Applicable standards and compliance status']
    D['figs'] = [f'Figure 1: {D["fig1_cap"][:-1]}', f'Figure 2: Single-line energy path from the battery units to the {hv} kV Point of Interconnection', f'Figure 3: {D["fig3_cap"][:-1]}',
                 f'Figure 4: {D["fig4_cap"][:-1]}', f'Figure 5: {D["fig5_cap"][:-1]}', f'Figure 6: Preliminary electrical single-line diagram {P["sld_number"]} Rev {P["sld_rev"]} (reduced)']
    return D
