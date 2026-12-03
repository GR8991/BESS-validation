"""'RTE as Excel (live formulas)' — an auditable workbook laid out like the validation workbook's RTE sheet.

Sheet 'Input' holds the same input cells as the validation workbook (D8, D12, D16, D18:D27, D29, D32:D36 and
the SOH table N7:O..). Sheet 'RTE' uses the same formulas as the validation workbook, with two documented
substitutions: the aux per cycle comes from Input!D40 (the BirdsEye!M formula, moved to the Input sheet) and
the year rows follow the project life.
"""
import io

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from core.rte_views import TEXT

FILL = lambda c: PatternFill('solid', fgColor=c)
WHITE_B = Font(bold=True, color='FFFFFF')
THIN = Side(style='thin', color='E5E7EB')
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
WRAP = Alignment(wrap_text=True, vertical='center', horizontal='center')
LEFTW = Alignment(wrap_text=True, vertical='top', horizontal='left')


def _input_sheet(ws, r):
    inp, d, life = r.inp, r.d, int(r.inp['years'])
    ws['C6'] = 'PROJECT DETAILS'; ws['C6'].font = Font(bold=True)
    cells = [('C7', 'Project name', 'D7', inp['project_name']), ('C8', 'years', 'D8', life), ('C9', 'Days per year', 'D9', inp['days_per_year']),
             ('C10', 'Power MW', 'D10', inp['power_mw']), ('C11', 'Energy MWh', 'D11', inp['energy_mwh']), ('C12', 'BOL MWh', 'D12', inp['bol_mwh']),
             ('C13', 'no of hours', 'D13', '=D11/D10'), ('C14', 'c rate', 'D14', '=D10/D11'), ('C15', 'POI', 'D15', inp['poi_kv']),
             ('C16', 'Cycles_per_Day', 'D16', inp['cycles_per_day']), ('C17', 'LOSSES ASSUMPTIONS', None, None),
             ('C18', 'DC Cable', 'D18', inp['eff_dc_cable']), ('C19', 'PCS', 'D19', inp['eff_pcs']), ('C20', 'MV Transformer', 'D20', inp['eff_mv_tx']),
             ('C21', 'LV cable', 'D21', inp['eff_lv_cable']), ('C22', 'MV cable', 'D22', inp['eff_mv_cable']), ('C23', 'AC cable losses', 'D23', '=D21*D22'),
             ('C24', 'MV Busbar', 'D24', inp['eff_mv_busbar']), ('C25', 'Hv Transformer', 'D25', inp['eff_hv_tx']), ('C26', 'GSU', 'D26', '=D24*D25'),
             ('C27', 'HV_Line', 'D27', inp['eff_hv_line']), ('C28', 'AUXILARY ASSUMPTIONS', None, None),
             ('C29', 'Aux_kWh_per_Day', 'D29', inp['aux_kwh_per_day']), ('C30', 'Site level Aux', 'D30', inp['site_aux_kwh_per_day']),
             ('C31', 'SAFETY MARGIN ASSUMPTIONS', None, None), ('C32', 'Safety_Margin', 'D32', inp['safety_margin']),
             ('C33', 'EoL_fof_BoL_POI', 'D33', inp['eol_fraction']), ('C35', 'DOD', 'D35', inp['dod']), ('C36', 'DC RTE', 'D36', inp['dc_rte']),
             ('C40', 'Aux per cycle MWh (BirdsEye!M formula)', 'D40', '=(D29/1000/MAX(0.001,D16))*D41'),
             ('C41', 'No of containers (Summary!F17)', 'D41', int(d['n_containers']))]
    for a, lab, b, v in cells:
        ws[a] = lab
        if b:
            ws[b] = v; ws[b].fill = FILL('FFF7E0') if not (isinstance(v, str) and v.startswith('=')) else FILL('F3F4F6')
    for a in ('C17', 'C28', 'C31'):
        ws[a].font = Font(bold=True)
    ws['N6'], ws['O6'] = 'Year', 'SOH '
    for i in range(life + 1):
        ws.cell(7 + i, 14, i)
        s = r.res.soh.get(i)
        ws.cell(7 + i, 15, s if s is not None else None)
    ws.column_dimensions['C'].width = 40; ws.column_dimensions['D'].width = 14
    ws['F7'] = 'Yellow = input (change it and Excel recalculates the RTE sheet). Grey = formula.'


def build(r):
    life = int(r.inp['years']); T = TEXT
    wb = Workbook(); wi = wb.active; wi.title = 'Input'; _input_sheet(wi, r)
    ws = wb.create_sheet('RTE')
    last = 7 + life
    SOH = f"Input!$O$7:$O${last}"
    EFF_OK = ('OR(Input!$D$18<=0,Input!$D$18>1,Input!$D$19<=0,Input!$D$19>1,Input!$D$20<=0,Input!$D$20>1,Input!$D$23<=0,Input!$D$23>1,'
              'Input!$D$26<=0,Input!$D$26>1,Input!$D$27<=0,Input!$D$27>1,Input!$D$35<=0,Input!$D$35>1,Input!$D$36<=0,Input!$D$36>1)')

    def band(row, text, fill, c1=1, c2=19, h=None):
        ws.merge_cells(start_row=row, start_column=c1, end_row=row, end_column=c2)
        c = ws.cell(row, c1, text); c.fill = FILL(fill); c.font = WHITE_B; c.alignment = Alignment(vertical='center', wrap_text=True)
        if h: ws.row_dimensions[row].height = h

    def note(row, text, c1=1, c2=19, h=30):
        ws.merge_cells(start_row=row, start_column=c1, end_row=row, end_column=c2)
        c = ws.cell(row, c1, text); c.alignment = LEFTW; ws.row_dimensions[row].height = h

    band(1, T['A1'], '1F2937', h=26); note(2, T['A2'], h=18); ws.cell(2, 1).font = Font(italic=True, color='555555')
    note(4, 'Physical energy path & metering boundaries: see the RTE tab of the web tool (live diagram for any year).', h=18)
    band(11, T['A11'], '1F4E78')
    for i, k in enumerate(('A12', 'A13', 'A14')):
        note(12 + i, T[k])
    # side-by-side table
    band(16, T['A16'], 'B42318', 1, 9); band(16, T['K16'], '2459A9', 11, 19)
    for c, h in enumerate(T['h17'], start=1):
        if h:
            cell = ws.cell(17, c, h); cell.font = Font(bold=True, color='B42318' if c <= 9 else '2459A9')
            cell.fill = FILL('FDE8E7' if c <= 9 else 'E8F0FE'); cell.alignment = WRAP
    ws.row_dimensions[17].height = 42
    first, end = 18, 18 + life
    for y in range(life + 1):
        rr = 18 + y
        st = lambda col, yc: (f'=IF({yc}{rr}>Input!$D$8,"OUTSIDE PROJECT LIFE",IF(OR({col}{rr}="",NOT(ISNUMBER({col}{rr}))),"SOH NOT PROVIDED",'
                              f'IF(OR({col}{rr}<=0,{col}{rr}>1),"INVALID SOH",IF({EFF_OK},"INVALID INPUT / EFFICIENCY","VALID"))))')
        soh = f'=IFERROR(IF(INDEX({SOH},ROW()-17)="","",INDEX({SOH},ROW()-17)),"")'
        f = {
            'A': y, 'B': soh, 'C': st('B', 'A'),
            'D': f'=IF(C{rr}="VALID",Input!$D$12*B{rr}*Input!$D$35,"")',
            'E': f'=IF(C{rr}="VALID",D{rr}*Input!$D$18*Input!$D$19,"")',
            'F': f'=IF(C{rr}="VALID",E{rr}*Input!$D$20*Input!$D$23*Input!$D$26*Input!$D$27,"")',
            'G': f'=IF(AND(C{rr}="VALID",M{rr}="VALID",E{rr}>0,O{rr}>0),E{rr}/O{rr},"")',
            'H': f'=IF(AND(C{rr}="VALID",M{rr}="VALID",F{rr}>0,R{rr}>0),F{rr}/R{rr},"")',
            'I': f'=IF(C{rr}="VALID",Input!$D$40,"")',
            'K': y, 'L': soh, 'M': st('L', 'K'),
            'N': f'=IF(M{rr}="VALID",Input!$D$12*L{rr}*Input!$D$35,"")',
            'O': f'=IF(M{rr}="VALID",IF(AND(Input!$D$18>0,Input!$D$19>0,Input!$D$36>0),N{rr}/(Input!$D$18*Input!$D$19*Input!$D$36),""),"")',
            'P': f'=IF(M{rr}="VALID",IF(AND(Input!$D$20>0,Input!$D$23>0,Input!$D$26>0,Input!$D$27>0),O{rr}/(Input!$D$20*Input!$D$23*Input!$D$26*Input!$D$27),""),"")',
            'Q': f'=IF(M{rr}="VALID",Input!$D$40,"")', 'R': f'=IF(M{rr}="VALID",P{rr}+Q{rr},"")', 'S': f'=IF(M{rr}="VALID",Input!$D$36,"")'}
        for col, v in f.items():
            c = ws[f'{col}{rr}']; c.value = v; c.border = BOX
            c.number_format = '0.00%' if col in 'BGHL' else ('0.00' if col not in 'ACKM' else 'General')
    for col in ('C', 'M'):
        rng = f'{col}{first}:{col}{end}'
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{col}{first}="VALID"'], fill=FILL('E2F0D9')))
        ws.conditional_formatting.add(rng, FormulaRule(formula=[f'AND({col}{first}<>"VALID",{col}{first}<>"")'], fill=FILL('FCE8E6')))
    # formula definitions
    r0 = end + 2
    band(r0, T['A45'], '1F2937')
    for i, k in enumerate(('A46', 'A47', 'A48', 'A49', 'A50', 'A51', 'A52')):
        note(r0 + 1 + i, T[k], h=30)
    # loss trace
    t0 = r0 + 9
    band(t0, T['A54'], '17365D', 1, 24); note(t0 + 1, T['A55'], 1, 24)
    band(t0 + 3, T['A57'], '1F4E78', 1, 11); band(t0 + 3, T['M57'], '0F6B78', 13, 24)
    hr = t0 + 4
    for c, h in enumerate(T['h58'], start=1):
        if h:
            cell = ws.cell(hr, c, h); cell.font = WHITE_B; cell.fill = FILL('1F4E78' if c <= 11 else '0F6B78'); cell.alignment = WRAP
    ws.row_dimensions[hr].height = 54
    dcols = ['18', '19', '20', '21', '22', '24', '25', '27']
    for y in range(life + 1):
        rr, src = hr + 1 + y, 18 + y
        v = f'$C${src}="VALID"'; vm = f'$M${src}="VALID"'
        row = {'A': f'=A{src}', 'B': f'=IF({v},$D${src},"")'}
        prev = ['B']
        for j, col in enumerate('CDEFGHIJ'):
            row[col] = f'=IF({v},(' + '-'.join(f'{p}{rr}' for p in prev) + f')*(1-Input!$D${dcols[j]}),"")'
            prev.append(col)
        row['K'] = f'=IF({v},B{rr}*(' + '*'.join(f'Input!$D${c}' for c in dcols) + '),"")'
        row['M'] = f'=K{src}'; row['N'] = f'=IF({vm},$N${src},"")'
        row['O'] = f'=IF(AND({vm},Input!$D$36>0),N{rr}/Input!$D$36-N{rr},"")'
        chain = ['Input!$D$36']
        for j, col in enumerate('PQRSTUVW'):
            prevden = '*'.join(chain)
            chain.append(f'Input!$D${dcols[j]}')
            den = '*'.join(chain)
            conds = ','.join(f'{c}>0' for c in chain)
            row[col] = f'=IF(AND({vm},{conds}),N{rr}/({den})-N{rr}/({prevden}),"")'
        row['X'] = f'=IF(AND({vm},{",".join(c + ">0" for c in chain)}),N{rr}/({"*".join(chain)}),"")'
        for col, val in row.items():
            c = ws[f'{col}{rr}']; c.value = val; c.border = BOX
            c.number_format = 'General' if col in 'AM' else ('0.00' if col in 'BKNX' else '0.000')
    endt = hr + 1 + life
    note(endt + 2, T['A86'], 1, 24)
    # register
    g0 = endt + 4
    band(g0, T['A88'], '17365D', 1, 6)
    for c, h in enumerate(T['h89'], start=1):
        cell = ws.cell(g0 + 1, c, h); cell.font = WHITE_B; cell.fill = FILL('1F4E78'); cell.alignment = WRAP
    cellmap = {'Input!C18': 'D18', 'Input!C19': 'D19', 'Input!C20': 'D20', 'Input!C21': 'D21', 'Input!C22': 'D22', 'Input!C23': 'D23',
               'Input!C24': 'D24', 'Input!C25': 'D25', 'Input!C26': 'D26', 'Input!C27': 'D27'}
    for i, reg in enumerate(TEXT['reg']):
        rr = g0 + 2 + i
        vals = [reg[0], reg[1], f'=Input!${cellmap[reg[1]][0]}${cellmap[reg[1]][1:]}', f'=1-C{rr}', reg[4], reg[5]]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(rr, c, v); cell.border = BOX
            if c == 3: cell.number_format = '0.000000'
            if c == 4: cell.number_format = '0.000%'
            if 'subtotal' in reg[0]:
                cell.fill = FILL('F3F4F6'); cell.font = Font(italic=True)
    note(g0 + 13, T['A101'], 1, 6)
    for c in range(1, 25):
        ws.column_dimensions[get_column_letter(c)].width = 13
    ws.column_dimensions['A'].width = 22; ws.column_dimensions['C'].width = 16; ws.column_dimensions['M'].width = 16
    ws.freeze_panes = 'A18'
    buf = io.BytesIO(); wb.save(buf)
    return buf.getvalue()
