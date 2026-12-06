# Notas · Panel de calificaciones

App web independiente (React + TypeScript + Vite) para organizar las calificaciones de varios grupos.
No depende del sistema de facturación del repositorio.

## Ejecutar

```bash
cd notas-dashboard
npm install
npm run dev        # http://localhost:5173
npm test           # unit tests de la lógica de notas (Vitest)
npm run build      # build estático en dist/
```

## Reglas de calificación

Cada componente se registra sobre 100 y se convierte a puntos según su peso (`nota / 100 × peso`).

| Mitad | Participación | Tarea | Examen | Composición | Examen oral | Total |
|---|---|---|---|---|---|---|
| MT (mitad de ciclo) | 10 | 5 | 20 | 5 | — | 40 |
| FL (segunda mitad) | 10 | 5 | 20 | 5 | 20 | 60 |

Ejemplo: 80 en el examen de MT = 16 puntos. Nota final = MT + FL (sobre 100).

- La participación de cada mitad es el promedio de las notas semanales (0-100) de esa mitad.
  Las semanas sin nota no cuentan en el promedio.
- Un componente sin nota aporta 0 puntos.
- Aprobado: nota final ≥ 70.

La lógica está en `src/lib/grading.ts` (cálculos) y `src/lib/store.ts` (persistencia, importación/exportación);
sus pruebas están junto a cada archivo (`*.test.ts`).

## Versión en Excel

`excel/notas-calificaciones.xlsx` usa fórmulas de Excel, sin macros. Tiene los mismos pesos que la app web, con una
diferencia: **la participación se lleva con marcas**.
En cada clase se marca a quien participó (escribiendo `x` o `1`; se muestra como ✓). Por cada mitad:

    puntos de participación = marcas / marcas posibles × 10      (9 de 10 = 9/10; 12 de 16 = 7,5/10)

- **Secciones**: una fila por sección. Ahí se editan el código (p. ej. `LM68-001`), los días, el horario, la materia,
  el cupo (nº de estudiantes) y las marcas posibles de MT y FL (hasta 24 cada una). A la derecha se ven los resultados
  de cada sección (inscritos, promedios, aprobados) y un enlace a su hoja. Los códigos repetidos se rechazan.
- **Una hoja por sección** (`LM68-001`, `MJ68-001`, …): muestra tantas filas numeradas como el cupo, listas para llenar.
  Si se inscribe alguien más, se sube el cupo en «Secciones» y aparecen más filas, sin insertar nada. Las filas
  después del cupo se ven en gris y un nombre escrito ahí se marca en rojo.
  - Columnas de marcas: las marcas puestas se ven en verde y las que pasan del total posible, en gris (no cuentan).
    Un `0` se ve como «–» y cuenta como ausencia.
  - Componentes: tarea, examen, composición y oral se escriben sobre 100, con validación.
  - Todo lo demás (participación «9/10», totales, nota final y estado) se calcula solo.
- **Configuración**: pesos y nota de aprobación (editables), más instrucciones.

Para regenerarlo: `pip install openpyxl && python3 excel/generar_excel.py [--secciones 8] [--capacidad 60]`.
`--secciones` es la cantidad de hojas de sección y `--capacidad` el cupo máximo (filas preparadas) por sección.

## Funciones

- Varias clases/grupos, cada uno con su número de semanas para MT y FL (1-30).
- Lista de estudiantes: agregar uno a uno o pegar una lista (un nombre por línea).
- Tabla editable por componente y por semana; totales MT, FL y final en vivo. Enter y las flechas mueven entre celdas.
- Guardado automático en `localStorage` del navegador.
- Exportar/importar todos los datos en JSON (respaldo). Exportar la clase activa a CSV (compatible con Excel).
