"""'BirdsEye / DutyCycle as Excel (live formulas)' — same formulas as the validation workbook sheets.

Sheet 'Input' is the same as in the RTE download (Input!D41 = number of containers, i.e. Summary!F17;
Input!O7.. = SOH by year). Rows follow the project life.
"""
import io

from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill

from core.be_dc_views import BE_HDR, DC_HDR, SITE_HDR
from core.rte_excel import _input_sheet

HEAD = PatternFill('solid', fgColor='F2F2F2')
TRUEF, FALSEF = PatternFill('solid', fgColor='FCE8E6'), PatternFill('solid', fgColor='E2F0D9')
EFF = 'Input!$D$12*Input!$D$18*Input!$D$19*Input!$D$20*Input!$D$23*Input!$D$26*Input!$D$27'


def _hdr(ws, row, col0, names):
    for j, h in enumerate(names):
        c = ws.cell(row, col0 + j, h); c.font = Font(bold=True); c.fill = HEAD
        c.alignment = Alignment(wrap_text=True, vertical='center', horizontal='center')
    ws.row_dimensions[row].height = 32


def _tf(ws, rng, first):
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{first}=TRUE'], fill=TRUEF))
    ws.conditional_formatting.add(rng, FormulaRule(formula=[f'{first}=FALSE'], fill=FALSEF))


def birdseye_workbook(r):
    life = int(r.inp['years'])
    wb = Workbook(); wi = wb.active; wi.title = 'Input'; _input_sheet(wi, r)
    ws = wb.create_sheet('BirdsEye')
    _hdr(ws, 1, 1, BE_HDR)
    last = 2 + life
    for i in range(life + 1):
        n = 2 + i
        f = {'A': i + 1, 'B': '=Input!$D$12', 'C': f'=Input!O{7 + i}', 'D': f'=B{n}*C{n}', 'E': f'=D{n}*Input!$D$35', 'F': f'=E{n}*Input!$D$36',
             'G': f'=Input!$D$18*F{n}', 'H': f'=G{n}*Input!$D$19', 'I': f'=H{n}*Input!$D$20', 'J': f'=I{n}*Input!$D$23', 'K': f'=J{n}*Input!$D$26',
             'L': f'=K{n}*Input!$D$27', 'M': '=(Input!$D$29/1000/MAX(0.001,Input!$D$16))*Input!$D$41', 'N': f'=L{n}-M{n}', 'O': f'=N{n}*Input!$D$32',
             'P': f'={EFF}-M{n}', 'Q': f'=P{n}*Input!$D$33', 'R': f'=O{n}<=Q{n}'}
        for col, v in f.items():
            c = ws[f'{col}{n}']; c.value = v
            c.number_format = '0.00%' if col == 'C' else ('General' if col in 'AR' else '0.00')
    _tf(ws, f'R2:R{last}', 'R2')
    h = max(29, last + 4)                      # site-aux block (workbook: L29:R55)
    _hdr(ws, h, 12, SITE_HDR)
    for i in range(life + 1):
        n, src = h + 1 + i, 2 + i
        f = {'L': i + 1, 'M': '=Input!$D$30/1000/MAX(0.001,Input!$D$16)', 'N': f'=N{src}-M{n}', 'O': f'=N{n}*Input!$D$32',
             'P': f'={EFF}-M{n}', 'Q': f'=P{n}*Input!$D$33', 'R': f'=O{n}<=Q{n}'}
        for col, v in f.items():
            c = ws[f'{col}{n}']; c.value = v; c.number_format = 'General' if col in 'LR' else '0.00'
    _tf(ws, f'R{h + 1}:R{h + 1 + life}', f'R{h + 1}')
    for col, w in zip('ABCDEFGHIJKLMNOPQR', [6, 13, 8, 15, 9, 9, 14, 11, 10, 10, 10, 12, 18, 15, 18, 15, 13, 12]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = 'B2'
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()


def duty_workbook(r):
    life = int(r.inp['years'])
    wb = Workbook(); wi = wb.active; wi.title = 'Input'; _input_sheet(wi, r)
    ws = wb.create_sheet('DutyCycle')
    _hdr(ws, 1, 1, DC_HDR)
    for i in range(life):
        n = 2 + i
        f = {'A': i + 1, 'B': f'=Input!O{7 + i}', 'C': '=Input!$D$16', 'D': '=Input!$D$9', 'E': f'=Input!$D$12*B{n}', 'F': f'=D{n}*E{n}',
             'G': f'=F{n}*Input!$D$18', 'H': f'=G{n}*Input!$D$19', 'I': f'=H{n}*Input!$D$20', 'J': f'=I{n}*Input!$D$23', 'K': f'=J{n}*Input!$D$26',
             'L': f'=K{n}*Input!$D$27', 'M': f'=L{n}', 'N': '=Input!$D$29/1000*Input!$D$9', 'O': f'=M{n}-N{n}', 'P': f'=O{n}*Input!$D$32',
             'Q': '=(Input!$D$12*Input!$D$18*Input!$D$19*Input!$D$26*Input!$D$27*Input!$D$20*Input!$D$23)*Input!$D$16*Input!$D$9',
             'R': f'=Q{n}*Input!$D$33', 'S': f'=P{n}<=R{n}'}
        for col, v in f.items():
            c = ws[f'{col}{n}']; c.value = v
            c.number_format = '0.00%' if col == 'B' else ('General' if col in 'ACDS' else '#,##0.00')
    _tf(ws, f'S2:S{1 + life}', 'S2')
    for col, w in zip('ABCDEFGHIJKLMNOPQRS', [6, 9, 9, 9, 13, 16, 14, 12, 12, 12, 12, 12, 15, 11, 14, 16, 15, 13, 12]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = 'B2'
    buf = io.BytesIO(); wb.save(buf); return buf.getvalue()
