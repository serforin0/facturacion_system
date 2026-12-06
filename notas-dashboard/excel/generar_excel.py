"""Genera notas-calificaciones.xlsx: la versión en Excel del panel de notas.

Uso:  python3 generar_excel.py [salida.xlsx] [--secciones 8] [--capacidad 60]
Requiere: openpyxl
"""

import argparse
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

MAX_MARKS = 24
FIRST_ROW = 8
CONFIG = "Configuración"
SECTIONS = "Secciones"

# Pesos: (nombre definido, etiqueta, peso)
MT_WEIGHTS = [
    ("MT_PART", "Participación", 10),
    ("MT_TAREA", "Tarea", 5),
    ("MT_EXAMEN", "Examen", 20),
    ("MT_COMP", "Composición", 5),
]
FL_WEIGHTS = [
    ("FL_PART", "Participación", 10),
    ("FL_TAREA", "Tarea", 5),
    ("FL_EXAMEN", "Examen", 20),
    ("FL_COMP", "Composición", 5),
    ("FL_ORAL", "Examen Oral", 20),
]
SHORT = {"Participación": "Part.", "Tarea": "Tarea", "Examen": "Examen", "Composición": "Comp.", "Examen Oral": "Oral"}
MT_MAX = "SUM(MT_PART,MT_TAREA,MT_EXAMEN,MT_COMP)"
FL_MAX = "SUM(FL_PART,FL_TAREA,FL_EXAMEN,FL_COMP,FL_ORAL)"

# Columnas de una hoja de sección
C_NUM, C_NAME = 1, 2
MT_W0 = 3                                  # marcas MT: C..Z
MT_C0 = MT_W0 + MAX_MARKS                  # O: Part, P: Tarea, Q: Examen, R: Comp
MT_TOTAL = MT_C0 + len(MT_WEIGHTS)         # S
FL_W0 = MT_TOTAL + 1                       # marcas FL
FL_C0 = FL_W0 + MAX_MARKS                  # AF..AJ
FL_TOTAL = FL_C0 + len(FL_WEIGHTS)         # AK
C_FINAL = FL_TOTAL + 1                     # AL
C_STATE = C_FINAL + 1                      # AM
MARKS_MT_CELL = "$C$2"
MARKS_FL_CELL = "$D$2"
CUPO_CELL = "$C$3"
INDEX_ROW = 4

# Columnas de la hoja «Secciones»
S_FIRST_ROW = 5
S_CODE, S_DAYS, S_TIME, S_SUBJECT, S_CUPO, S_WMT, S_WFL = range(2, 9)          # B..H (editables)
S_ENROLLED, S_AVG_MT, S_AVG_FL, S_AVG_FINAL, S_PASSED, S_PCT, S_BEST, S_LINK = range(9, 17)  # I..P

# Secciones de ejemplo: (código, días, horario, materia/nivel, cupo, marcas posibles MT, marcas posibles FL)
DEFAULT_SECTIONS = [
    ("LM68-001", "Lun - Mié", "6:00 - 8:00 PM", "Inglés I", 25, 10, 10),
    ("MJ68-001", "Mar - Jue", "6:00 - 8:00 PM", "Inglés I", 25, 16, 16),
    ("LM810-001", "Lun - Mié", "8:00 - 10:00 PM", "Inglés II", 25, 16, 16),
    ("MJ810-001", "Mar - Jue", "8:00 - 10:00 PM", "Inglés II", 25, 16, 16),
    ("S812-001", "Sáb", "8:00 AM - 12:00 PM", "Inglés III", 25, 8, 8),
    ("V68-001", "Vie", "6:00 - 8:00 PM", "Conversación", 25, 8, 8),
]

# Estilo
INDIGO, MT_BLUE, FL_PURPLE = "4F46E5", "0EA5E9", "8B5CF6"
fill = lambda hex_: PatternFill("solid", start_color=hex_, end_color=hex_)
font = lambda **kw: Font(name="Calibri", **kw)
F_TITLE = font(size=18, bold=True, color="1C2233")
F_HEAD = font(size=10, bold=True, color="1C2233")
F_WHITE = font(size=11, bold=True, color="FFFFFF")
F_MUTED = font(size=9, color="6B7386")
F_BOLD = font(size=11, bold=True)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
thin = Side(style="thin", color="E4E7EE")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
FILL_MT, FILL_MT_SOFT = fill(MT_BLUE), fill("E6F6FD")
FILL_FL, FILL_FL_SOFT = fill(FL_PURPLE), fill("F3EEFE")
FILL_HEAD, FILL_CALC = fill("F5F6FA"), fill("EEF0FF")
FILL_OFF = fill("E5E7EB")
FILL_UNUSED = fill("F1F2F5")
# Cualquier valor (x, 1, ✓) se muestra como ✓; un 0 se muestra como –
MARK_FORMAT = '"✓";"✓";"–";"✓"'
FILL_BAD, FONT_BAD = fill("FEE2E2"), font(color="DC2626", bold=True)


def style_range(ws, ref, **kw):
    for row in ws[ref]:
        for c in row:
            for k, v in kw.items():
                setattr(c, k, v)


def merge(ws, ref, value, **kw):
    ws.merge_cells(ref)
    ws[ref.split(":")[0]].value = value
    style_range(ws, ref, **kw)


def build_config(wb, capacity):
    ws = wb.create_sheet(CONFIG)
    ws.sheet_view.showGridLines = False
    for c, w in zip("ABCDEF", (3, 26, 12, 3, 26, 12)):
        ws.column_dimensions[c].width = w
    ws["B1"] = "Configuración y reglas"
    ws["B1"].font = F_TITLE

    def table(top, left, title, weights, header_fill):
        lc, vc = col(left), col(left + 1)
        merge(ws, f"{lc}{top}:{vc}{top}", title, font=F_WHITE, fill=header_fill, alignment=CENTER)
        ws[f"{lc}{top + 1}"], ws[f"{vc}{top + 1}"] = "Componente", "Peso (pts)"
        style_range(ws, f"{lc}{top + 1}:{vc}{top + 1}", font=F_HEAD, fill=FILL_HEAD, border=BORDER)
        for i, (nm, label, w) in enumerate(weights):
            r = top + 2 + i
            ws[f"{lc}{r}"], ws[f"{vc}{r}"] = label, w
            ws[f"{vc}{r}"].alignment = CENTER
            style_range(ws, f"{lc}{r}:{vc}{r}", border=BORDER)
            wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{CONFIG}'!${vc}${r}")
        r = top + 2 + len(weights)
        ws[f"{lc}{r}"], ws[f"{vc}{r}"] = "Total", f"=SUM({vc}{top + 2}:{vc}{r - 1})"
        style_range(ws, f"{lc}{r}:{vc}{r}", font=F_BOLD, border=BORDER, fill=FILL_HEAD)
        ws[f"{vc}{r}"].alignment = CENTER

    table(3, 2, "Mitad de ciclo (MT)", MT_WEIGHTS, FILL_MT)
    table(3, 5, "Segunda mitad (FL)", FL_WEIGHTS, FILL_FL)

    ws["B12"], ws["C12"] = "Nota mínima para aprobar", 70
    ws["C12"].alignment = CENTER
    style_range(ws, "B12:C12", border=BORDER, font=F_BOLD)
    wb.defined_names["NOTA_APROB"] = DefinedName("NOTA_APROB", attr_text=f"'{CONFIG}'!$C$12")

    notes = [
        "Cómo se calcula",
        "• Cada componente se registra sobre 100 y vale  nota / 100 × peso.  Ej.: 80 en el examen de MT = 80/100 × 20 = 16 pts.",
        "• La Participación se lleva con marcas: en cada clase marca la celda del estudiante que participó (escribe x o 1; se ve ✓).",
        "   Puntos = marcas / marcas posibles × 10.  Ej.: 9 marcas de 10 posibles = 9/10;  12 de 16 = 7.5/10.",
        "   Las marcas posibles de cada mitad se fijan por sección en «Secciones». Un 0 se ve como – y no cuenta.",
        "• Un componente sin nota aporta 0 puntos.  Nota final = Total MT (/40) + Total FL (/60).",
        "",
        "Cómo usar",
        "• En la hoja «Secciones» defines cada sección: código, días, horario, materia, cupo y marcas posibles de MT y FL.",
        "  Cada sección tiene su propia pestaña; el enlace «Abrir →» te lleva a ella.",
        "• Cupo = número de estudiantes. La hoja de la sección muestra esa cantidad de filas numeradas listas para llenar;",
        f"  si se inscribe alguien más, sube el cupo (máximo {capacity}) y aparecen más filas. No hay que insertar filas ni columnas.",
        "• Escribe los estudiantes en la columna B y las notas en las celdas blancas. Las celdas de color se calculan solas.",
        "• Si cambias un código, puedes renombrar también la pestaña (clic derecho → Cambiar nombre); las fórmulas se actualizan solas.",
        "• Las columnas de marcas se pueden contraer con los botones [–] de arriba para ver solo los componentes.",
        "• Los pesos y la nota de aprobación se pueden cambiar en esta hoja; todo se recalcula.",
    ]
    for i, text in enumerate(notes):
        c = ws[f"B{14 + i}"]
        c.value = text
        if text in ("Cómo se calcula", "Cómo usar"):
            c.font = font(size=12, bold=True, color=INDIGO)


def build_section(wb, title, srow, capacity, students=()):
    """Hoja de una sección. Sus datos generales viven en la fila `srow` de «Secciones»."""
    last_row = FIRST_ROW + capacity - 1
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = INDIGO
    sec = lambda c: f"'{SECTIONS}'!${col(c)}${srow}"

    ws.column_dimensions[col(C_NUM)].width = 5
    ws.column_dimensions[col(C_NAME)].width = 28
    for c in list(range(MT_W0, MT_W0 + MAX_MARKS)) + list(range(FL_W0, FL_W0 + MAX_MARKS)):
        ws.column_dimensions[col(c)].width = 4.3
    for c in list(range(MT_C0, MT_TOTAL)) + list(range(FL_C0, FL_TOTAL)):
        ws.column_dimensions[col(c)].width = 9.5
    for c in (MT_TOTAL, FL_TOTAL, C_FINAL):
        ws.column_dimensions[col(c)].width = 11
    ws.column_dimensions[col(C_STATE)].width = 12
    ws.column_dimensions.group(col(MT_W0), col(MT_W0 + MAX_MARKS - 1), outline_level=1, hidden=False)
    ws.column_dimensions.group(col(FL_W0), col(FL_W0 + MAX_MARKS - 1), outline_level=1, hidden=False)

    # Encabezado: datos de la sección tomados de «Secciones»
    ws["A1"] = "Sección"
    ws["A1"].font = F_MUTED
    ws["A1"].alignment = Alignment(vertical="center")
    ws["B1"] = f'=IF({sec(S_CODE)}="","(sin código)",{sec(S_CODE)})'
    ws["B1"].font = F_TITLE
    merge(ws, "C1:R1",
          f'=TRIM({sec(S_SUBJECT)}&IF({sec(S_DAYS)}="",""," · "&{sec(S_DAYS)})&IF({sec(S_TIME)}="",""," · "&{sec(S_TIME)}))',
          font=font(size=13, color="6B7386"), alignment=Alignment(vertical="center"))
    ws.row_dimensions[1].height = 30
    ws["A2"], ws["C2"], ws["D2"] = "Marcas posibles MT / FL", f"={sec(S_WMT)}", f"={sec(S_WFL)}"
    ws["A3"], ws["C3"] = "Cupo (nº de estudiantes)", f"={sec(S_CUPO)}"
    ws["D3"] = "↺ se cambian en «Secciones»"
    ws["D3"].font = F_MUTED
    ws["D3"].hyperlink = f"#'{SECTIONS}'!A{srow}"
    for r in (2, 3):
        ws.merge_cells(f"A{r}:B{r}")
        ws[f"A{r}"].font = F_HEAD
        ws[f"A{r}"].alignment = Alignment(horizontal="right", vertical="center")
    for ref in ("C2", "D2", "C3"):
        ws[ref].font = font(size=12, bold=True, color=INDIGO)
        ws[ref].alignment = CENTER
        ws[ref].fill = FILL_CALC

    rng = lambda c: f"${col(c)}${FIRST_ROW}:${col(c)}${last_row}"
    names = rng(C_NAME)
    cnt = f"COUNTA({names})"
    stats = [
        ("Inscritos / cupo", f"={cnt}&\" / \"&{CUPO_CELL}", "@"),
        ("Promedio final /100", f'=IF({cnt}=0,"",AVERAGE({rng(C_FINAL)}))', "0.00"),
        ("Promedio MT /40", f'=IF({cnt}=0,"",AVERAGE({rng(MT_TOTAL)}))', "0.00"),
        ("Promedio FL /60", f'=IF({cnt}=0,"",AVERAGE({rng(FL_TOTAL)}))', "0.00"),
        ("Aprobados", f'=IF({cnt}=0,"",COUNTIF({rng(C_STATE)},"Aprobado")&" de "&{cnt})', "@"),
        ("Nota más alta", f'=IF({cnt}=0,"",MAX({rng(C_FINAL)}))', "0.00"),
    ]
    for i, (label, formula, fmt) in enumerate(stats):
        c0 = 10 + i * 4
        a, b = col(c0), col(c0 + 3)
        accent = i == 1
        merge(ws, f"{a}2:{b}2", label, font=font(size=9, bold=True, color="FFFFFF" if accent else "6B7386"),
              alignment=CENTER, fill=fill(INDIGO) if accent else FILL_HEAD)
        merge(ws, f"{a}3:{b}3", formula, font=font(size=16, bold=True, color="FFFFFF" if accent else "1C2233"),
              alignment=CENTER, fill=fill(INDIGO) if accent else FILL_HEAD)
        ws[f"{a}3"].number_format = fmt
    ws.row_dimensions[3].height = 28

    # Fila auxiliar con el número de marca (oculta), usada para contar solo las marcas posibles
    for k in range(MAX_MARKS):
        ws.cell(INDEX_ROW, MT_W0 + k, k + 1)
        ws.cell(INDEX_ROW, FL_W0 + k, k + 1)
    ws.row_dimensions[INDEX_ROW].hidden = True

    # Encabezados de la tabla
    merge(ws, "A5:A7", "Nº", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    merge(ws, "B5:B7", "Estudiante", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    merge(ws, f"{col(MT_W0)}5:{col(MT_TOTAL)}5", f'="MITAD DE CICLO (MT) · "&{MT_MAX}&" pts"',
          font=F_WHITE, fill=FILL_MT, alignment=CENTER)
    merge(ws, f"{col(FL_W0)}5:{col(FL_TOTAL)}5", f'="SEGUNDA MITAD (FL) · "&{FL_MAX}&" pts"',
          font=F_WHITE, fill=FILL_FL, alignment=CENTER)
    merge(ws, f"{col(C_FINAL)}5:{col(C_FINAL)}7", "Nota final\n/100", font=F_WHITE, fill=fill(INDIGO), alignment=CENTER, border=BORDER)
    merge(ws, f"{col(C_STATE)}5:{col(C_STATE)}7", "Estado", font=F_WHITE, fill=fill(INDIGO), alignment=CENTER, border=BORDER)
    for w0, c0, total, soft in ((MT_W0, MT_C0, MT_TOTAL, FILL_MT_SOFT), (FL_W0, FL_C0, FL_TOTAL, FILL_FL_SOFT)):
        merge(ws, f"{col(w0)}6:{col(w0 + MAX_MARKS - 1)}6", "Participación: marcas por clase (x o 1 = ✓)", font=F_HEAD, fill=soft, alignment=CENTER, border=BORDER)
        merge(ws, f"{col(c0)}6:{col(total)}6", "Componentes (nota sobre 100)", font=F_HEAD, fill=soft, alignment=CENTER, border=BORDER)
    for k in range(MAX_MARKS):
        ws.cell(7, MT_W0 + k, k + 1)
        ws.cell(7, FL_W0 + k, k + 1)
    for c0, weights, total, half in ((MT_C0, MT_WEIGHTS, MT_TOTAL, "MT"), (FL_C0, FL_WEIGHTS, FL_TOTAL, "FL")):
        for i, (nm, label, _) in enumerate(weights):
            prefix = SHORT[label]
            ws.cell(7, c0 + i, f'="{prefix}"&CHAR(10)&"("&{nm}&" pts)"')
        names_sum = ",".join(n for n, _, _ in weights)
        ws.cell(7, total, f'="Total {half}"&CHAR(10)&"/"&SUM({names_sum})')
    style_range(ws, f"{col(MT_W0)}7:{col(FL_TOTAL)}7", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    ws.row_dimensions[7].height = 30

    # Filas de estudiantes (todas las de la capacidad; las que pasan del cupo se ven en gris)
    for i in range(capacity):
        r = FIRST_ROW + i
        n = f"${col(C_NAME)}{r}"
        ws.cell(r, C_NUM, f'=IF({i + 1}<={CUPO_CELL},{i + 1},"")')
        for w0, c0, total, weights, marks_cell in (
            (MT_W0, MT_C0, MT_TOTAL, MT_WEIGHTS, MARKS_MT_CELL),
            (FL_W0, FL_C0, FL_TOTAL, FL_WEIGHTS, MARKS_FL_CELL),
        ):
            marks = f"{col(w0)}{r}:{col(w0 + MAX_MARKS - 1)}{r}"
            idx = f"${col(w0)}${INDEX_ROW}:${col(w0 + MAX_MARKS - 1)}${INDEX_ROW}"
            part_w = weights[0][0]
            count = f'SUMPRODUCT(({idx}<={marks_cell})*({marks}<>"")*({marks}<>0))'
            part_pts = f"MIN({count}/{marks_cell},1)*{part_w}"
            ws.cell(r, c0, f'=IF({n}="","",ROUND({part_pts},2)&"/"&{part_w})')
            terms = "+".join([part_pts] + [f"N({col(c0 + j)}{r})/100*{nm}" for j, (nm, _, _) in enumerate(weights) if j > 0])
            ws.cell(r, total, f'=IF({n}="","",{terms})')
        ws.cell(r, C_FINAL, f'=IF({n}="","",{col(MT_TOTAL)}{r}+{col(FL_TOTAL)}{r})')
        ws.cell(r, C_STATE, f'=IF({n}="","",IF(ROUND({col(C_FINAL)}{r},2)>=NOTA_APROB,"Aprobado","Reprobado"))')

    style_range(ws, f"A{FIRST_ROW}:{col(C_STATE)}{last_row}", border=BORDER, alignment=CENTER, number_format="0.##")
    style_range(ws, f"A{FIRST_ROW}:A{last_row}", font=F_MUTED, number_format="0")
    style_range(ws, f"B{FIRST_ROW}:B{last_row}", alignment=LEFT, number_format="@")
    for c in (MT_C0, FL_C0):
        style_range(ws, f"{col(c)}{FIRST_ROW}:{col(c)}{last_row}", fill=FILL_CALC, font=F_BOLD, number_format="@")
    for w0 in (MT_W0, FL_W0):
        style_range(ws, f"{col(w0)}{FIRST_ROW}:{col(w0 + MAX_MARKS - 1)}{last_row}", number_format=MARK_FORMAT,
                    font=font(size=11, bold=True, color="047857"))
    for c, soft in ((MT_TOTAL, FILL_MT_SOFT), (FL_TOTAL, FILL_FL_SOFT)):
        style_range(ws, f"{col(c)}{FIRST_ROW}:{col(c)}{last_row}", fill=soft, font=F_BOLD, number_format="0.00")
    style_range(ws, f"{col(C_FINAL)}{FIRST_ROW}:{col(C_FINAL)}{last_row}", font=font(size=12, bold=True), number_format="0.00")

    # Validación 0-100 en las celdas de captura
    score_dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True,
                              showErrorMessage=True, errorTitle="Nota inválida", error="La nota debe estar entre 0 y 100.")
    ws.add_data_validation(score_dv)
    for c_from, c_to in ((MT_C0 + 1, MT_TOTAL - 1), (FL_C0 + 1, FL_TOTAL - 1)):
        score_dv.add(f"{col(c_from)}{FIRST_ROW}:{col(c_to)}{last_row}")

    # Cupo: nombre escrito fuera del cupo en rojo; filas fuera del cupo en gris
    row_no = f"(ROW()-{FIRST_ROW - 1})"
    ws.conditional_formatting.add(f"B{FIRST_ROW}:B{last_row}",
                                  FormulaRule(formula=[f'AND({row_no}>{CUPO_CELL},$B{FIRST_ROW}<>"")'],
                                              fill=FILL_BAD, font=FONT_BAD, stopIfTrue=True))
    ws.conditional_formatting.add(f"A{FIRST_ROW}:{col(C_STATE)}{last_row}",
                                  FormulaRule(formula=[f"{row_no}>{CUPO_CELL}"], fill=FILL_UNUSED, stopIfTrue=True))
    # Marcas fuera de las posibles en gris; marcas puestas en verde
    for w0, marks_cell in ((MT_W0, MARKS_MT_CELL), (FL_W0, MARKS_FL_CELL)):
        ref = f"{col(w0)}7:{col(w0 + MAX_MARKS - 1)}{last_row}"
        ws.conditional_formatting.add(ref, FormulaRule(formula=[f"{col(w0)}${INDEX_ROW}>{marks_cell}"],
                                                       fill=FILL_OFF, font=font(color="9CA3AF"), stopIfTrue=True))
        cell = f"{col(w0)}{FIRST_ROW}"
        ws.conditional_formatting.add(f"{col(w0)}{FIRST_ROW}:{col(w0 + MAX_MARKS - 1)}{last_row}",
                                      FormulaRule(formula=[f'AND({cell}<>"",{cell}<>0)'], fill=fill("DCFCE7")))
    # Nota final y estado por colores
    final = f"{col(C_FINAL)}{FIRST_ROW}:{col(C_STATE)}{last_row}"
    fc = f"${col(C_FINAL)}{FIRST_ROW}"
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'AND({fc}<>"",ROUND({fc},2)>=NOTA_APROB)'],
                                                     fill=fill("DCFCE7"), font=font(color="047857", bold=True), stopIfTrue=True))
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'AND({fc}<>"",{fc}>=NOTA_APROB-10)'],
                                                     fill=fill("FEF3C7"), font=font(color="B45309", bold=True), stopIfTrue=True))
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'{fc}<>""'], fill=FILL_BAD, font=FONT_BAD))
    for c, color, mx in ((MT_TOTAL, MT_BLUE, MT_MAX), (FL_TOTAL, FL_PURPLE, FL_MAX)):
        ws.conditional_formatting.add(f"{col(c)}{FIRST_ROW}:{col(c)}{last_row}",
                                      DataBarRule(start_type="num", start_value=0, end_type="formula", end_value=mx, color=color))

    for i, (name, mt_marks, mt_scores, fl_marks, fl_scores) in enumerate(students):
        r = FIRST_ROW + i
        ws.cell(r, C_NAME, name)
        for k, v in enumerate(mt_marks):
            ws.cell(r, MT_W0 + k, v)
        for j, v in enumerate(mt_scores):
            ws.cell(r, MT_C0 + 1 + j, v)
        for k, v in enumerate(fl_marks):
            ws.cell(r, FL_W0 + k, v)
        for j, v in enumerate(fl_scores):
            ws.cell(r, FL_C0 + 1 + j, v)

    ws.freeze_panes = ws.cell(FIRST_ROW, MT_W0)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "5:7"
    return ws


def build_sections_sheet(wb, sections, capacity):
    """Hoja «Secciones»: datos editables de cada sección y sus resultados."""
    ws = wb.create_sheet(SECTIONS, 0)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "1C2233"
    widths = {1: 3, S_CODE: 14, S_DAYS: 13, S_TIME: 19, S_SUBJECT: 20, S_CUPO: 9, S_WMT: 11, S_WFL: 11,
              S_ENROLLED: 11, S_AVG_MT: 10, S_AVG_FL: 10, S_AVG_FINAL: 11, S_PASSED: 11, S_PCT: 12, S_BEST: 10, S_LINK: 10}
    for c, w in widths.items():
        ws.column_dimensions[col(c)].width = w
    ws["B1"] = "Secciones"
    ws["B1"].font = F_TITLE
    ws["B2"] = ("Edita las celdas blancas: código, días, horario, materia, cupo (nº de estudiantes) y marcas posibles de participación. "
                "Los resultados se calculan solos. «Abrir →» lleva a la hoja de cada sección.")
    ws["B2"].font = F_MUTED

    merge(ws, f"{col(S_CODE)}3:{col(S_WFL)}3", "DATOS DE LA SECCIÓN (editable)", font=F_WHITE, fill=fill(INDIGO), alignment=CENTER)
    merge(ws, f"{col(S_ENROLLED)}3:{col(S_LINK)}3", "RESULTADOS (automático)", font=F_WHITE, fill=fill("1C2233"), alignment=CENTER)
    headers = {S_CODE: "Código", S_DAYS: "Días", S_TIME: "Horario", S_SUBJECT: "Materia / nivel", S_CUPO: "Cupo\n(nº est.)",
               S_WMT: "Marcas\nposibles MT", S_WFL: "Marcas\nposibles FL", S_ENROLLED: "Inscritos", S_AVG_MT: "Prom. MT\n/40",
               S_AVG_FL: "Prom. FL\n/60", S_AVG_FINAL: "Prom. final\n/100", S_PASSED: "Aprobados", S_PCT: "% aprobados",
               S_BEST: "Nota más\nalta", S_LINK: "Hoja"}
    for c, h in headers.items():
        cell = ws.cell(4, c, h)
        cell.font, cell.fill, cell.alignment, cell.border = F_HEAD, FILL_HEAD, CENTER, BORDER
    ws.row_dimensions[4].height = 32

    last = S_FIRST_ROW + len(sections) - 1
    rng = lambda c: f"${col(c)}${FIRST_ROW}:${col(c)}${FIRST_ROW + capacity - 1}"
    for i, (sheet, data) in enumerate(sections):
        r = S_FIRST_ROW + i
        for c, v in zip(range(S_CODE, S_WFL + 1), data):
            ws.cell(r, c, v)
        s = f"'{sheet}'!"
        cnt = f"COUNTA({s}{rng(C_NAME)})"
        results = {
            S_ENROLLED: (f"={cnt}", "0"),
            S_AVG_MT: (f'=IF({cnt}=0,"",AVERAGE({s}{rng(MT_TOTAL)}))', "0.00"),
            S_AVG_FL: (f'=IF({cnt}=0,"",AVERAGE({s}{rng(FL_TOTAL)}))', "0.00"),
            S_AVG_FINAL: (f'=IF({cnt}=0,"",AVERAGE({s}{rng(C_FINAL)}))', "0.00"),
            S_PASSED: (f'=COUNTIF({s}{rng(C_STATE)},"Aprobado")', "0"),
            S_PCT: (f'=IF({cnt}=0,"",COUNTIF({s}{rng(C_STATE)},"Aprobado")/{cnt})', "0%"),
            S_BEST: (f'=IF({cnt}=0,"",MAX({s}{rng(C_FINAL)}))', "0.00"),
            S_LINK: ("Abrir →", "@"),
        }
        for c, (v, fmt) in results.items():
            ws.cell(r, c, v).number_format = fmt
        link = ws.cell(r, S_LINK)
        link.hyperlink = f"#'{sheet}'!A1"
        link.font = font(color=INDIGO, bold=True, underline="single")
        for c in range(S_CODE, S_LINK + 1):
            cell = ws.cell(r, c)
            cell.border = BORDER
            cell.alignment = CENTER if c not in (S_SUBJECT,) else LEFT
            if c >= S_ENROLLED and c != S_LINK:
                cell.fill = FILL_HEAD
        ws.cell(r, S_CODE).font = font(size=12, bold=True, color=INDIGO)
        ws.cell(r, S_AVG_FINAL).font = F_BOLD

    code_rng = f"${col(S_CODE)}${S_FIRST_ROW}:${col(S_CODE)}${last}"
    first_code = f"{col(S_CODE)}{S_FIRST_ROW}"
    dv_code = DataValidation(type="custom", formula1=f"COUNTIF({code_rng},{first_code})=1", allow_blank=True,
                             showErrorMessage=True, errorTitle="Código repetido", error="Ya existe una sección con ese código.")
    dv_cupo = DataValidation(type="whole", operator="between", formula1="1", formula2=str(capacity), showErrorMessage=True,
                             errorTitle="Cupo", error=f"El cupo debe ser un número entero entre 1 y {capacity}.")
    dv_weeks = DataValidation(type="whole", operator="between", formula1="1", formula2=str(MAX_MARKS), showErrorMessage=True,
                              errorTitle="Marcas posibles", error=f"Escribe un número entero entre 1 y {MAX_MARKS}.")
    for dv, c in ((dv_code, S_CODE), (dv_cupo, S_CUPO)):
        ws.add_data_validation(dv)
        dv.add(f"{col(c)}{S_FIRST_ROW}:{col(c)}{last}")
    ws.add_data_validation(dv_weeks)
    dv_weeks.add(f"{col(S_WMT)}{S_FIRST_ROW}:{col(S_WFL)}{last}")

    enrolled, cupo, final = (f"{col(c)}{S_FIRST_ROW}" for c in (S_ENROLLED, S_CUPO, S_AVG_FINAL))
    ws.conditional_formatting.add(f"{col(S_ENROLLED)}{S_FIRST_ROW}:{col(S_ENROLLED)}{last}",
                                  FormulaRule(formula=[f"{enrolled}>{cupo}"], fill=FILL_BAD, font=FONT_BAD))
    avg_ref = f"{col(S_AVG_FINAL)}{S_FIRST_ROW}:{col(S_AVG_FINAL)}{last}"
    ws.conditional_formatting.add(avg_ref, FormulaRule(formula=[f'AND({final}<>"",{final}>=NOTA_APROB)'], font=font(color="047857", bold=True)))
    ws.conditional_formatting.add(avg_ref, FormulaRule(formula=[f'AND({final}<>"",{final}<NOTA_APROB)'], font=FONT_BAD))
    ws.conditional_formatting.add(f"{col(S_PCT)}{S_FIRST_ROW}:{col(S_PCT)}{last}",
                                  DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="10B981"))

    note = ws.cell(last + 2, S_CODE, f"Inscritos en rojo = hay más estudiantes que el cupo; sube el cupo (máx. {capacity}).")
    note.font = F_MUTED
    ws.freeze_panes = ws.cell(S_FIRST_ROW, S_DAYS)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


def marks(pattern):
    """'1' = marca, '0' = ausente explícito (se ve –), '.' = vacío."""
    return [{"1": 1, "0": 0}.get(ch) for ch in pattern]


DEMO = [
    ("Ana Martínez", marks("1111111110"), [90, 80, 85], marks("1111111111"), [85, 90, 82, 88]),
    ("Carlos Pérez", marks("1101101111"), [60, 72, 70], marks("1111011101"), [70, 65, 68, 70]),
    ("Luisa Fernández", marks("1111111111"), [100, 95, 98], marks("1111111111"), [100, 92, 96, 94]),
    ("José Rodríguez", marks("1001101010"), [50, 58, 60], marks("1101010110"), [60, 55, 58, 50]),
    ("María Gómez", marks("1111111011"), [80, 82, 85], marks("1111011011"), [80, 84, 86, 90]),
]


def main(out, n_sections, capacity):
    sections = list(DEFAULT_SECTIONS[:n_sections])
    for i in range(len(sections), n_sections):
        sections.append((f"SEC-{i + 1:03d}", "", "", "", min(25, capacity), 10, 10))
    sections = [(code, days, time, subject, min(cupo, capacity), wmt, wfl)
                for code, days, time, subject, cupo, wmt, wfl in sections]
    sheet_names = [s[0] for s in sections]

    wb = Workbook()
    wb.remove(wb.active)
    build_config(wb, capacity)
    for i, name in enumerate(sheet_names):
        build_section(wb, name, S_FIRST_ROW + i, capacity, DEMO if i == 0 else ())
    build_sections_sheet(wb, list(zip(sheet_names, sections)), capacity)
    wb.move_sheet(CONFIG, offset=len(wb.sheetnames))
    wb.active = 0
    wb.calculation.fullCalcOnLoad = True
    wb.save(out)
    print(f"Generado: {out} ({n_sections} secciones, capacidad {capacity} estudiantes por sección)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("salida", nargs="?", type=Path, default=Path(__file__).with_name("notas-calificaciones.xlsx"))
    p.add_argument("--secciones", type=int, default=8, help="número de secciones (hojas) a crear")
    p.add_argument("--capacidad", type=int, default=60, help="máximo de estudiantes por sección (filas preparadas)")
    a = p.parse_args()
    main(a.salida, max(1, a.secciones), max(1, a.capacidad))
