import {
  COMPONENTS,
  HALF_TOTAL,
  PASSING_GRADE,
  finalGrade,
  formatPoints,
  type DirectComponentKey,
  type Half,
  type Score,
} from '../lib/grading'
import type { ClassGroup, Student } from '../lib/store'
import { ScoreInput } from './ScoreInput'

interface Props {
  cls: ClassGroup
  students: Student[]
  onScore: (studentId: string, half: Half, key: DirectComponentKey, value: Score) => void
  onRemove: (student: Student) => void
  onOpenWeeks: (half: Half) => void
}

const HALVES: Half[] = ['MT', 'FL']
const HALF_NAMES: Record<Half, string> = { MT: 'Mitad de ciclo (MT)', FL: 'Segunda mitad (FL)' }

export function GradesTable({ cls, students, onScore, onRemove, onOpenWeeks }: Props) {
  return (
    <div className="table-wrap">
      <table className="grid">
        <thead>
          <tr>
            <th rowSpan={2} className="sticky-col">Estudiante</th>
            {HALVES.map((h) => (
              <th key={h} colSpan={COMPONENTS[h].length + 1} className={`group group-${h.toLowerCase()}`}>
                {HALF_NAMES[h]} <span className="muted">· {HALF_TOTAL[h]} pts</span>
              </th>
            ))}
            <th rowSpan={2} className="final-col">Final<br /><span className="muted">/100</span></th>
            <th rowSpan={2} aria-label="Acciones" />
          </tr>
          <tr>
            {HALVES.flatMap((h) => [
              ...COMPONENTS[h].map((c) => (
                <th key={`${h}-${c.key}`} className={`sub sub-${h.toLowerCase()}`} title={`${c.label}: ${c.weight} pts`}>
                  {c.short}
                  <span className="weight">{c.weight}</span>
                </th>
              )),
              <th key={`${h}-total`} className={`sub total sub-${h.toLowerCase()}`}>
                Total<span className="weight">{HALF_TOTAL[h]}</span>
              </th>,
            ])}
          </tr>
        </thead>
        <tbody>
          {students.map((s, row) => {
            const r = finalGrade(s.grades)
            let col = 0
            return (
              <tr key={s.id}>
                <th scope="row" className="sticky-col student-name">{s.name}</th>
                {HALVES.flatMap((h) => {
                  const b = h === 'MT' ? r.mt : r.fl
                  return [
                    ...COMPONENTS[h].map((c) => {
                      const cell = b.components[c.key]
                      if (c.key === 'participacion') {
                        const recorded = s.grades[h].weeks.filter((w) => w !== null).length
                        return (
                          <td key={`${h}-${c.key}`} className="computed">
                            <button
                              type="button"
                              className="link-cell"
                              onClick={() => onOpenWeeks(h)}
                              title={`Promedio de ${recorded} de ${s.grades[h].weeks.length} semanas registradas. Clic para editar.`}
                            >
                              {cell.score === null ? '—' : formatPoints(cell.score)}
                            </button>
                            <span className="pts">{formatPoints(cell.points)} pts</span>
                          </td>
                        )
                      }
                      const key = c.key as DirectComponentKey
                      return (
                        <td key={`${h}-${c.key}`}>
                          <ScoreInput
                            value={cell.score}
                            row={row}
                            col={col++}
                            label={`${s.name} · ${h} ${c.label}`}
                            onChange={(v) => onScore(s.id, h, key, v)}
                          />
                          <span className="pts">{formatPoints(cell.points)} pts</span>
                        </td>
                      )
                    }),
                    <td key={`${h}-total`} className={`total-cell total-${h.toLowerCase()}`}>
                      <strong>{formatPoints(b.total)}</strong>
                      <div className="bar"><span style={{ width: `${(b.total / b.max) * 100}%` }} /></div>
                    </td>,
                  ]
                })}
                <td className="final-col">
                  <span className={`badge ${r.passed ? 'ok' : r.final >= PASSING_GRADE - 10 ? 'warn' : 'bad'}`}>
                    {formatPoints(r.final)}
                  </span>
                </td>
                <td>
                  <button type="button" className="icon-btn danger" title={`Eliminar a ${s.name}`} onClick={() => onRemove(s)}>
                    ✕
                  </button>
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
      {cls.students.length > 0 && students.length === 0 && <p className="empty-row">Ningún estudiante coincide con la búsqueda.</p>}
    </div>
  )
}
