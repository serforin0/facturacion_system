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

## Funciones

- Varias clases/grupos, cada uno con su número de semanas para MT y FL (1-30).
- Lista de estudiantes: agregar uno a uno o pegar una lista (un nombre por línea).
- Tabla editable por componente y por semana; totales MT, FL y final en vivo. Enter y las flechas mueven entre celdas.
- Guardado automático en `localStorage` del navegador.
- Exportar/importar todos los datos en JSON (respaldo). Exportar la clase activa a CSV (compatible con Excel).
