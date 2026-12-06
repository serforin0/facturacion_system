"""Genera notas-calificaciones.xlsx: la versión en Excel del panel de notas.

Uso:  python3 generar_excel.py [salida.xlsx]
Requiere: openpyxl
"""

import sys
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.workbook.defined_name import DefinedName
from openpyxl.worksheet.datavalidation import DataValidation

MAX_WEEKS = 12
MAX_STUDENTS = 40
FIRST_ROW = 8
LAST_ROW = FIRST_ROW + MAX_STUDENTS - 1
CONFIG = "Configuración"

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

# Columnas de una hoja de clase
C_NUM, C_NAME = 1, 2
MT_W0 = 3                                  # semanas MT: C..N
MT_C0 = MT_W0 + MAX_WEEKS                  # O: Part, P: Tarea, Q: Examen, R: Comp
MT_TOTAL = MT_C0 + len(MT_WEIGHTS)         # S
FL_W0 = MT_TOTAL + 1                       # semanas FL: T..AE
FL_C0 = FL_W0 + MAX_WEEKS                  # AF..AJ
FL_TOTAL = FL_C0 + len(FL_WEIGHTS)         # AK
C_FINAL = FL_TOTAL + 1                     # AL
C_STATE = C_FINAL + 1                      # AM
WEEKS_MT_CELL = "$C$2"
WEEKS_FL_CELL = "$C$3"
INDEX_ROW = 4

# Estilo
INDIGO, MT_BLUE, FL_PURPLE = "4F46E5", "0EA5E9", "8B5CF6"
fill = lambda hex_: PatternFill("solid", start_color=hex_, end_color=hex_)
F_TITLE = Font(name="Calibri", size=18, bold=True, color="1C2233")
F_HEAD = Font(name="Calibri", size=10, bold=True, color="1C2233")
F_WHITE = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
F_MUTED = Font(name="Calibri", size=9, color="6B7386")
F_BOLD = Font(name="Calibri", size=11, bold=True)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
thin = Side(style="thin", color="E4E7EE")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
FILL_MT, FILL_MT_SOFT = fill(MT_BLUE), fill("E6F6FD")
FILL_FL, FILL_FL_SOFT = fill(FL_PURPLE), fill("F3EEFE")
FILL_HEAD, FILL_CALC, FILL_INPUT = fill("F5F6FA"), fill("EEF0FF"), fill("FFFFFF")
FILL_OFF = fill("E5E7EB")


def name_ref(r):
    return f"${col(C_NAME)}{r}"


def style_range(ws, ref, **kw):
    for row in ws[ref]:
        for c in row:
            for k, v in kw.items():
                setattr(c, k, v)


def merge(ws, ref, value, **kw):
    ws.merge_cells(ref)
    first = ws[ref.split(":")[0]]
    first.value = value
    style_range(ws, ref, **kw)


def build_config(wb):
    ws = wb.create_sheet(CONFIG)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 26
    ws.column_dimensions["C"].width = 12
    ws.column_dimensions["D"].width = 3
    ws.column_dimensions["E"].width = 26
    ws.column_dimensions["F"].width = 12
    ws["B1"] = "Configuración y reglas"
    ws["B1"].font = F_TITLE

    def table(top, left, title, weights, header_fill):
        lc, vc = col(left), col(left + 1)
        merge(ws, f"{lc}{top}:{vc}{top}", title, font=F_WHITE, fill=header_fill, alignment=CENTER)
        ws[f"{lc}{top + 1}"], ws[f"{vc}{top + 1}"] = "Componente", "Peso (pts)"
        style_range(ws, f"{lc}{top + 1}:{vc}{top + 1}", font=F_HEAD, fill=FILL_HEAD, border=BORDER)
        for i, (nm, label, w) in enumerate(weights):
            r = top + 2 + i
            ws[f"{lc}{r}"] = label
            ws[f"{vc}{r}"] = w
            ws[f"{vc}{r}"].alignment = CENTER
            style_range(ws, f"{lc}{r}:{vc}{r}", border=BORDER)
            wb.defined_names[nm] = DefinedName(nm, attr_text=f"'{CONFIG}'!${vc}${r}")
        r = top + 2 + len(weights)
        ws[f"{lc}{r}"] = "Total"
        ws[f"{vc}{r}"] = f"=SUM({vc}{top + 2}:{vc}{r - 1})"
        style_range(ws, f"{lc}{r}:{vc}{r}", font=F_BOLD, border=BORDER, fill=FILL_HEAD)
        ws[f"{vc}{r}"].alignment = CENTER

    table(3, 2, "Mitad de ciclo (MT)", MT_WEIGHTS, FILL_MT)
    table(3, 5, "Segunda mitad (FL)", FL_WEIGHTS, FILL_FL)

    ws["B12"] = "Nota mínima para aprobar"
    ws["C12"] = 70
    ws["C12"].alignment = CENTER
    style_range(ws, "B12:C12", border=BORDER, font=F_BOLD)
    wb.defined_names["NOTA_APROB"] = DefinedName("NOTA_APROB", attr_text=f"'{CONFIG}'!$C$12")

    notes = [
        "Cómo se calcula",
        "• Cada componente se registra sobre 100 y vale  nota / 100 × peso.  Ej.: 80 en el examen de MT = 80/100 × 20 = 16 pts.",
        "• La Participación de cada mitad es el promedio de las notas semanales (0-100) de esa mitad.",
        "   Solo cuentan las semanas dentro del número configurado en la hoja de la clase; las semanas vacías no cuentan.",
        "• Un componente sin nota aporta 0 puntos.  Nota final = Total MT (/40) + Total FL (/60).",
        "",
        "Cómo usar",
        "• Cada hoja «Clase …» es un grupo. Escribe el nombre de la clase en la celda B1 y el número de semanas de MT y FL en C2 y C3 (1-12).",
        "• Escribe los estudiantes en la columna B y las notas en las celdas blancas. Las celdas lilas y de color se calculan solas.",
        "• Las columnas de semanas se pueden contraer con los botones [–] de arriba para ver solo los componentes.",
        "• Para otra clase: clic derecho en la pestaña de una clase → Mover o copiar → Crear una copia. "
        "Luego, en «Resumen», copia una fila y cambia el nombre de la hoja en sus fórmulas.",
        "• Los pesos y la nota de aprobación se pueden cambiar en esta hoja; todo se recalcula.",
    ]
    for i, text in enumerate(notes):
        c = ws[f"B{14 + i}"]
        c.value = text
        if text in ("Cómo se calcula", "Cómo usar"):
            c.font = Font(name="Calibri", size=12, bold=True, color=INDIGO)


def build_class(wb, title, class_name, weeks_mt, weeks_fl, students=()):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = INDIGO

    # Anchos
    ws.column_dimensions[col(C_NUM)].width = 5
    ws.column_dimensions[col(C_NAME)].width = 28
    for c in list(range(MT_W0, MT_W0 + MAX_WEEKS)) + list(range(FL_W0, FL_W0 + MAX_WEEKS)):
        ws.column_dimensions[col(c)].width = 7.5
    for c in list(range(MT_C0, MT_TOTAL)) + list(range(FL_C0, FL_TOTAL)):
        ws.column_dimensions[col(c)].width = 9.5
    for c in (MT_TOTAL, FL_TOTAL, C_FINAL):
        ws.column_dimensions[col(c)].width = 11
    ws.column_dimensions[col(C_STATE)].width = 12
    ws.column_dimensions.group(col(MT_W0), col(MT_W0 + MAX_WEEKS - 1), outline_level=1, hidden=False)
    ws.column_dimensions.group(col(FL_W0), col(FL_W0 + MAX_WEEKS - 1), outline_level=1, hidden=False)

    # Encabezado de la hoja
    ws["A1"] = "Clase"
    ws["A1"].font = F_MUTED
    ws["A1"].alignment = Alignment(vertical="center")
    ws["B1"] = class_name
    ws["B1"].font = F_TITLE
    ws.row_dimensions[1].height = 30
    ws["A2"], ws["C2"] = "Semanas de MT (1-12)", weeks_mt
    ws["A3"], ws["C3"] = "Semanas de FL (1-12)", weeks_fl
    for r in (2, 3):
        ws.merge_cells(f"A{r}:B{r}")
        ws[f"A{r}"].font = F_HEAD
        ws[f"A{r}"].alignment = Alignment(horizontal="right", vertical="center")
        c = ws[f"C{r}"]
        c.font = Font(name="Calibri", size=12, bold=True, color=INDIGO)
        c.alignment = CENTER
        c.border = Border(left=Side("thin", INDIGO), right=Side("thin", INDIGO), top=Side("thin", INDIGO), bottom=Side("thin", INDIGO))
    weeks_dv = DataValidation(type="whole", operator="between", formula1="1", formula2=str(MAX_WEEKS), allow_blank=False,
                              showErrorMessage=True, errorTitle="Semanas", error=f"Escribe un número entero entre 1 y {MAX_WEEKS}.")
    ws.add_data_validation(weeks_dv)
    weeks_dv.add("C2:C3")

    rng = lambda c: f"${col(c)}${FIRST_ROW}:${col(c)}${LAST_ROW}"
    names = rng(C_NAME)
    stats = [
        ("Estudiantes", f"=COUNTA({names})", "0"),
        ("Promedio final /100", f'=IF(COUNTA({names})=0,"",AVERAGE({rng(C_FINAL)}))', "0.00"),
        ("Promedio MT /40", f'=IF(COUNTA({names})=0,"",AVERAGE({rng(MT_TOTAL)}))', "0.00"),
        ("Promedio FL /60", f'=IF(COUNTA({names})=0,"",AVERAGE({rng(FL_TOTAL)}))', "0.00"),
        ("Aprobados", f'=IF(COUNTA({names})=0,"",COUNTIF({rng(C_STATE)},"Aprobado")&" de "&COUNTA({names}))', "@"),
        ("Nota más alta", f'=IF(COUNTA({names})=0,"",MAX({rng(C_FINAL)}))', "0.00"),
    ]
    for i, (label, formula, fmt) in enumerate(stats):
        c0 = 5 + i * 3
        a, b = col(c0), col(c0 + 2)
        accent = i == 1
        merge(ws, f"{a}2:{b}2", label, font=Font(name="Calibri", size=9, bold=True, color="FFFFFF" if accent else "6B7386"),
              alignment=CENTER, fill=fill(INDIGO) if accent else FILL_HEAD)
        merge(ws, f"{a}3:{b}3", formula, font=Font(name="Calibri", size=16, bold=True, color="FFFFFF" if accent else "1C2233"),
              alignment=CENTER, fill=fill(INDIGO) if accent else FILL_HEAD)
        ws[f"{a}3"].number_format = fmt
    ws.row_dimensions[3].height = 28

    # Fila auxiliar con el índice de semana (oculta), usada por el promedio de participación
    for k in range(MAX_WEEKS):
        ws.cell(INDEX_ROW, MT_W0 + k, k + 1)
        ws.cell(INDEX_ROW, FL_W0 + k, k + 1)
    ws.row_dimensions[INDEX_ROW].hidden = True

    # Encabezados de la tabla
    merge(ws, "A5:A7", "Nº", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    merge(ws, "B5:B7", "Estudiante", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    merge(ws, f"{col(MT_W0)}5:{col(MT_TOTAL)}5", '="MITAD DE CICLO (MT) · "&SUM(MT_PART,MT_TAREA,MT_EXAMEN,MT_COMP)&" pts"',
          font=F_WHITE, fill=FILL_MT, alignment=CENTER)
    merge(ws, f"{col(FL_W0)}5:{col(FL_TOTAL)}5", '="SEGUNDA MITAD (FL) · "&SUM(FL_PART,FL_TAREA,FL_EXAMEN,FL_COMP,FL_ORAL)&" pts"',
          font=F_WHITE, fill=FILL_FL, alignment=CENTER)
    merge(ws, f"{col(C_FINAL)}5:{col(C_FINAL)}7", "Nota final\n/100", font=F_WHITE, fill=fill(INDIGO), alignment=CENTER, border=BORDER)
    merge(ws, f"{col(C_STATE)}5:{col(C_STATE)}7", "Estado", font=F_WHITE, fill=fill(INDIGO), alignment=CENTER, border=BORDER)
    for w0, c0, total, soft in ((MT_W0, MT_C0, MT_TOTAL, FILL_MT_SOFT), (FL_W0, FL_C0, FL_TOTAL, FILL_FL_SOFT)):
        merge(ws, f"{col(w0)}6:{col(w0 + MAX_WEEKS - 1)}6", "Participación semanal (0-100)", font=F_HEAD, fill=soft, alignment=CENTER, border=BORDER)
        merge(ws, f"{col(c0)}6:{col(total)}6", "Componentes (nota sobre 100)", font=F_HEAD, fill=soft, alignment=CENTER, border=BORDER)
    for k in range(MAX_WEEKS):
        ws.cell(7, MT_W0 + k, f'="Sem. "&{col(MT_W0 + k)}${INDEX_ROW}')
        ws.cell(7, FL_W0 + k, f'="Sem. "&({WEEKS_MT_CELL}+{col(FL_W0 + k)}${INDEX_ROW})')
    for c0, weights, total, half in ((MT_C0, MT_WEIGHTS, MT_TOTAL, "MT"), (FL_C0, FL_WEIGHTS, FL_TOTAL, "FL")):
        for i, (nm, label, _) in enumerate(weights):
            prefix = "Part. prom." if label == "Participación" else SHORT[label]
            ws.cell(7, c0 + i, f'="{prefix}"&CHAR(10)&"("&{nm}&" pts)"')
        names_sum = ",".join(n for n, _, _ in weights)
        ws.cell(7, total, f'="Total {half}"&CHAR(10)&"/"&SUM({names_sum})')
    style_range(ws, f"{col(MT_W0)}7:{col(FL_TOTAL)}7", font=F_HEAD, fill=FILL_HEAD, alignment=CENTER, border=BORDER)
    ws.row_dimensions[7].height = 30

    # Filas de estudiantes
    for i in range(MAX_STUDENTS):
        r = FIRST_ROW + i
        n = name_ref(r)
        ws.cell(r, C_NUM, i + 1).font = F_MUTED
        ws.cell(r, C_NUM).alignment = CENTER
        for w0, c0, total, weights, weeks_cell in (
            (MT_W0, MT_C0, MT_TOTAL, MT_WEIGHTS, WEEKS_MT_CELL),
            (FL_W0, FL_C0, FL_TOTAL, FL_WEIGHTS, WEEKS_FL_CELL),
        ):
            weeks = f"{col(w0)}{r}:{col(w0 + MAX_WEEKS - 1)}{r}"
            idx = f"${col(w0)}${INDEX_ROW}:${col(w0 + MAX_WEEKS - 1)}${INDEX_ROW}"
            ws.cell(r, c0, f'=IF({n}="","",IFERROR(AVERAGEIFS({weeks},{idx},"<="&{weeks_cell}),""))')
            terms = "+".join(f"N({col(c0 + j)}{r})/100*{nm}" for j, (nm, _, _) in enumerate(weights))
            ws.cell(r, total, f'=IF({n}="","",{terms})')
        ws.cell(r, C_FINAL, f'=IF({n}="","",{col(MT_TOTAL)}{r}+{col(FL_TOTAL)}{r})')
        ws.cell(r, C_STATE, f'=IF({n}="","",IF(ROUND({col(C_FINAL)}{r},2)>=NOTA_APROB,"Aprobado","Reprobado"))')

    body = f"A{FIRST_ROW}:{col(C_STATE)}{LAST_ROW}"
    style_range(ws, body, border=BORDER, alignment=CENTER, number_format="0.##")
    style_range(ws, f"B{FIRST_ROW}:B{LAST_ROW}", alignment=LEFT, number_format="@")
    for c in (MT_C0, FL_C0):
        style_range(ws, f"{col(c)}{FIRST_ROW}:{col(c)}{LAST_ROW}", fill=FILL_CALC, number_format="0.00")
    for c, soft in ((MT_TOTAL, FILL_MT_SOFT), (FL_TOTAL, FILL_FL_SOFT)):
        style_range(ws, f"{col(c)}{FIRST_ROW}:{col(c)}{LAST_ROW}", fill=soft, font=F_BOLD, number_format="0.00")
    style_range(ws, f"{col(C_FINAL)}{FIRST_ROW}:{col(C_FINAL)}{LAST_ROW}", font=Font(name="Calibri", size=12, bold=True), number_format="0.00")

    # Validación 0-100 en las celdas de captura
    score_dv = DataValidation(type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True,
                              showErrorMessage=True, errorTitle="Nota inválida", error="La nota debe estar entre 0 y 100.",
                              showInputMessage=False)
    ws.add_data_validation(score_dv)
    inputs = [
        f"{col(MT_W0)}{FIRST_ROW}:{col(MT_W0 + MAX_WEEKS - 1)}{LAST_ROW}",
        f"{col(MT_C0 + 1)}{FIRST_ROW}:{col(MT_TOTAL - 1)}{LAST_ROW}",
        f"{col(FL_W0)}{FIRST_ROW}:{col(FL_W0 + MAX_WEEKS - 1)}{LAST_ROW}",
        f"{col(FL_C0 + 1)}{FIRST_ROW}:{col(FL_TOTAL - 1)}{LAST_ROW}",
    ]
    for ref in inputs:
        score_dv.add(ref)

    # Semanas fuera del rango configurado en gris
    for w0, weeks_cell in ((MT_W0, WEEKS_MT_CELL), (FL_W0, WEEKS_FL_CELL)):
        ref = f"{col(w0)}7:{col(w0 + MAX_WEEKS - 1)}{LAST_ROW}"
        ws.conditional_formatting.add(ref, FormulaRule(formula=[f"{col(w0)}${INDEX_ROW}>{weeks_cell}"],
                                                       fill=FILL_OFF, font=Font(name="Calibri", color="9CA3AF")))
    # Nota final y estado por colores
    final = f"{col(C_FINAL)}{FIRST_ROW}:{col(C_STATE)}{LAST_ROW}"
    fc = f"${col(C_FINAL)}{FIRST_ROW}"
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'AND({fc}<>"",ROUND({fc},2)>=NOTA_APROB)'],
                                                     fill=fill("DCFCE7"), font=Font(name="Calibri", color="047857", bold=True), stopIfTrue=True))
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'AND({fc}<>"",{fc}>=NOTA_APROB-10)'],
                                                     fill=fill("FEF3C7"), font=Font(name="Calibri", color="B45309", bold=True), stopIfTrue=True))
    ws.conditional_formatting.add(final, FormulaRule(formula=[f'{fc}<>""'],
                                                     fill=fill("FEE2E2"), font=Font(name="Calibri", color="DC2626", bold=True)))
    # Barras en los totales
    for c, color, mx in ((MT_TOTAL, MT_BLUE, "SUM(MT_PART,MT_TAREA,MT_EXAMEN,MT_COMP)"),
                         (FL_TOTAL, FL_PURPLE, "SUM(FL_PART,FL_TAREA,FL_EXAMEN,FL_COMP,FL_ORAL)")):
        ws.conditional_formatting.add(f"{col(c)}{FIRST_ROW}:{col(c)}{LAST_ROW}",
                                      DataBarRule(start_type="num", start_value=0, end_type="formula", end_value=mx, color=color))

    # Datos
    for i, (name, mt_weeks, mt_scores, fl_weeks, fl_scores) in enumerate(students):
        r = FIRST_ROW + i
        ws.cell(r, C_NAME, name)
        for k, v in enumerate(mt_weeks):
            ws.cell(r, MT_W0 + k, v)
        for j, v in enumerate(mt_scores):
            ws.cell(r, MT_C0 + 1 + j, v)
        for k, v in enumerate(fl_weeks):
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


def build_summary(wb, class_sheets):
    ws = wb.create_sheet("Resumen", 0)
    ws.sheet_view.showGridLines = False
    ws.sheet_properties.tabColor = "1C2233"
    widths = [3, 34, 13, 13, 13, 15, 13, 13, 13]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[col(i)].width = w
    ws["B1"] = "Panel de calificaciones"
    ws["B1"].font = F_TITLE
    ws["B2"] = "Resumen de todas las clases. Abre la hoja de cada clase para registrar notas."
    ws["B2"].font = F_MUTED
    headers = ["Clase", "Estudiantes", "Prom. MT /40", "Prom. FL /60", "Prom. final /100", "Aprobados", "% aprobados", "Nota más alta"]
    for i, h in enumerate(headers):
        c = ws.cell(4, 2 + i, h)
        c.font = F_WHITE
        c.fill = fill(INDIGO)
        c.alignment = CENTER
        c.border = BORDER
    ws.row_dimensions[4].height = 30
    rng = lambda c: f"${col(c)}${FIRST_ROW}:${col(c)}${LAST_ROW}"
    for i, sheet in enumerate(class_sheets):
        r = 5 + i
        s = f"'{sheet}'!"
        cnt = f"COUNTA({s}{rng(C_NAME)})"
        cells = [
            f"={s}$B$1",
            f"={cnt}",
            f'=IF({cnt}=0,"",AVERAGE({s}{rng(MT_TOTAL)}))',
            f'=IF({cnt}=0,"",AVERAGE({s}{rng(FL_TOTAL)}))',
            f'=IF({cnt}=0,"",AVERAGE({s}{rng(C_FINAL)}))',
            f'=COUNTIF({s}{rng(C_STATE)},"Aprobado")',
            f'=IF({cnt}=0,"",COUNTIF({s}{rng(C_STATE)},"Aprobado")/{cnt})',
            f'=IF({cnt}=0,"",MAX({s}{rng(C_FINAL)}))',
        ]
        fmts = ["@", "0", "0.00", "0.00", "0.00", "0", "0%", "0.00"]
        for j, (v, fmt) in enumerate(zip(cells, fmts)):
            c = ws.cell(r, 2 + j, v)
            c.number_format = fmt
            c.border = BORDER
            c.alignment = LEFT if j == 0 else CENTER
        ws.cell(r, 2).hyperlink = f"#'{sheet}'!A1"
        ws.cell(r, 2).font = Font(name="Calibri", color=INDIGO, bold=True, underline="single")
        ws.cell(r, 6).font = F_BOLD
    last = 4 + len(class_sheets)
    fref = f"F5:F{last}"
    ws.conditional_formatting.add(fref, FormulaRule(formula=['AND(F5<>"",F5>=NOTA_APROB)'], font=Font(name="Calibri", color="047857", bold=True)))
    ws.conditional_formatting.add(fref, FormulaRule(formula=['AND(F5<>"",F5<NOTA_APROB)'], font=Font(name="Calibri", color="DC2626", bold=True)))
    ws.conditional_formatting.add(f"H5:H{last}", DataBarRule(start_type="num", start_value=0, end_type="num", end_value=1, color="10B981"))
    ws.freeze_panes = "B5"
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


DEMO = [
    ("Ana Martínez", [90, 85, 100, 95], [90, 80, 85], [95, 90, 88, 92], [85, 90, 82, 88]),
    ("Carlos Pérez", [70, 75, 80, 65], [60, 72, 70], [80, 70, 75, 78], [70, 65, 68, 70]),
    ("Luisa Fernández", [100, 95, 100, 100], [100, 95, 98], [100, 100, 95, 98], [100, 92, 96, 94]),
    ("José Rodríguez", [60, 50, 70, 55], [50, 58, 60], [65, 60, 55, 62], [60, 55, 58, 50]),
    ("María Gómez", [85, 90, 80, 88], [80, 82, 85], [90, 85, 88, 85], [80, 84, 86, 90]),
]


def main(out):
    wb = Workbook()
    wb.remove(wb.active)
    build_config(wb)
    sheets = ["Clase A", "Clase B", "Clase C"]
    build_class(wb, sheets[0], "Inglés I — Sección A", 4, 4, DEMO)
    build_class(wb, sheets[1], "Clase B (escribe el nombre)", 8, 8)
    build_class(wb, sheets[2], "Clase C (escribe el nombre)", 8, 8)
    build_summary(wb, sheets)
    wb.move_sheet(CONFIG, offset=len(wb.sheetnames))
    wb.active = 0
    wb.calculation.fullCalcOnLoad = True
    wb.save(out)
    print(f"Generado: {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("notas-calificaciones.xlsx"))
