import { COMPONENTS, formatPoints, participationAverage, weightedPoints, type Half, type Score } from '../lib/grading'
import type { Student } from '../lib/store'
import { ScoreInput } from './ScoreInput'

interface Props {
  half: Half
  weeks: number
  weekOffset: number
  students: Student[]
  onWeek: (studentId: string, half: Half, week: number, value: Score) => void
}

export function WeeksTable({ half, weeks, weekOffset, students, onWeek }: Props) {
  const weight = COMPONENTS[half].find((c) => c.key === 'participacion')!.weight
  const columnAverages = Array.from({ length: weeks }, (_, i) =>
    participationAverage(students.map((s) => s.grades[half].weeks[i] ?? null)),
  )

  return (
    <div className="table-wrap">
      <table className="grid weeks">
        <thead>
          <tr>
            <th className="sticky-col">Estudiante</th>
            {Array.from({ length: weeks }, (_, i) => (
              <th key={i} className={`sub sub-${half.toLowerCase()}`}>
                Sem. {weekOffset + i + 1}
              </th>
            ))}
            <th className="sub total">Promedio</th>
            <th className="sub total">Puntos<span className="weight">{weight}</span></th>
          </tr>
        </thead>
        <tbody>
          {students.map((s, row) => {
            const avg = participationAverage(s.grades[half].weeks)
            return (
              <tr key={s.id}>
                <th scope="row" className="sticky-col student-name">{s.name}</th>
                {s.grades[half].weeks.map((w, i) => (
                  <td key={i}>
                    <ScoreInput
                      value={w}
                      row={row}
                      col={i}
                      label={`${s.name} · ${half} semana ${weekOffset + i + 1}`}
                      onChange={(v) => onWeek(s.id, half, i, v)}
                    />
                  </td>
                ))}
                <td className="computed"><strong>{avg === null ? '—' : formatPoints(avg)}</strong></td>
                <td className={`total-cell total-${half.toLowerCase()}`}>
                  <strong>{formatPoints(weightedPoints(avg, weight))}</strong>
                </td>
              </tr>
            )
          })}
        </tbody>
        {students.length > 0 && (
          <tfoot>
            <tr>
              <th className="sticky-col">Promedio del grupo</th>
              {columnAverages.map((a, i) => (
                <td key={i} className="muted">{a === null ? '—' : formatPoints(a)}</td>
              ))}
              <td colSpan={2} />
            </tr>
          </tfoot>
        )}
      </table>
    </div>
  )
}
