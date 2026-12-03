"""Report wording v2 — written from the simulation results, the electrical design and the wizard answers (no AI).

Every paragraph is assembled from rules so it reads like an engineer's write-up and changes with the design basis
(BOL design / Overbuild / all-years check), the interconnection case and the documents supplied.
"""
WORDS = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve']


def g(v, d=2):
    if not isinstance(v, (int, float)):
        return str(v)
    s = f'{v:,.{d}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


def f2(v): return f'{v + 1e-9:,.2f}'
def pct(v, d=1): return f'{v * 100:.{d}f} %'
def num(n): return WORDS[n] if 0 <= n < len(WORDS) else f'{n:,}'
def Num(n): return num(n).capitalize() if 0 <= n < len(WORDS) else f'{n:,}'
def pl(n, word, plural=None): return word if n == 1 else (plural or word + 's')


class Ctx:
    """Convenience view of the spec."""
    def __init__(s, sp):
        s.sp = sp; P = sp['project']; D = sp['design']
        s.P, s.D, s.B, s.F, s.S, s.ic, s.doc = P, D, D['blocks'], D['feeders'], D['substation'], sp['interconnection'], sp['doc']
        s.inp, s.d = sp['inputs'], sp['derived']
        s.sm = sp['summary']; s.be = sp['birdseye']
        s.life = int(P['years']); s.req = float(P['energy_mwh']); s.mw = float(P['power_mw'])
        s.mv, s.hv, s.lv = D['mv_kv'], D['hv_kv'], D['lv_kv']
        s.n = int(s.B['n_cont_final']); s.cmwh = float(D['cont_mwh']); s.bol = s.n * s.cmwh
        s.bat = sp['equipment']['battery']; s.pcs_kva = D['pcs_mva'] * 1000; s.tx_mva = D['tx_mva']
        db = sp['design_basis']; s.basis = db['basis']; s.N = int(db['design_year']); s.db = db
        s.hl = 0 if s.basis == 'bol' else (s.N if s.basis == 'overbuild' else s.life)
        s.y = {int(r['Year']): r for r in s.sm}; s.b = {int(r['Year']): r for r in s.be}
        s.net = {y: float(r['With_safety_margin']) for y, r in s.y.items()}
        s.y0, s.yL = s.net[0], s.net[s.life]
        s.first_below = next((y for y in sorted(s.net) if s.net[y] < s.req - 1e-9), None)
        s.years_ok = sum(v >= s.req - 1e-9 for v in s.net.values())
        rng = [y for y in s.net if y <= (0 if s.basis == 'bol' else s.N if s.basis == 'overbuild' else s.life)]
        s.tight = min(rng, key=lambda y: s.net[y]); s.tight_head = s.net[s.tight] - s.req
        s.ok = bool(db['ok']); s.sm_pct = (1 - float(s.inp['safety_margin'])) * 100
        s.docs = sp.get('vendor_docs') or []; s.has_docs = bool(s.docs)
        s.existing = s.ic['mode'] == 'existing'; s.coloc = s.ic['mode'] == 'colocated'
        s.nf = int(s.F['n_feeders']); s.nb = int(s.B['n_blocks']); s.ppb = int(s.B['pcs_per_block']); s.cpb = int(s.B['cont_per_block'])

    def basis_name(s):
        return {'bol': 'Beginning-of-Life (BOL) design', 'overbuild': 'Overbuild', 'all': 'all-years check'}[s.basis]


# ============================================================================ text
def texts(sp):
    c = Ctx(sp); P, B, F, S, ic, doc = c.P, c.B, c.F, c.S, c.ic, c.doc
    D = {}
    mw, mwh, hrs, life = g(c.mw), g(c.req), g(P['hours']), c.life
    kv, hv = g(c.mv), g(c.hv)
    loc = P['location']
    pn = ic.get('plant_name') or ''
    lv_v = f'{c.lv * 1000:,.0f} V'
    loops_txt = '-'.join(map(str, F['loops']))
    pcs_txt = f"{num(c.ppb)} {g(c.pcs_kva / 1000)} MVA power conversion {pl(c.ppb, 'system')} (PCS)"
    feeders_txt = f"{num(c.nf)} {kv} kV {pl(c.nf, 'feeder')}"
    data_src = ('the vendor documents supplied for this project (Appendix A)' if c.has_docs else 'SunStripe library data')
    s_req = B['s_required']

    # ---------------------------------------------------------------- cover & document control
    D['title_line'] = f"{P['name']} — {mw} MW / {mwh} MWh"
    D['cover_sub2'] = ic['cover_sub']
    D['cover'] = [['Client', P['client']], ['Location', loc], ['Project Capacity', f'{mw} MW / {mwh} MWh at the POI ({hrs} h)'],
                  ['Interconnection', ic['table']], ['Report Reference No.', doc['report_number']],
                  ['Report Version / Date', f"Rev {doc['report_rev']} · {doc['date']}"], ['Status', doc['status']],
                  ['Related Drawing', f"{doc['sld_number']} Rev {doc['sld_rev']} — Preliminary Electrical Single-Line Diagram"],
                  ['Prepared / Reviewed / Approved', f"{doc['prepared']} / {doc['reviewed']} / {doc['approved']}"]]
    D['rev_line'] = f"Rev {doc['report_rev']}  ·  {doc['date']}  ·  {doc['classification']}"
    D['docctl'] = [['Client Name', P['client']], ['Consultant / Engineer', 'SunStripe'], ['Report Title', 'Preliminary BESS Sizing Report'],
                   ['Project Name', P['name']], ['Project Location', loc], ['Report Reference', doc['report_number']], ['Report Version', f"Rev {doc['report_rev']}"],
                   ['Report Date', doc['date']], ['Status', doc['status']], ['Related Drawing', f"{doc['sld_number']} Rev {doc['sld_rev']}"],
                   ['Classification', doc['classification']]]
    D['revs'] = doc['revisions'] or [[doc['report_rev'], doc['date'], doc['status'], doc['prepared'], doc['reviewed'], doc['approved']]]
    D['approvals'] = [f"{doc['prepared']} — {doc['prepared_role']}", f"{doc['reviewed']} — {doc['reviewed_role']}", f"{doc['approved']} — {doc['approved_role']}"]

    # ---------------------------------------------------------------- executive summary
    if c.existing:
        conn = f'The BESS is AC-coupled to the existing {pn} at its {kv} kV collector bus and exports through the existing {hv} kV Point of Interconnection (POI).'
    elif c.coloc:
        conn = f'The BESS connects through a new BESS project substation, co-located with the {pn}, to the {hv} kV Point of Interconnection (POI).'
    else:
        conn = f'The BESS is a standalone facility with its own project substation, connected to the {hv} kV Point of Interconnection (POI).'
    goal = ('in Year 0 of operation' if c.basis == 'bol' else f'up to Year {c.N} of the {life}-year project life' if c.basis == 'overbuild'
            else f'throughout the {life}-year project life')
    p1 = (f"This report presents the preliminary sizing of the {P['name']}, a {mw} MW / {mwh} MWh ({hrs}-hour) battery energy storage system (BESS) in {loc}. "
          f"{conn} The study determines the installed battery capacity needed to deliver the contracted energy at the POI {goal}, after conversion losses, "
          f"auxiliary consumption and a {g(c.sm_pct)} % safety margin.")
    inst = (f"This requires {c.n} {c.bat} containers of {g(c.cmwh, 3)} MWh, or {f2(c.bol)} MWh of installed energy at beginning of life "
            f"(an over-capacity ratio of {c.bol / c.req:.2f}).")
    if c.basis == 'overbuild':
        p2 = (f"The plant is sized on an **Overbuild** basis: sufficient capacity is installed on day one for the contracted {mwh} MWh to remain available at the POI "
              f"up to Year {c.N} without augmentation. {inst}")
    elif c.basis == 'bol':
        p2 = (f"The plant is sized on a **Beginning-of-Life (BOL)** basis: the installed capacity is the minimum that delivers the contracted {mwh} MWh at the POI "
              f"in Year 0. {inst}")
    else:
        p2 = f"The installed capacity has been checked against the contracted energy in every year of the {life}-year life. {inst}"
    p2 += (f" The containers are arranged in {c.nb} blocks of {f2(B['block_mwh'])} MWh, each served by {pcs_txt} and one {g(c.tx_mva)} MVA, "
           f"{kv}/{g(c.lv)} kV MV transformer, and are collected on {feeders_txt}.")
    h0 = c.y0 - c.req; hL = c.yL - c.req
    if c.first_below is None:
        p3 = (f"At the POI the plant delivers {f2(c.y0)} MWh in Year 0. Battery degradation reduces this to {f2(c.yL)} MWh in Year {life}, which is still "
              f"{f2(hL)} MWh ({hL / c.req * 100:.1f} %) above the requirement; the contracted energy is therefore met in all {life + 1} years of operation.")
    elif not c.ok:
        p3 = (f"**The installed capacity does not meet the requirement for the selected design basis.** At the POI the plant delivers {f2(c.y0)} MWh in Year 0 and "
              f"falls below {mwh} MWh from Year {c.first_below}, reaching {f2(c.yL)} MWh in Year {life}. The battery quantity must be revised before the design is issued.")
    else:
        beyond = ('' if c.basis == 'bol' else f' Year {c.N} is the design year, so years after it are outside the design basis.')
        p3 = (f"At the POI the plant delivers {f2(c.y0)} MWh in Year 0, {f2(h0)} MWh above the requirement. As the battery degrades, the deliverable energy falls "
              f"below {mwh} MWh from Year {c.first_below} and reaches {f2(c.yL)} MWh in Year {life} ({f2(-hL)} MWh, {-hL / c.req * 100:.1f} % below the requirement).{beyond} "
              f"Maintaining the contracted energy after Year {c.first_below - 1} would require augmentation or a larger initial installation.")
    D['exec'] = [p1, p2, p3]
    D['keyparams'] = [['Contracted capacity at POI', f"{mw} MW / {mwh} MWh ({hrs} h), PF {g(P['pf'])}"],
                      ['Project life / cycling', f"{life} years · {g(P['cycles_per_day'])} cycles per day"],
                      ['Design basis', f"**{c.db['label']}**"], ['Battery', f"{c.n} × {c.bat}, {g(c.cmwh, 3)} MWh"],
                      ['Installed energy (BOL)', f"{f2(c.bol)} MWh · over-capacity {c.bol / c.req:.2f}"],
                      ['Blocks', f"{c.nb} × {f2(B['block_mwh'])} MWh · {c.ppb} × {g(c.pcs_kva, 0)} kVA PCS + {g(c.tx_mva)} MVA TX each"],
                      ['MV collection', f"{c.nf} {pl(c.nf, 'feeder')} · {kv} kV · {F['cable']} {F['metal']}"],
                      ['Interconnection', ic['table']],
                      [f'Usable at POI — Year 0 / Year {life}', f"{f2(c.y0)} / {f2(c.yL)} MWh"]]
    # findings
    b0 = c.b[0]
    st = [('DC cable', b0['After_DC_RTE'] - b0['After_DC_Cable']), ('PCS', b0['After_DC_Cable'] - b0['After_PCS']),
          ('MV transformer', b0['After_PCS'] - b0['After_TR']), ('AC cabling', b0['After_TR'] - b0['After_AC']),
          ('GSU', b0['After_AC'] - b0['After_GSU']), ('HV line', b0['After_GSU'] - b0['After_HVLine'])]
    big = max(st, key=lambda x: x[1]); aux = float(c.d['aux_per_cycle']); eta = float(c.d['eta_chain'])
    eol_hit = next((int(r['Year']) for r in c.be if r.get('Reached_EOL')), None)
    F1 = {'overbuild': f"**Sizing.** An Overbuild to Year {c.N} needs {f2(c.bol)} MWh of installed energy. The tightest year within the design basis is Year {c.tight}, with {f2(c.tight_head)} MWh of headroom.",
          'bol': f"**Sizing.** A BOL design needs {f2(c.bol)} MWh of installed energy, with {f2(h0)} MWh of headroom in Year 0. " + (f"The deliverable energy is below the requirement from Year {c.first_below} (information only for this design basis)." if c.first_below is not None else 'The requirement is also met in every later year.'),
          'all': f"**Sizing.** The installed {f2(c.bol)} MWh " + ('meets' if c.first_below is None else 'does not meet') + f" the requirement in every year; the tightest year is Year {c.tight} ({f2(c.tight_head)} MWh)."}[c.basis]
    if not c.ok:
        F1 = f"**Sizing.** The installed {f2(c.bol)} MWh does **not** meet the requirement for the selected design basis ({c.db['label']}); the battery quantity must be revised."
    if aux > big[1]:
        F2 = (f"**Energy losses.** The conversion chain from battery terminals to the POI is {eta * 100:.1f} % efficient. Auxiliary consumption of {f2(aux)} MWh per cycle "
              f"({aux / c.bol * 100:.1f} % of BOL energy) is the largest single deduction and should be confirmed with the vendor.")
    else:
        F2 = (f"**Energy losses.** The conversion chain from battery terminals to the POI is {eta * 100:.1f} % efficient; the largest single loss is in the {big[0]} "
              f"({f2(big[1])} MWh in Year 0). Auxiliary consumption deducts a further {f2(aux)} MWh per cycle.")
    F3 = (f"**Degradation.** Vendor state of health falls to {float(c.y[life]['Vendor_SOH']) * 100:.1f} % in Year {life}; "
          + (f"the end-of-life threshold ({g(float(c.inp['eol_fraction']) * 100)} % of BOL POI capacity) is reached in Year {eol_hit}." if eol_hit is not None
             else f"the end-of-life threshold ({g(float(c.inp['eol_fraction']) * 100)} % of BOL POI capacity) is not reached within the project life."))
    if c.existing:
        sub = (f"The existing {g(S['existing_gsu_mva'])} MVA GSU " + (f"has {f2(S['gsu_headroom'])} MVA of margin above the BESS export of {S['s_export']:.1f} MVA"
               if S.get('gsu_headroom') is not None and S['gsu_headroom'] >= 0 else f"is **below** the BESS export of {S['s_export']:.1f} MVA and must be reviewed")
               + '; the combined plant export limit is to be confirmed with the utility.') if S.get('existing_gsu_mva') else \
              'The rating of the existing GSU and the combined export limit are to be confirmed with the owner and the utility.'
    else:
        sub = f"The project substation needs {num(S['n_gsu'])} {S['gsu_rating']} GSU{'s' if S['n_gsu'] > 1 else ''} and a {S['hv_arrangement'][0].lower() + S['hv_arrangement'][1:]}."
    F4 = (f"**Electrical configuration.** The {c.nb} blocks fit on {feeders_txt} with a maximum cable loading of {F['loading'] * 100:.0f} %. {sub}")
    if c.has_docs:
        names = ', '.join(x['name'] for x in c.docs)
        miss = sum(1 for x in c.docs for f in x.get('fields', []) if not str(f.get('value') or '').strip())
        F5 = f"**Data basis.** Equipment data is taken from the vendor documents supplied ({names})" + (f"; {miss} value{'s are' if miss != 1 else ' is'} still to be confirmed." if miss else '.')
    else:
        F5 = '**Data basis.** Equipment ratings are taken from SunStripe library data; no vendor documents were supplied. Values should be confirmed against final vendor datasheets.'
    D['findings'] = [F1, F2, F3, F4, F5]

    # ---------------------------------------------------------------- 1 introduction
    sub_scope = ('the connection to the existing ' + pn) if c.existing else 'the BESS project substation'
    D['s11'] = [f"This report documents the preliminary sizing of the {P['name']}. It sets out the design basis and assumptions, the energy delivered at the POI over the "
                f"{life}-year project life, and the preliminary electrical configuration — the BESS blocks, the {kv} kV collector system and {sub_scope}. "
                "It is intended to support concept design, equipment selection and early discussions with the client and the utility; it is not a detailed design.",
                f"The electrical arrangement is shown on the preliminary single-line diagram {doc['sld_number']} Rev {doc['sld_rev']}, issued as a separate drawing. "
                "The drawing and this report are produced from the same design data."]
    D['s12'] = [f"The sizing is based on the {c.bat} battery container ({g(c.cmwh, 3)} MWh nominal), paired with {g(c.pcs_kva, 0)} kVA power conversion systems and "
                f"{g(c.tx_mva)} MVA, {kv}/{g(c.lv)} kV MV transformers. Equipment data is taken from {data_src}. Battery degradation follows the "
                f"{sp['equipment'].get('soh_label') or 'selected'} state-of-health curve chosen for this project.",
                "A block-based architecture is used: one MV transformer, the PCS connected to it and the containers behind them form a repeatable block. "
                "This keeps the design modular, simplifies procurement and allows the plant to be extended block by block."]
    lat, lon = str(P.get('lat') or '').strip(), str(P.get('lon') or '').strip()
    D['table1'] = [['Project Name', P['name']], ['Client', P['client']], ['Location', loc], ['Site Coordinates (Lat / Long)', f'{lat} / {lon}' if lat or lon else 'TBC'],
                   ['Interconnection', ic['table']], ['POI Voltage Level', f'{hv} kV'], ['Primary Application', P.get('application') or 'TBC'],
                   ['Secondary Application', P.get('application2') or '—'], ['POI Power Requirement', f'{mw} MW'], ['POI Energy Requirement', f'{mwh} MWh ({hrs} h)'],
                   ['Installed Energy (Beginning of Life)', f'{f2(c.bol)} MWh'], ['Power Factor Requirement', g(P['pf'])], ['Grid Frequency', f"{g(P['frequency'])} Hz"],
                   ['Design Ambient Range', f"{g(P['amb_min'])} °C to {g(P['amb_max'])} °C"], ['Site Altitude', f"{g(P['altitude'])} m"],
                   ['Project Life / Cycling', f"{life} years · {g(P['cycles_per_day'])} cycles per day"]]
    D['s13_after'] = 'Table 1 summarises the project requirements and site conditions used throughout this report.'
    p14c = (f"The feeders terminate in new feeder bays on the existing {kv} kV collector bus of the {pn}. BESS and {pn} energy combine on the bus and are exported "
            f"through the existing generator step-up (GSU) transformer to the {hv} kV POI." if c.existing else
            f"Above the MV collector bus, the BESS project substation contains the MV main breaker, {num(S['n_gsu'])} {S['gsu_rating']} generator step-up (GSU) "
            f"transformer{'s' if S['n_gsu'] > 1 else ''} ({hv}/{kv} kV) and a {S['hv_arrangement'][0].lower() + S['hv_arrangement'][1:]}"
            + (f', connected to the {hv} kV POI shared with the {pn}.' if c.coloc else f' to the {hv} kV POI.'))
    D['s14'] = [f"The BESS comprises {c.n} {c.bat} containers, {B['n_pcs']} PCS of {g(c.pcs_kva, 0)} kVA and {c.nb} MV transformers of {g(c.tx_mva)} MVA, arranged as "
                f"{c.nb} identical blocks (Figure 1). Each block contains {num(c.cpb)} {pl(c.cpb, 'container')}, {num(c.ppb)} {g(c.pcs_kva, 0)} kVA PCS "
                f"and one {g(c.tx_mva)} MVA, {kv}/{g(c.lv)} kV transformer with a ring main unit (RMU), giving {f2(B['block_mwh'])} MWh per block.",
                f"The blocks are connected on {feeders_txt} of {F['cable']} {'aluminium' if F['metal'] == 'Al' else 'copper'} cable in a loop-in / loop-out arrangement "
                f"({loops_txt} blocks per feeder). On each feeder the cable runs from the furthest block through each block's RMU, and the last block connects to the "
                f"MV collector bus through a feeder circuit breaker.",
                p14c + f" A power plant controller (PPC) limits the export at the POI to {mw} MW."]
    D['fig1_cap'] = f"System architecture — {c.nb} BESS blocks on {feeders_txt}, {kv} kV collector bus and {hv} kV POI."

    # ---------------------------------------------------------------- 2 basis & methodology
    i = c.inp; cyc = float(P['cycles_per_day'])
    D['s21'] = ('The energy model applies the efficiencies, auxiliary consumption and safety margin in Table 2. These are planning values for a preliminary design '
                'and should be updated with project-specific vendor data when available.')
    pp = lambda v: f'{float(v) * 100:.2f} %'
    D['table2'] = [['DC cable efficiency', pp(i['eff_dc_cable']), 'Battery to PCS'], ['PCS efficiency', pp(i['eff_pcs']), 'One-way, at rated power'],
                   ['LV AC cable efficiency', pp(i['eff_lv_cable']), 'PCS to MV transformer'], ['MV transformer efficiency', pp(i['eff_mv_tx']), f'{kv}/{g(c.lv)} kV'],
                   ['MV cable efficiency', pp(i['eff_mv_cable']), f'{kv} kV collector'], ['MV busbar efficiency', pp(i['eff_mv_busbar']), 'Collector bus'],
                   ['GSU efficiency', pp(i['eff_hv_tx']), f'{hv}/{kv} kV'], ['HV line efficiency', pp(i['eff_hv_line']), 'To the POI'],
                   ['Overall chain efficiency', f'{eta * 100:.2f} %', 'Battery terminals to POI'],
                   ['Depth of discharge', pp(i['dod']), ''], ['DC round-trip factor', pp(i['dc_rte']), ''],
                   ['Auxiliary consumption', f"{g(i['aux_kwh_per_day'])} kWh/day per container", f'{f2(aux)} MWh per cycle (plant)'],
                   ['Site auxiliary consumption', f"{g(i['site_aux_kwh_per_day'])} kWh/day", ''],
                   ['Safety margin', f"{g(c.sm_pct)} %", f"factor {g(float(i['safety_margin']), 4)}"],
                   ['End-of-life threshold', f"{g(float(i['eol_fraction']) * 100)} % of BOL POI capacity", ''],
                   ['Cycling', f"{g(cyc)} cycles/day · {g(i['days_per_year'])} days/year", '']]
    D['s21_after'] = [f"Auxiliary consumption is entered as {g(i['aux_kwh_per_day'])} kWh per container per day and converted to {f2(aux)} MWh per cycle for the "
                      f"{c.n} containers at {g(cyc)} cycles per day. It is deducted from every discharge before the safety margin is applied."]
    meth2 = {'bol': ('Under the BOL design approach the installed energy is the smallest whole number of containers for which the Year-0 result meets the requirement. '
                     'Later years are calculated and reported for information.'),
             'overbuild': (f'Under the Overbuild approach the installed energy is the smallest whole number of containers for which the result meets the requirement '
                           f'in every year up to Year {c.N}.'),
             'all': 'The installed energy entered in the tool is checked against the requirement in every project year.'}[c.basis]
    D['s22'] = [f"For each project year the usable energy at the POI is the installed energy × state of health × depth of discharge × DC round-trip factor × the product "
                f"of the stage efficiencies from the DC cables to the HV line, minus the auxiliary consumption per cycle, multiplied by the safety-margin factor "
                f"({g(float(i['safety_margin']), 4)}). The calculation is the same as the BirdsEye sheet of the SunStripe validation workbook.",
                meth2,
                f"The electrical configuration is derived from the equipment ratings: the number of PCS per block from the MV transformer rating, the number of blocks "
                f"from the PCS capacity needed at the POI ({s_req:.1f} MVA at PF {g(P['pf'])}), and the number of blocks per feeder from the cable ampacity "
                f"({F['ampacity']} A, derated to {F['derate'] * 100:.0f} %) and the block current ({F['i_block']:.1f} A at {kv} kV)."]
    D['s23'] = [f"The design will follow the codes and standards listed in Section {{S7}} together with the utility's interconnection requirements. As the plant connects at "
                f"{hv} kV, ride-through and reactive-power performance will be confirmed against IEEE 2800-2022 or the applicable grid code."]

    # ---------------------------------------------------------------- 3 technology (docs)
    def doc_rows(kind):
        rows = []
        for x in c.docs:
            if x['type'] != kind: continue
            for f in x.get('fields', []):
                v = str(f.get('value') or '').strip()
                rows.append([f['label'], v or 'TBC', (f"{x['name']}" + (f" p.{f['page']}" if f.get('page') else '')) if v else 'Not stated — to be confirmed'])
        return rows
    D['t_bat'] = doc_rows('Battery'); D['t_tx'] = doc_rows('MV transformer'); D['t_pcs'] = doc_rows('PCS'); D['t_other'] = doc_rows('Other')
    D['s3'] = [f"The battery {'and MV transformer ' if D['t_tx'] else ''}data below is taken from the vendor documents supplied for this project (Appendix A). "
               "Values not stated in the documents are marked TBC and should be confirmed with the vendor."]

    # ---------------------------------------------------------------- 4 sizing & degradation
    hl = c.hl; vh = c.net[hl]
    tag = {'bol': f'Year 0 is the design year for this BOL design and is highlighted',
           'overbuild': f'Year {c.N} is the design year for this Overbuild design and is highlighted',
           'all': f'Year {life} is the final project year and is highlighted'}[c.basis]
    D['s41'] = (f"Table {{T7}} gives the vendor state of health and the usable energy at the POI for each year of the {life}-year life, using the selected degradation "
                f"curve. {tag}: the usable energy after the safety margin is {f2(vh)} MWh, "
                + (f"{f2(vh - c.req)} MWh above" if vh >= c.req - 1e-9 else f"{f2(c.req - vh)} MWh below") + f" the {mwh} MWh requirement.")
    D['t7'] = [[str(int(r['Year'])), f"{float(r['Vendor_SOH']) * 100:.2f}%", f2(float(r['MWh_exclude_aux'])), f2(float(r['MWh_include_aux'])),
                f2(float(r['With_safety_margin']))] for r in c.sm]
    D['t7_hl'] = [hl]; D['t7_note'] = f"Highlighted: Year {hl} — {c.db['label']}."
    D['figsoh_cap'] = f"Battery state-of-health curve used in the sizing (Years 0–{life})."
    D['figen_cap'] = f"Usable energy at the POI over the project life against the {mwh} MWh requirement."
    D['s42'] = [f"The one-way discharge energy flow follows the degraded battery energy through each item of plant — DC cabling, PCS, MV transformers, {kv} kV "
                f"collector cables, GSU and HV line — to the net energy at the POI. Figure {{F_flow}} compares Year 0 with Year {life}; Table {{T8}} gives every year, "
                "as calculated on the BirdsEye sheet."]
    D['flow_cap'] = f"Energy flow for one full discharge — Year 0 and Year {life}."
    D['t8'] = [[str(int(r['Year'])), f"{float(r['SoH']) * 100:.2f}%"] + [f2(float(r[k])) for k in
               ('After_DC_RTE', 'After_DC_Cable', 'After_PCS', 'After_TR', 'After_AC', 'After_GSU', 'After_HVLine', 'AUX_per_cycle_MWh', 'Net_POI_per_cycle', 'Net_POI_after_safety')]
               for r in c.be]
    D['s42_after'] = [f"The highlighted Year {hl} row shows the design-basis result: {f2(vh)} MWh after the safety margin "
                      + ('— the requirement is met.' if vh >= c.req - 1e-9 else '— the requirement is **not** met.')
                      + (f" For this BOL design the later years fall below {mwh} MWh from Year {c.first_below}; they are shown for information." if c.basis == 'bol' and c.first_below is not None else '')]

    # ---------------------------------------------------------------- 5 PCS (docs)
    D['s5'] = (f"The PCS data below is taken from the vendor documents. The plant has {B['n_pcs']} PCS of {g(c.pcs_kva, 0)} kVA ({B['s_total']:.1f} MVA in total) against "
               f"{s_req:.1f} MVA needed at the PCS terminals to export {mw} MW at PF {g(P['pf'])} after the losses to the POI, a loading of {B['pcs_loading'] * 100:.0f} %.")
    D['t9_calc'] = [['Number of PCS', str(B['n_pcs']), 'Electrical design'], ['Installed PCS capacity', f"{B['s_total']:.1f} MVA", 'Electrical design'],
                    ['PCS capacity needed at the POI power', f"{s_req:.1f} MVA", f"{mw} MW ÷ PF {g(P['pf'])} ÷ losses"],
                    ['PCS loading at POI power', f"{B['pcs_loading'] * 100:.0f} %", '']]

    # ---------------------------------------------------------------- 6 configuration
    D['s61'] = [f"The plant is built from identical blocks. A block is one MV transformer together with the {num(c.ppb)} PCS and {num(c.cpb)} battery "
                f"{pl(c.cpb, 'container')} connected to it; the blocks are joined in loops on {kv} kV feeders that run to the MV collector bus. Table {{T10}} lists each level of the system."]
    cs = 'aluminium' if F['metal'] == 'Al' else 'copper'
    D['t10'] = [['Battery container', f'{c.bat}', f'{g(c.cmwh, 3)} MWh', str(c.cpb), str(c.n)],
                ['Power conversion system (PCS)', f'Bidirectional inverter, {lv_v} AC', f'{g(c.pcs_kva, 0)} kVA', str(c.ppb), str(B['n_pcs'])],
                ['MV transformer', f'Outdoor, {kv}/{g(c.lv)} kV', f'{g(c.tx_mva * 1000, 0)} kVA', '1', str(c.nb)],
                ['BESS block', 'One MV transformer and everything connected to it', f"{f2(B['block_mwh'])} MWh / {g(B['block_mva'])} MVA", '—', str(c.nb)],
                ['MV feeder (loop)', f"{F['cable']} {cs}, 35 kV, direct buried", f"{F['ampacity']} A", '—', str(c.nf)],
                ['MV collector bus', f"Existing {kv} kV switchgear (new feeder bays)" if c.existing else f'{kv} kV switchgear', f"{S['main_breaker_a']} A", '—', '1' if c.existing else str(S['mv_sections'])],
                ['GSU / POI', (f"Existing {g(S['existing_gsu_mva'])} MVA" if c.existing and S.get('existing_gsu_mva') else 'Existing GSU') if c.existing else f"{hv}/{kv} kV, {S['gsu_rating']}",
                 f'{hv} kV POI', '—', 'existing' if c.existing else str(S['n_gsu'])]]
    D['s62'] = (f"Each {g(c.tx_mva)} MVA MV transformer carries {num(c.ppb)} {g(c.pcs_kva / 1000)} MVA PCS, and {num(c.cpb)} {g(c.cmwh, 3)} MWh "
                f"{pl(c.cpb, 'container is', 'containers are')} connected to {'it' if c.ppb == 1 else 'them'}, so one block stores {f2(B['block_mwh'])} MWh. "
                f"{Num(c.nb)} blocks give the {c.n} containers and {f2(c.bol)} MWh of the sizing (Table {{T11}}).")
    if B.get('uneven'):
        D['s62'] += f" The containers do not divide evenly: {sum(1 for x in B['block_containers'] if x < c.cpb)} block(s) have fewer containers."
    D['t11'] = [['Containers per block', f"{c.cpb} × {g(c.cmwh, 3)} MWh = **{f2(B['block_mwh'])} MWh**"],
                ['PCS per block', f"{c.ppb} × {g(c.pcs_kva, 0)} kVA = {g(B['block_mva'] * 1000, 0)} kVA"],
                ['MV transformer per block', f"1 × {g(c.tx_mva * 1000, 0)} kVA, {kv} / {g(c.lv)} kV"],
                [f'Block current at {kv} kV', f"{F['i_block']:.1f} A"],
                ['Number of blocks', f"{c.nb} ({c.n} containers, {B['n_pcs']} PCS, {c.nb} MV transformers)"],
                [f"PCS loading at {mw} MW POI", f"{B['pcs_loading'] * 100:.0f} %"]]
    mxk = max(F['loops'])
    s63a = (f"The {c.nb} blocks are connected on {feeders_txt} of {F['cable']} {cs} cable. On each feeder the cable runs from the furthest block to the next in a "
            f"loop-in / loop-out arrangement, and the last block connects to the MV collector bus through a {F['breaker_a']:,} A feeder breaker with overcurrent "
            f"(50/51, 50N/51N) and voltage / frequency (27/59, 81) protection. With {num(mxk)} {pl(mxk, 'block')} the most heavily loaded feeder carries "
            f"{F['i_feeder_max']:.0f} A, {F['loading'] * 100:.0f} % of the cable rating.")
    if c.existing:
        s63b = (f"The feeders connect to new bays in the existing {kv} kV switchgear of the {pn}, and the energy is exported through the existing "
                + (f"{g(S['existing_gsu_mva'])} MVA, " if S.get('existing_gsu_mva') else '') + f"{hv}/{kv} kV GSU to the {hv} kV POI. "
                "Bay availability, the bus rating and the fault level of the existing switchgear are to be confirmed with the owner.")
    else:
        s63b = (f"The MV collector bus carries up to {S['mv_bus_a']:,.0f} A and is protected by a {S['main_breaker_a']:,} A main breaker with bus differential "
                f"protection (87B){' on each of its ' + num(S['mv_sections']) + ' sections, joined by a normally open tie breaker' if S['mv_sections'] > 1 else ''}. "
                f"{Num(S['n_gsu'])} {S['gsu_rating']}, {hv}/{kv} kV GSU{'s' if S['n_gsu'] > 1 else ''} with transformer differential protection (87T) "
                f"step{'' if S['n_gsu'] > 1 else 's'} the voltage up to {hv} kV, and the {S['hv_arrangement'][0].lower() + S['hv_arrangement'][1:]} connects the plant to the POI"
                + (f", which is shared with the {pn}." if c.coloc else '.') + ' The HV arrangement is subject to the utility requirements.')
    D['s63'] = [s63a, s63b]
    D['t12'] = [[f'F{k + 1}', str(n), str(sum(B['block_containers'][sum(F['loops'][:k]):sum(F['loops'][:k + 1])])),
                 f2(sum(B['block_containers'][sum(F['loops'][:k]):sum(F['loops'][:k + 1])]) * c.cmwh), f"{n * c.tx_mva:.1f}",
                 f"{n * F['i_block']:.0f}", f"{n * F['i_block'] / F['ampacity'] * 100:.0f} %"] for k, n in enumerate(F['loops'])]
    D['t12'].append(['Total', str(c.nb), str(c.n), f2(c.bol), f"{c.nb * c.tx_mva:.1f}", '', ''])
    if not c.existing:
        D['t13'] = [['MV collector bus', f"{kv} kV · {S['mv_bus_a']:,.0f} A · main breaker {S['main_breaker_a']:,} A" + (f" · {S['mv_sections']} sections + tie" if S['mv_sections'] > 1 else '')],
                    ['Feeder breakers', f"{c.nf} × 38 kV, {F['breaker_a']:,} A — 50/51, 50N/51N, 27/59, 81"],
                    ['GSU', f"{S['n_gsu']} × {S['gsu_rating']} · {hv}/{kv} kV · 87T, 63, 26/49, 51G"],
                    ['HV side', f"{S['hv_arrangement']} · {S['hv_breaker_a']:,} A · 21/67, 50BF, 25, 27/59, 81O/U"],
                    ['Metering', 'Revenue metering at the POI'] + ([] if not c.coloc else []),
                    ['Station service', 'Station service transformer from the MV bus (rating TBC)']]
    # ---------------------------------------------------------------- 7 / 8 / appendix
    D['s7'] = ('The BESS will be designed to the following codes and standards. The list is a starting point for this project; the status column should be '
               'updated as the design and the vendor certification packages are confirmed.')
    certs = ' '.join(str(f.get('value') or '') for x in c.docs for f in x.get('fields', []) if 'certif' in f['label'].lower()).replace(' ', '').lower()
    has = lambda k: k.replace(' ', '').lower() in certs
    D['t_std'] = [['NFPA 855', 'Installation of stationary energy storage systems', 'To be demonstrated in plant design'],
                  ['UL 9540', 'Energy storage systems and equipment', 'Listed per vendor document' if has('UL 9540') else 'To be confirmed with the vendor'],
                  ['UL 9540A', 'Thermal-runaway fire-propagation test method', 'Per vendor document; test report to be obtained' if has('9540A') else 'Test report to be obtained'],
                  ['UL 1973', 'Batteries for stationary applications', 'Listed per vendor document' if has('1973') else 'To be confirmed with the vendor'],
                  ['UL 1741 / IEC 62477-1', 'Inverter / power-converter safety', 'Per vendor document' if has('1741') or has('62477') else 'To be confirmed with the vendor'],
                  ['IEC 62619 / IEC 62933', 'Safety of lithium batteries / ESS systems', 'Per vendor document' if has('62619') or has('62933') else 'To be confirmed with the vendor'],
                  ['IEEE 2800-2022', 'Inverter-based resources on transmission systems', 'To be confirmed by plant studies'],
                  ['NEC Article 706', 'Energy storage systems', 'To be demonstrated in design'],
                  ['IEEE 519', 'Harmonic control', 'Plant harmonic study TBC'], ['IEEE 80', 'Substation grounding', 'Detailed design'],
                  ['IEEE C37 series', 'Switchgear and protection', 'Detailed design'], ['UN 38.3', 'Transport of lithium batteries', 'Per vendor document' if has('38.3') else 'Vendor certificate to be obtained']]
    concl1 = (f"The preliminary sizing shows that {c.n} {c.bat} containers ({f2(c.bol)} MWh), arranged as {c.nb} blocks of {f2(B['block_mwh'])} MWh on {feeders_txt}, ")
    if not c.ok:
        concl1 += (f"do **not** deliver the contracted {mw} MW / {mwh} MWh at the {hv} kV POI on the selected design basis ({c.db['label']}). The battery quantity must be "
                   "increased, or the design basis changed, before the design is taken further.")
    elif c.basis == 'bol':
        concl1 += (f"deliver the contracted {mw} MW / {mwh} MWh at the {hv} kV POI at beginning of life on a BOL design basis, with {f2(h0)} MWh of headroom in Year 0. "
                   + (f"The deliverable energy falls below the requirement from Year {c.first_below} and is {f2(c.yL)} MWh in Year {life}; holding the contracted energy "
                      "for longer would need augmentation or a larger initial installation." if c.first_below is not None else 'The requirement is also met in every later year.'))
    elif c.basis == 'overbuild':
        concl1 += (f"deliver the contracted {mw} MW / {mwh} MWh at the {hv} kV POI up to Year {c.N} on an Overbuild basis. The tightest year is Year {c.tight}, when "
                   f"{f2(c.net[c.tight])} MWh is available after losses, auxiliary consumption and the {g(c.sm_pct)} % safety margin — {f2(c.tight_head)} MWh "
                   f"({c.tight_head / c.req * 100:.1f} %) above the requirement.")
    else:
        concl1 += (f"deliver the contracted {mw} MW / {mwh} MWh at the {hv} kV POI in every year of the {life}-year life; the tightest year is Year {c.tight} with "
                   f"{f2(c.tight_head)} MWh of headroom.")
    D['s8'] = [concl1, f"The results are preliminary and are based on {data_src}. They should be updated when final vendor datasheets, the site auxiliary load and the "
                       "utility interconnection requirements are confirmed."]
    D['appA'] = ([[x['name'], x['type']] for x in c.docs])
    D['appA_text'] = ('The vendor documents used in this report are listed below; insert the documents after this page.' if c.docs else
                      '[Placeholder — insert the battery, PCS and MV transformer datasheets.]')
    return D


ABBREV = [['AC / DC', 'Alternating Current / Direct Current'], ['BESS', 'Battery Energy Storage System'], ['BMS', 'Battery Management System'],
          ['BOL / EoL', 'Beginning of Life / End of Life'], ['BOP', 'Balance of Plant'], ['DoD', 'Depth of Discharge'], ['EMS', 'Energy Management System'],
          ['GSU', 'Generator Step-Up (transformer)'], ['HV / MV / LV', 'High / Medium / Low Voltage'], ['LFP', 'Lithium Iron Phosphate'], ['N.O.', 'Normally Open'],
          ['OEM', 'Original Equipment Manufacturer'], ['PCS', 'Power Conversion System'], ['PF', 'Power Factor'], ['POI', 'Point of Interconnection'],
          ['PPC', 'Power Plant Controller'], ['RMU', 'Ring Main Unit (MV switchgear)'], ['RTE', 'Round-Trip Efficiency'], ['SCADA', 'Supervisory Control and Data Acquisition'],
          ['SLD', 'Single-Line Diagram'], ['SOH', 'State of Health'], ['TBC', 'To Be Confirmed'], ['TX', 'Transformer'], ['kcmil', 'Thousand circular mils (cable size)'],
          ['ANSI', 'American National Standards Institute (device numbers)'], ['ONAN / ONAF', 'Oil Natural Air Natural / Oil Natural Air Forced (cooling)']]


def abbreviations(all_text):
    t = all_text
    keys = {'AC / DC': ['AC', 'DC'], 'BOL / EoL': ['BOL', 'EoL', 'end-of-life'], 'HV / MV / LV': ['HV', 'MV', 'LV'], 'ONAN / ONAF': ['ONAN', 'ONAF'], 'N.O.': ['N.O.', 'normally open']}
    out = []
    for term, desc in ABBREV:
        probes = keys.get(term, [term])
        if any(p in t for p in probes):
            out.append([term, desc])
    return out
