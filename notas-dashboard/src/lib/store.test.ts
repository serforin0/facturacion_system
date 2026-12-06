import { describe, expect, it } from 'vitest'
import {
  STORAGE_KEY,
  createClass,
  createStudent,
  demoState,
  exportClassCSV,
  exportJSON,
  importJSON,
  loadState,
  normalizeState,
  parseStudentNames,
  saveState,
} from './store'

function memoryStorage() {
  const map = new Map<string, string>()
  return {
    getItem: (k: string) => map.get(k) ?? null,
    setItem: (k: string, v: string) => void map.set(k, v),
  }
}

describe('persistencia', () => {
  it('guarda y recupera el estado', () => {
    const storage = memoryStorage()
    const state = demoState()
    saveState(state, storage)
    expect(loadState(storage)).toEqual(state)
  })
  it('devuelve null si no hay datos o están corruptos', () => {
    const storage = memoryStorage()
    expect(loadState(storage)).toBeNull()
    storage.setItem(STORAGE_KEY, '{no es json')
    expect(loadState(storage)).toBeNull()
  })
})

describe('importar / exportar JSON', () => {
  it('ida y vuelta conserva los datos', () => {
    const state = demoState()
    expect(importJSON(exportJSON(state))).toEqual(state)
  })
  it('rechaza JSON inválido o sin clases', () => {
    expect(() => importJSON('nope')).toThrow(/JSON válido/)
    expect(() => importJSON('{"foo":1}')).toThrow(/formato/)
  })
  it('repara datos incompletos: limita notas, ajusta semanas y descarta el oral en MT', () => {
    const s = normalizeState({
      classes: [
        {
          name: 'X',
          weeksMT: 3,
          weeksFL: 2,
          students: [
            {
              name: 'A',
              grades: {
                MT: { weeks: [120, '80'], scores: { examen: -5, oral: 90 } },
                FL: { weeks: [1, 2, 3, 4], scores: { oral: '75' } },
              },
            },
          ],
        },
      ],
    })
    const st = s.classes[0].students[0]
    expect(st.grades.MT.weeks).toEqual([100, 80, null])
    expect(st.grades.MT.scores).toEqual({ examen: 0 })
    expect(st.grades.FL.weeks).toEqual([1, 2])
    expect(st.grades.FL.scores).toEqual({ oral: 75 })
    expect(s.activeClassId).toBe(s.classes[0].id)
  })
})

describe('exportClassCSV', () => {
  it('incluye encabezados, notas y totales', () => {
    const cls = createClass('Prueba', 2, 1)
    const st = createStudent('Pérez, Juan', cls)
    st.grades.MT = { weeks: [80, 100], scores: { tarea: 100, examen: 80, composicion: 60 } }
    st.grades.FL = { weeks: [100], scores: { tarea: 100, examen: 100, composicion: 100, oral: 100 } }
    cls.students.push(st)
    const [header, row] = exportClassCSV(cls).split('\r\n')
    expect(header.startsWith('Estudiante,MT Semana 1,MT Semana 2,')).toBe(true)
    expect(header.endsWith('Total FL (/60),Nota final (/100),Estado')).toBe(true)
    expect(row.startsWith('"Pérez, Juan",80,100,90,9,100,5,80,16,60,3,33,')).toBe(true)
    expect(row.endsWith(',60,93,Aprobado')).toBe(true)
  })
})

describe('parseStudentNames', () => {
  it('uno por línea, sin vacíos ni duplicados', () => {
    expect(parseStudentNames('Ana\n\n  Luis \nana\nPedro;12')).toEqual(['Ana', 'Luis', 'Pedro'])
  })
})
