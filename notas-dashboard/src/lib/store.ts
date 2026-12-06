import {
  COMPONENTS,
  clampScore,
  emptyGrades,
  finalGrade,
  formatPoints,
  resizeWeeks,
  type DirectComponentKey,
  type Half,
  type HalfRecord,
  type StudentGrades,
} from './grading'

export interface Student {
  id: string
  name: string
  grades: StudentGrades
}

export interface ClassGroup {
  id: string
  name: string
  weeksMT: number
  weeksFL: number
  students: Student[]
}

export interface AppState {
  version: 1
  classes: ClassGroup[]
  activeClassId: string | null
}

export const STORAGE_KEY = 'notas-dashboard:v1'
export const DEFAULT_WEEKS = 8
export const MAX_WEEKS = 30

export function uid(): string {
  return globalThis.crypto?.randomUUID?.() ?? Math.random().toString(36).slice(2) + Date.now().toString(36)
}

export function createClass(name: string, weeksMT = DEFAULT_WEEKS, weeksFL = DEFAULT_WEEKS): ClassGroup {
  return { id: uid(), name, weeksMT, weeksFL, students: [] }
}

export function createStudent(name: string, cls: Pick<ClassGroup, 'weeksMT' | 'weeksFL'>): Student {
  return { id: uid(), name, grades: emptyGrades(cls.weeksMT, cls.weeksFL) }
}

export function emptyState(): AppState {
  return { version: 1, classes: [], activeClassId: null }
}

function clampWeeksCount(v: unknown): number {
  const n = Math.floor(Number(v))
  if (!Number.isFinite(n)) return DEFAULT_WEEKS
  return Math.min(MAX_WEEKS, Math.max(1, n))
}

const DIRECT_KEYS: DirectComponentKey[] = ['tarea', 'examen', 'composicion', 'oral']

function normalizeHalf(raw: unknown, half: Half, weeks: number): HalfRecord {
  const r = (raw ?? {}) as Partial<HalfRecord>
  const rawWeeks = Array.isArray(r.weeks) ? r.weeks.map(clampScore) : []
  const scores: HalfRecord['scores'] = {}
  const allowed = new Set(COMPONENTS[half].map((c) => c.key))
  for (const k of DIRECT_KEYS) {
    if (!allowed.has(k)) continue
    const v = clampScore((r.scores as Record<string, unknown> | undefined)?.[k])
    if (v !== null) scores[k] = v
  }
  return { weeks: resizeWeeks(rawWeeks, weeks), scores }
}

/** Valida y repara datos importados o leídos de localStorage. Lanza error si no es reconocible. */
export function normalizeState(raw: unknown): AppState {
  if (!raw || typeof raw !== 'object' || !Array.isArray((raw as AppState).classes)) {
    throw new Error('El archivo no tiene el formato esperado (falta "classes").')
  }
  const r = raw as Partial<AppState>
  const classes: ClassGroup[] = r.classes!.map((c, i) => {
    const weeksMT = clampWeeksCount(c?.weeksMT)
    const weeksFL = clampWeeksCount(c?.weeksFL)
    const students = Array.isArray(c?.students) ? c.students : []
    return {
      id: typeof c?.id === 'string' && c.id ? c.id : uid(),
      name: typeof c?.name === 'string' && c.name.trim() ? c.name : `Clase ${i + 1}`,
      weeksMT,
      weeksFL,
      students: students.map((s, j) => ({
        id: typeof s?.id === 'string' && s.id ? s.id : uid(),
        name: typeof s?.name === 'string' && s.name.trim() ? s.name : `Estudiante ${j + 1}`,
        grades: {
          MT: normalizeHalf(s?.grades?.MT, 'MT', weeksMT),
          FL: normalizeHalf(s?.grades?.FL, 'FL', weeksFL),
        },
      })),
    }
  })
  const activeClassId =
    classes.find((c) => c.id === r.activeClassId)?.id ?? classes[0]?.id ?? null
  return { version: 1, classes, activeClassId }
}

export function loadState(storage: Pick<Storage, 'getItem'> = localStorage): AppState | null {
  const raw = storage.getItem(STORAGE_KEY)
  if (!raw) return null
  try {
    return normalizeState(JSON.parse(raw))
  } catch {
    return null
  }
}

export function saveState(state: AppState, storage: Pick<Storage, 'setItem'> = localStorage): void {
  storage.setItem(STORAGE_KEY, JSON.stringify(state))
}

export function exportJSON(state: AppState): string {
  return JSON.stringify(state, null, 2)
}

export function importJSON(text: string): AppState {
  let parsed: unknown
  try {
    parsed = JSON.parse(text)
  } catch {
    throw new Error('El archivo no es un JSON válido.')
  }
  return normalizeState(parsed)
}

function csvCell(v: string | number): string {
  const s = String(v)
  return /[",;\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s
}

const scoreCell = (v: number | null) => (v === null ? '' : formatPoints(v).replace(',', '.'))
const pointsCell = (v: number) => formatPoints(v).replace(',', '.')

/** CSV de una clase: notas crudas (sobre 100) por semana y componente, más los puntos ponderados y totales. */
export function exportClassCSV(cls: ClassGroup): string {
  const header: string[] = ['Estudiante']
  for (let i = 1; i <= cls.weeksMT; i++) header.push(`MT Semana ${i}`)
  for (const c of COMPONENTS.MT) header.push(`MT ${c.label} (/100)`, `MT ${c.label} (pts/${c.weight})`)
  header.push('Total MT (/40)')
  for (let i = 1; i <= cls.weeksFL; i++) header.push(`FL Semana ${i}`)
  for (const c of COMPONENTS.FL) header.push(`FL ${c.label} (/100)`, `FL ${c.label} (pts/${c.weight})`)
  header.push('Total FL (/60)', 'Nota final (/100)', 'Estado')

  const rows = cls.students.map((s) => {
    const r = finalGrade(s.grades)
    const row: (string | number)[] = [s.name]
    row.push(...s.grades.MT.weeks.map(scoreCell))
    for (const c of COMPONENTS.MT) {
      const b = r.mt.components[c.key]
      row.push(scoreCell(b.score), pointsCell(b.points))
    }
    row.push(pointsCell(r.mt.total))
    row.push(...s.grades.FL.weeks.map(scoreCell))
    for (const c of COMPONENTS.FL) {
      const b = r.fl.components[c.key]
      row.push(scoreCell(b.score), pointsCell(b.points))
    }
    row.push(pointsCell(r.fl.total), pointsCell(r.final), r.passed ? 'Aprobado' : 'Reprobado')
    return row
  })

  return [header, ...rows].map((r) => r.map(csvCell).join(',')).join('\r\n')
}

/** Crea una lista de nombres a partir de texto pegado (uno por línea, ignora vacíos y duplicados). */
export function parseStudentNames(text: string): string[] {
  const seen = new Set<string>()
  const out: string[] = []
  for (const line of text.split(/\r?\n/)) {
    const name = line.split(/[,;\t]/)[0].trim()
    const key = name.toLocaleLowerCase('es')
    if (name && !seen.has(key)) {
      seen.add(key)
      out.push(name)
    }
  }
  return out
}

export function demoState(): AppState {
  const cls = createClass('Inglés I — Sección A', 4, 4)
  const names = ['Ana Martínez', 'Carlos Pérez', 'Luisa Fernández', 'José Rodríguez', 'María Gómez']
  const sample: [number[], number[], number[], number[]][] = [
    [[90, 85, 100, 95], [90, 80, 85], [95, 90, 88, 92], [85, 90, 82, 88]],
    [[70, 75, 80, 65], [60, 72, 70], [80, 70, 75, 78], [70, 65, 68, 70]],
    [[100, 95, 100, 100], [100, 95, 98], [100, 100, 95, 98], [100, 92, 96, 94]],
    [[60, 50, 70, 55], [50, 58, 60], [65, 60, 55, 62], [60, 55, 58, 50]],
    [[85, 90, 80, 88], [80, 82, 85], [90, 85, 88, 85], [80, 84, 86, 90]],
  ]
  cls.students = names.map((name, i) => {
    const s = createStudent(name, cls)
    const [mtWeeks, [tarea, examen, composicion], flWeeks, [ftarea, fexamen, fcomp, oral]] = sample[i]
    s.grades.MT = { weeks: mtWeeks, scores: { tarea, examen, composicion } }
    s.grades.FL = { weeks: flWeeks, scores: { tarea: ftarea, examen: fexamen, composicion: fcomp, oral } }
    return s
  })
  return { version: 1, classes: [cls], activeClassId: cls.id }
}
