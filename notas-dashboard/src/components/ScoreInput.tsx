import { useState, type KeyboardEvent } from 'react'
import { clampScore, type Score } from '../lib/grading'

interface Props {
  value: Score
  onChange: (value: Score) => void
  row: number
  col: number
  label: string
}

const toText = (v: Score) => (v === null ? '' : String(v))

/** Campo de nota 0-100. Acepta coma o punto decimal; Enter/↑/↓ mueven por la columna, ←/→ por la fila. */
export function ScoreInput({ value, onChange, row, col, label }: Props) {
  const [draft, setDraft] = useState<string | null>(null)
  const text = draft ?? toText(value)

  const raw = text.trim()
  const invalid = raw !== '' && (clampScore(raw) === null || Number(raw.replace(',', '.')) > 100 || Number(raw.replace(',', '.')) < 0)

  function handleKey(e: KeyboardEvent<HTMLInputElement>) {
    const moves: Record<string, [number, number]> = {
      Enter: [e.shiftKey ? -1 : 1, 0],
      ArrowDown: [1, 0],
      ArrowUp: [-1, 0],
    }
    const input = e.currentTarget
    const atStart = input.selectionStart === 0 && input.selectionEnd === 0
    const atEnd = input.selectionStart === input.value.length
    if (e.key === 'ArrowRight' && atEnd) moves.ArrowRight = [0, 1]
    if (e.key === 'ArrowLeft' && atStart) moves.ArrowLeft = [0, -1]
    const m = moves[e.key]
    if (!m) return
    const table = input.closest('table')
    const next = table?.querySelector<HTMLInputElement>(`input[data-row="${row + m[0]}"][data-col="${col + m[1]}"]`)
    if (next) {
      e.preventDefault()
      next.focus()
      next.select()
    }
  }

  return (
    <input
      className={`score-input${invalid ? ' invalid' : ''}`}
      type="text"
      inputMode="decimal"
      autoComplete="off"
      placeholder="—"
      aria-label={label}
      title={invalid ? 'La nota debe estar entre 0 y 100' : label}
      data-row={row}
      data-col={col}
      value={text}
      onFocus={(e) => {
        setDraft(toText(value))
        e.currentTarget.select()
      }}
      onBlur={() => setDraft(null)}
      onChange={(e) => {
        setDraft(e.target.value)
        onChange(clampScore(e.target.value))
      }}
      onKeyDown={handleKey}
    />
  )
}
