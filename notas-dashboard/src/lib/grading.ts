export type Half = 'MT' | 'FL'

export type ComponentKey = 'participacion' | 'tarea' | 'examen' | 'composicion' | 'oral'

/** Componentes que se registran directamente (la participación sale del promedio semanal). */
export type DirectComponentKey = Exclude<ComponentKey, 'participacion'>

/** Nota sobre 100; `null` significa "sin registrar". */
export type Score = number | null

export interface ComponentDef {
  key: ComponentKey
  label: string
  short: string
  weight: number
}

export const MT_COMPONENTS: readonly ComponentDef[] = [
  { key: 'participacion', label: 'Participación', short: 'Part.', weight: 10 },
  { key: 'tarea', label: 'Tarea', short: 'Tarea', weight: 5 },
  { key: 'examen', label: 'Examen', short: 'Examen', weight: 20 },
  { key: 'composicion', label: 'Composición', short: 'Comp.', weight: 5 },
]

export const FL_COMPONENTS: readonly ComponentDef[] = [
  ...MT_COMPONENTS,
  { key: 'oral', label: 'Examen Oral', short: 'Oral', weight: 20 },
]

export const COMPONENTS: Record<Half, readonly ComponentDef[]> = {
  MT: MT_COMPONENTS,
  FL: FL_COMPONENTS,
}

export const HALF_TOTAL: Record<Half, number> = {
  MT: MT_COMPONENTS.reduce((s, c) => s + c.weight, 0),
  FL: FL_COMPONENTS.reduce((s, c) => s + c.weight, 0),
}

export const PASSING_GRADE = 70

export interface HalfRecord {
  /** Participación semanal (0-100), una entrada por semana de esta mitad. */
  weeks: Score[]
  scores: Partial<Record<DirectComponentKey, Score>>
}

export interface StudentGrades {
  MT: HalfRecord
  FL: HalfRecord
}

export function clampScore(value: unknown): Score {
  if (value === null || value === undefined || value === '') return null
  const n = typeof value === 'number' ? value : Number(String(value).replace(',', '.'))
  if (!Number.isFinite(n)) return null
  return Math.min(100, Math.max(0, n))
}

/** Puntos aportados por un componente: nota/100 × peso. Sin nota = 0 puntos. */
export function weightedPoints(score: Score, weight: number): number {
  if (score === null) return 0
  return (clampScore(score)! / 100) * weight
}

/** Promedio de las semanas registradas; las semanas vacías no cuentan. `null` si no hay ninguna. */
export function participationAverage(weeks: readonly Score[]): Score {
  const recorded = weeks.filter((w): w is number => w !== null && Number.isFinite(w))
  if (recorded.length === 0) return null
  return recorded.reduce((s, w) => s + clampScore(w)!, 0) / recorded.length
}

export function componentScore(record: HalfRecord, key: ComponentKey): Score {
  if (key === 'participacion') return participationAverage(record.weeks)
  return record.scores[key] ?? null
}

export interface HalfBreakdown {
  components: Record<string, { score: Score; points: number; weight: number }>
  total: number
  max: number
  /** true cuando todos los componentes tienen nota. */
  complete: boolean
}

export function halfBreakdown(half: Half, record: HalfRecord): HalfBreakdown {
  const components: HalfBreakdown['components'] = {}
  let total = 0
  let complete = true
  for (const def of COMPONENTS[half]) {
    const score = componentScore(record, def.key)
    const points = weightedPoints(score, def.weight)
    if (score === null) complete = false
    components[def.key] = { score, points, weight: def.weight }
    total += points
  }
  return { components, total, max: HALF_TOTAL[half], complete }
}

export interface FinalResult {
  mt: HalfBreakdown
  fl: HalfBreakdown
  final: number
  passed: boolean
}

export function finalGrade(grades: StudentGrades): FinalResult {
  const mt = halfBreakdown('MT', grades.MT)
  const fl = halfBreakdown('FL', grades.FL)
  const final = mt.total + fl.total
  return { mt, fl, final, passed: round2(final) >= PASSING_GRADE }
}

export function round2(n: number): number {
  return Math.round((n + Number.EPSILON) * 100) / 100
}

export function formatPoints(n: number): string {
  return round2(n).toLocaleString('es-DO', { maximumFractionDigits: 2 })
}

export function emptyHalf(weeks: number): HalfRecord {
  return { weeks: Array.from({ length: weeks }, () => null), scores: {} }
}

export function emptyGrades(weeksMT: number, weeksFL: number): StudentGrades {
  return { MT: emptyHalf(weeksMT), FL: emptyHalf(weeksFL) }
}

/** Ajusta la cantidad de semanas: rellena con vacías o recorta las sobrantes. */
export function resizeWeeks(weeks: readonly Score[], count: number): Score[] {
  const n = Math.max(0, Math.floor(count))
  return Array.from({ length: n }, (_, i) => weeks[i] ?? null)
}

/** Cantidad de semanas con nota que se perderían al reducir a `count`. */
export function weeksLostOnResize(weeks: readonly Score[], count: number): number {
  return weeks.slice(Math.max(0, count)).filter((w) => w !== null).length
}
