import { describe, expect, it } from 'vitest'
import {
  HALF_TOTAL,
  clampScore,
  emptyGrades,
  finalGrade,
  halfBreakdown,
  participationAverage,
  resizeWeeks,
  round2,
  weeksLostOnResize,
  weightedPoints,
  type StudentGrades,
} from './grading'

describe('pesos', () => {
  it('MT suma 40 y FL suma 60', () => {
    expect(HALF_TOTAL.MT).toBe(40)
    expect(HALF_TOTAL.FL).toBe(60)
  })
})

describe('weightedPoints', () => {
  it('80 en el examen de MT (peso 20) = 16 puntos', () => {
    expect(weightedPoints(80, 20)).toBe(16)
  })
  it('convierte cada componente sobre 100 a su peso', () => {
    expect(weightedPoints(100, 10)).toBe(10)
    expect(weightedPoints(50, 5)).toBe(2.5)
    expect(weightedPoints(0, 20)).toBe(0)
  })
  it('sin nota aporta 0 y valores fuera de rango se limitan', () => {
    expect(weightedPoints(null, 20)).toBe(0)
    expect(weightedPoints(150, 20)).toBe(20)
    expect(weightedPoints(-10, 20)).toBe(0)
  })
})

describe('clampScore', () => {
  it('acepta números, cadenas y coma decimal', () => {
    expect(clampScore(85)).toBe(85)
    expect(clampScore('92.5')).toBe(92.5)
    expect(clampScore('92,5')).toBe(92.5)
  })
  it('vacío o inválido es null', () => {
    expect(clampScore('')).toBeNull()
    expect(clampScore(null)).toBeNull()
    expect(clampScore('abc')).toBeNull()
  })
})

describe('participationAverage', () => {
  it('promedia las semanas registradas', () => {
    expect(participationAverage([80, 90, 100])).toBe(90)
  })
  it('ignora semanas vacías', () => {
    expect(participationAverage([80, null, 100, null])).toBe(90)
  })
  it('null si no hay ninguna semana registrada', () => {
    expect(participationAverage([null, null])).toBeNull()
    expect(participationAverage([])).toBeNull()
  })
})

describe('halfBreakdown', () => {
  it('calcula el total de MT', () => {
    // Part. prom 90 → 9; Tarea 100 → 5; Examen 80 → 16; Comp. 60 → 3 ⇒ 33
    const b = halfBreakdown('MT', {
      weeks: [80, 100],
      scores: { tarea: 100, examen: 80, composicion: 60 },
    })
    expect(b.components.participacion.points).toBe(9)
    expect(b.components.examen.points).toBe(16)
    expect(b.total).toBe(33)
    expect(b.max).toBe(40)
    expect(b.complete).toBe(true)
  })

  it('MT ignora el examen oral aunque exista en los datos', () => {
    const b = halfBreakdown('MT', { weeks: [100], scores: { tarea: 100, examen: 100, composicion: 100, oral: 100 } })
    expect(b.total).toBe(40)
    expect(b.components.oral).toBeUndefined()
  })

  it('FL incluye el examen oral (peso 20)', () => {
    const b = halfBreakdown('FL', {
      weeks: [100, 100],
      scores: { tarea: 100, examen: 100, composicion: 100, oral: 75 },
    })
    expect(b.components.oral.points).toBe(15)
    expect(b.total).toBe(55)
  })

  it('marca incompleto cuando falta algún componente', () => {
    const b = halfBreakdown('FL', { weeks: [null], scores: { examen: 90 } })
    expect(b.complete).toBe(false)
    expect(b.total).toBe(18)
  })
})

describe('finalGrade', () => {
  it('notas perfectas = 100', () => {
    const g: StudentGrades = {
      MT: { weeks: [100, 100], scores: { tarea: 100, examen: 100, composicion: 100 } },
      FL: { weeks: [100], scores: { tarea: 100, examen: 100, composicion: 100, oral: 100 } },
    }
    const r = finalGrade(g)
    expect(r.mt.total).toBe(40)
    expect(r.fl.total).toBe(60)
    expect(r.final).toBe(100)
    expect(r.passed).toBe(true)
  })

  it('suma MT + FL con un caso mixto', () => {
    const g: StudentGrades = {
      // MT: part 75 → 7.5; tarea 90 → 4.5; examen 80 → 16; comp 70 → 3.5 ⇒ 31.5
      MT: { weeks: [70, 80], scores: { tarea: 90, examen: 80, composicion: 70 } },
      // FL: part 85 → 8.5; tarea 60 → 3; examen 65 → 13; comp 90 → 4.5; oral 88 → 17.6 ⇒ 46.6
      FL: { weeks: [80, 90, null], scores: { tarea: 60, examen: 65, composicion: 90, oral: 88 } },
    }
    const r = finalGrade(g)
    expect(round2(r.mt.total)).toBe(31.5)
    expect(round2(r.fl.total)).toBe(46.6)
    expect(round2(r.final)).toBe(78.1)
    expect(r.passed).toBe(true)
  })

  it('sin datos = 0 y reprobado', () => {
    const r = finalGrade(emptyGrades(4, 4))
    expect(r.final).toBe(0)
    expect(r.passed).toBe(false)
  })

  it('aprueba con 70 exacto (redondeado a 2 decimales)', () => {
    const g: StudentGrades = {
      MT: { weeks: [70], scores: { tarea: 70, examen: 70, composicion: 70 } },
      FL: { weeks: [70], scores: { tarea: 70, examen: 70, composicion: 70, oral: 70 } },
    }
    expect(round2(finalGrade(g).final)).toBe(70)
    expect(finalGrade(g).passed).toBe(true)
  })
})

describe('resizeWeeks', () => {
  it('rellena con semanas vacías', () => {
    expect(resizeWeeks([90], 3)).toEqual([90, null, null])
  })
  it('recorta e informa cuántas notas se pierden', () => {
    expect(resizeWeeks([90, 80, null, 70], 2)).toEqual([90, 80])
    expect(weeksLostOnResize([90, 80, null, 70], 2)).toBe(1)
  })
})
