"""Excel views as 'blocks': HTML section bands / notes / diagram + native tables (rendered by core.frames.render_blocks).

Block types (plain tuples, no Streamlit here so they can be unit-tested):
  ('band', title, small, colour)          dark section heading with the Excel row range
  ('note', html_text, warn)               rule / note box (warn=True → amber)
  ('html', html, height)                  framed HTML (energy-path diagram)
  ('table', caption, colour, df, fmt)     native table; caption bar above (caption may be None)
  ('pair', [table_block, table_block])    two tables side by side
fmt: {column: kind}; kinds: int, f2, f3, f6, pct, pct3, text, status, bool
"""
import pandas as pd

from core import rte_views as V
from core.be_dc_views import BE_HDR, BE_KEYS, DC_HDR, DC_KEYS, SITE_HDR, SITE_KEYS, duty_warning
from core.engine import STAGES

LET = 'ABCDEFGHIJKLMNOPQRSTUVWX'


def _hdr(letter, name):
    return f'{letter} · {(name or "").replace(chr(10), " ")}'


def _frame(rows, keys, headers, letters):
    cols = [_hdr(l, h) for l, h in zip(letters, headers)]
    return pd.DataFrame([[row.get(k) for k in keys] for row in rows], columns=cols), cols


# ============================================================================ RTE
def rte_blocks(r, year=0, show_power=True):
    T = V.TEXT; life = int(r.inp['years'])
    rt = r.rte.to_dict('records'); tr = r.rte_trace.to_dict('records')
    h17 = T['h17']
    dkeys = ['Year', 'SOH', 'Status', 'Usable_DC_MWh', 'PCS_AC_out_MWh', 'Gross_POI_out_MWh', 'Gross_RTE_PCS', 'Net_RTE_POI', 'Aux_reference_MWh']
    ckeys = ['Year', 'SOH', 'Status', 'Usable_DC_target_MWh', 'PCS_AC_input_MWh', 'Gross_POI_in_MWh', 'Aux_added_MWh', 'Total_POI_in_MWh', 'DC_RTE_input']
    ddf, dc = _frame(rt, dkeys, h17[0:9], 'ABCDEFGHI')
    cdf, cc = _frame(rt, ckeys, h17[10:19], 'KLMNOPQRS')
    dfmt = dict(zip(dc, ['int', 'pct', 'status', 'f2', 'f2', 'f2', 'pct', 'pct', 'f2'])); dfmt['_bold'] = [dc[7]]
    cfmt = dict(zip(cc, ['int', 'pct', 'status', 'f2', 'f2', 'f2', 'f2', 'f2', 'f2'])); cfmt['_bold'] = [cc[7]]
    dk = ['Year', 'D_Battery_DC_available'] + [f'D_{n}_loss' for n, _ in STAGES] + ['D_POI_export']
    ck = ['Year', 'C_Battery_DC_stored_target', 'C_Battery_DC_RTE_loss'] + [f'C_{n}_loss' for n, _ in STAGES] + ['C_POI_import']
    tdf, tdc = _frame(tr, dk, T['h58'][0:11], 'ABCDEFGHIJK')
    tcf, tcc = _frame(tr, ck, T['h58'][12:24], 'MNOPQRSTUVWX')
    tdfmt = {c: ('int' if i == 0 else ('f2' if i in (1, 10) else 'f3')) for i, c in enumerate(tdc)}; tdfmt['_bold'] = [tdc[-1]]
    tcfmt = {c: ('int' if i == 0 else ('f2' if i in (1, 11) else 'f3')) for i, c in enumerate(tcc)}; tcfmt['_bold'] = [tcc[-1]]
    reg = V.register(r)
    rcols = [_hdr(l, h) for l, h in zip('ABCDEF', T['h89'])]
    rdf = pd.DataFrame([[g['stage'], g['cell'], g['eff'], g['loss'], g['treatment'], g['note']] for g in reg], columns=rcols)
    rfmt = dict(zip(rcols, ['text', 'text', 'f6', 'pct3', 'text', 'text'])); rfmt['_italic_rows'] = [i for i, g in enumerate(reg) if 'subtotal' in g['stage']]
    yv = V.year_data(r, year)
    blocks = [('band', T['A1'], 'Excel rows 1–2', '#1F2937'), ('note', f"<i>{V.E(T['A2'])}</i>", False)]
    if yv:
        blocks.append(('html', f"<div class='xr'>{V.XCSS}{V.energy_path_html(r, yv, show_power)}</div>", 455))
    blocks += [('band', T['A11'], 'Excel rows 11–14', '#1F4E78')] + [('note', V.E(T[k]), False) for k in ('A12', 'A13', 'A14')]
    blocks += [('band', 'SIDE-BY-SIDE RTE TABLE', f'Excel rows 16–43 · rows = Years 0–{life}', '#374151'),
               ('pair', [('table', T['A16'], '#B42318', ddf, dfmt), ('table', T['K16'], '#2459A9', cdf, cfmt)])]
    blocks += [('band', T['A45'], 'Excel rows 45–52', '#1F2937')] + [('note', V.E(T[k]), False) for k in ('A46', 'A47', 'A48', 'A49', 'A50', 'A51', 'A52')]
    blocks += [('band', T['A54'], f'Excel rows 54–84 · rows = Years 0–{life}', '#17365D'), ('note', V.E(T['A55']), False),
               ('pair', [('table', T['A57'], '#1F4E78', tdf, tdfmt), ('table', T['M57'], '#0F6B78', tcf, tcfmt)]),
               ('note', V.E(T['A86']), False),
               ('band', T['A88'], 'Excel rows 88–101', '#17365D'), ('table', None, None, rdf, rfmt), ('note', V.E(T['A101']), True)]
    return blocks


# ============================================================================ BirdsEye
def _fmt_excel(cols):
    out = {}
    for c in cols:
        n = c.split(' · ', 1)[1]
        out[c] = ('bool' if n == 'Reached_EOL' else 'int' if n in ('Year', 'Years', 'Annual_cycles') else 'pct' if n == 'SoH'
                  else 'g' if n == 'Cycles_per_Day' else 'f2')
    out['_bold'] = [c for c in cols if c.endswith('Net_POI_after_safety')]
    return out


def _plus1(df):
    d = df.copy(); d['Year'] = d['Year'] + 1
    return d.to_dict('records')


def birdseye_blocks(r):
    life = int(r.inp['years'])
    bdf, bc = _frame(_plus1(r.birdseye), BE_KEYS, BE_HDR, LET)
    sdf, sc = _frame(_plus1(r.site), SITE_KEYS, SITE_HDR, 'LMNOPQR')
    return [('band', 'BIRDSEYE — PER-CYCLE ENERGY CASCADE', f'Excel A1:R{life + 2} · Years 1–{life + 1} (Excel numbering; Year 1 = BOL / SOH year 0)', '#1F2937'),
            ('table', None, None, bdf, _fmt_excel(bc)),
            ('band', 'SITE-LEVEL AUX BLOCK', f'Excel L29:R{29 + life + 1}', '#1F2937'),
            ('note', '⚠ <b>Workbook check (replicated as-is):</b> this block compares Net POI after safety (which already includes container aux) '
                     'with a BoL threshold that excludes it, so “Reached_EOL” can turn TRUE early although the main table never reaches EoL. '
                     'Review before relying on this flag.', True),
            ('table', None, None, sdf, _fmt_excel(sc))]


# ============================================================================ Duty Cycle
def duty_blocks(r):
    n = len(r.duty)
    ddf, dc = _frame(r.duty.to_dict('records'), DC_KEYS, DC_HDR, LET)
    return [('band', 'DUTY CYCLE — ANNUAL THROUGHPUT', f'Excel A1:S{n + 1} · Years 1–{n} (Year 1 uses the Year-0 SOH, as in the workbook)', '#1F2937'),
            ('note', duty_warning(r), True), ('table', None, None, ddf, _fmt_excel(dc))]
