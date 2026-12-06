import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react'
import { GradesTable } from './components/GradesTable'
import { WeeksTable } from './components/WeeksTable'
import {
  PASSING_GRADE,
  finalGrade,
  formatPoints,
  resizeWeeks,
  weeksLostOnResize,
  type DirectComponentKey,
  type Half,
  type Score,
} from './lib/grading'
import {
  MAX_WEEKS,
  createClass,
  createStudent,
  demoState,
  emptyState,
  exportClassCSV,
  exportJSON,
  importJSON,
  loadState,
  parseStudentNames,
  saveState,
  type AppState,
  type ClassGroup,
  type Student,
} from './lib/store'

type Tab = 'notas' | 'MT' | 'FL'

function download(filename: string, content: string, type: string) {
  const blob = new Blob([content], { type })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function slug(s: string) {
  return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/gi, '-').replace(/^-|-$/g, '').toLowerCase() || 'clase'
}

const today = () => new Date().toISOString().slice(0, 10)

export default function App() {
  const [state, setState] = useState<AppState>(() => loadState() ?? emptyState())
  const [tab, setTab] = useState<Tab>('notas')
  const [query, setQuery] = useState('')
  const [toast, setToast] = useState<string | null>(null)
  const fileRef = useRef<HTMLInputElement>(null)

  useEffect(() => saveState(state), [state])

  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(null), 2600)
    return () => clearTimeout(t)
  }, [toast])

  const active = state.classes.find((c) => c.id === state.activeClassId) ?? null

  function updateClass(id: string, fn: (draft: ClassGroup) => void) {
    setState((prev) => ({
      ...prev,
      classes: prev.classes.map((c) => {
        if (c.id !== id) return c
        const draft = structuredClone(c)
        fn(draft)
        return draft
      }),
    }))
  }

  function updateStudent(classId: string, studentId: string, fn: (s: Student) => void) {
    updateClass(classId, (c) => {
      const s = c.students.find((x) => x.id === studentId)
      if (s) fn(s)
    })
  }

  function addClass(name: string) {
    const cls = createClass(name)
    setState((prev) => ({ ...prev, classes: [...prev.classes, cls], activeClassId: cls.id }))
    setTab('notas')
  }

  function removeClass(cls: ClassGroup) {
    if (!confirm(`¿Eliminar la clase "${cls.name}" y todas sus notas? Esta acción no se puede deshacer.`)) return
    setState((prev) => {
      const classes = prev.classes.filter((c) => c.id !== cls.id)
      return { ...prev, classes, activeClassId: classes[0]?.id ?? null }
    })
  }

  function setWeeks(cls: ClassGroup, half: Half, count: number) {
    const n = Math.min(MAX_WEEKS, Math.max(1, Math.floor(count) || 1))
    const lost = cls.students.reduce((sum, s) => sum + weeksLostOnResize(s.grades[half].weeks, n), 0)
    if (lost > 0 && !confirm(`Reducir a ${n} semanas borrará ${lost} nota(s) de participación ya registradas. ¿Continuar?`)) return
    updateClass(cls.id, (c) => {
      if (half === 'MT') c.weeksMT = n
      else c.weeksFL = n
      for (const s of c.students) s.grades[half].weeks = resizeWeeks(s.grades[half].weeks, n)
    })
  }

  function handleImport(file: File) {
    file.text().then((text) => {
      try {
        const next = importJSON(text)
        const n = next.classes.length
        if (state.classes.length > 0 && !confirm(`Importar reemplazará tus ${state.classes.length} clase(s) actuales por ${n} del archivo. ¿Continuar?`)) return
        setState(next)
        setToast(`Importadas ${n} clase(s)`)
      } catch (err) {
        alert((err as Error).message)
      }
    })
  }

  return (
    <div className="layout">
      <Sidebar
        state={state}
        onSelect={(id) => {
          setState((prev) => ({ ...prev, activeClassId: id }))
          setQuery('')
        }}
        onAdd={addClass}
        onExport={() => {
          download(`notas-${today()}.json`, exportJSON(state), 'application/json')
          setToast('Respaldo JSON descargado')
        }}
        onImport={() => fileRef.current?.click()}
      />
      <input
        ref={fileRef}
        type="file"
        accept="application/json,.json"
        hidden
        onChange={(e) => {
          const f = e.target.files?.[0]
          if (f) handleImport(f)
          e.target.value = ''
        }}
      />

      <main className="main">
        {active ? (
          <ClassView
            cls={active}
            tab={tab}
            setTab={setTab}
            query={query}
            setQuery={setQuery}
            onRename={(name) => updateClass(active.id, (c) => void (c.name = name))}
            onRemoveClass={() => removeClass(active)}
            onWeeks={(half, n) => setWeeks(active, half, n)}
            onAddStudents={(names) => {
              updateClass(active.id, (c) => c.students.push(...names.map((n) => createStudent(n, c))))
              setToast(names.length === 1 ? `${names[0]} agregado` : `${names.length} estudiantes agregados`)
            }}
            onRemoveStudent={(s) => {
              if (confirm(`¿Eliminar a ${s.name} y sus notas?`)) updateClass(active.id, (c) => void (c.students = c.students.filter((x) => x.id !== s.id)))
            }}
            onScore={(sid, half, key, v) => updateStudent(active.id, sid, (s) => void (s.grades[half].scores[key] = v))}
            onWeek={(sid, half, i, v) => updateStudent(active.id, sid, (s) => void (s.grades[half].weeks[i] = v))}
            onExportCSV={() => {
              download(`${slug(active.name)}-${today()}.csv`, '\uFEFF' + exportClassCSV(active), 'text/csv;charset=utf-8')
              setToast('CSV descargado')
            }}
          />
        ) : (
          <Welcome onCreate={addClass} onDemo={() => setState(demoState())} />
        )}
      </main>

      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  )
}

function Sidebar({
  state,
  onSelect,
  onAdd,
  onExport,
  onImport,
}: {
  state: AppState
  onSelect: (id: string) => void
  onAdd: (name: string) => void
  onExport: () => void
  onImport: () => void
}) {
  const [name, setName] = useState('')
  function submit(e: FormEvent) {
    e.preventDefault()
    if (!name.trim()) return
    onAdd(name.trim())
    setName('')
  }
  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="logo">N</span>
        <div>
          <strong>Notas</strong>
          <small>Panel de calificaciones</small>
        </div>
      </div>

      <nav className="class-list" aria-label="Clases">
        <p className="section-label">Clases</p>
        {state.classes.length === 0 && <p className="muted small">Aún no hay clases.</p>}
        {state.classes.map((c) => {
          const avg = c.students.length ? c.students.reduce((s, st) => s + finalGrade(st.grades).final, 0) / c.students.length : null
          return (
            <button
              key={c.id}
              type="button"
              className={`class-item${c.id === state.activeClassId ? ' active' : ''}`}
              onClick={() => onSelect(c.id)}
            >
              <span className="class-name">{c.name}</span>
              <span className="class-meta">
                {c.students.length} est.{avg !== null && ` · prom. ${formatPoints(avg)}`}
              </span>
            </button>
          )
        })}
      </nav>

      <form className="new-class" onSubmit={submit}>
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Nueva clase o grupo…" aria-label="Nombre de la nueva clase" />
        <button type="submit" className="btn primary" disabled={!name.trim()}>+</button>
      </form>

      <div className="sidebar-footer">
        <p className="section-label">Datos</p>
        <button type="button" className="btn ghost" onClick={onExport} disabled={state.classes.length === 0}>⬇ Exportar JSON</button>
        <button type="button" className="btn ghost" onClick={onImport}>⬆ Importar JSON</button>
        <p className="muted small">Se guarda automáticamente en este navegador.</p>
      </div>
    </aside>
  )
}

function Welcome({ onCreate, onDemo }: { onCreate: (name: string) => void; onDemo: () => void }) {
  const [name, setName] = useState('')
  return (
    <div className="welcome">
      <h1>Organiza las calificaciones de tus grupos</h1>
      <p className="muted">
        Registra la participación semanal y cada componente sobre 100. Los totales de mitad de ciclo (MT, 40 pts),
        segunda mitad (FL, 60 pts) y la nota final se calculan al instante.
      </p>
      <form
        className="welcome-form"
        onSubmit={(e) => {
          e.preventDefault()
          if (name.trim()) onCreate(name.trim())
        }}
      >
        <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Ej.: Inglés I — Sección A" aria-label="Nombre de la clase" autoFocus />
        <button type="submit" className="btn primary" disabled={!name.trim()}>Crear clase</button>
      </form>
      <button type="button" className="btn ghost" onClick={onDemo}>Cargar datos de ejemplo</button>
    </div>
  )
}

interface ClassViewProps {
  cls: ClassGroup
  tab: Tab
  setTab: (t: Tab) => void
  query: string
  setQuery: (q: string) => void
  onRename: (name: string) => void
  onRemoveClass: () => void
  onWeeks: (half: Half, n: number) => void
  onAddStudents: (names: string[]) => void
  onRemoveStudent: (s: Student) => void
  onScore: (studentId: string, half: Half, key: DirectComponentKey, value: Score) => void
  onWeek: (studentId: string, half: Half, week: number, value: Score) => void
  onExportCSV: () => void
}

function ClassView(p: ClassViewProps) {
  const { cls } = p
  const [bulk, setBulk] = useState(false)
  const [entry, setEntry] = useState('')

  const results = useMemo(() => cls.students.map((s) => finalGrade(s.grades)), [cls.students])
  const stats = useMemo(() => {
    const n = results.length
    const avg = (f: (r: (typeof results)[number]) => number) => (n ? results.reduce((s, r) => s + f(r), 0) / n : 0)
    return {
      n,
      final: avg((r) => r.final),
      mt: avg((r) => r.mt.total),
      fl: avg((r) => r.fl.total),
      passed: results.filter((r) => r.passed).length,
      best: n ? Math.max(...results.map((r) => r.final)) : 0,
    }
  }, [results])

  const q = p.query.trim().toLocaleLowerCase('es')
  const visible = q ? cls.students.filter((s) => s.name.toLocaleLowerCase('es').includes(q)) : cls.students

  function submitStudents(e: FormEvent) {
    e.preventDefault()
    const existing = new Set(cls.students.map((s) => s.name.toLocaleLowerCase('es')))
    const names = parseStudentNames(entry).filter((n) => !existing.has(n.toLocaleLowerCase('es')))
    if (names.length === 0) return
    p.onAddStudents(names)
    setEntry('')
    setBulk(false)
  }

  return (
    <>
      <header className="class-header">
        <div className="title-block">
          <input className="class-title" value={cls.name} onChange={(e) => p.onRename(e.target.value)} aria-label="Nombre de la clase" />
          <p className="muted small">MT: participación 10 · tarea 5 · examen 20 · composición 5 — FL: igual + examen oral 20</p>
        </div>
        <div className="header-actions">
          <label className="weeks-field">
            Semanas MT
            <input type="number" min={1} max={MAX_WEEKS} value={cls.weeksMT} onChange={(e) => p.onWeeks('MT', Number(e.target.value))} />
          </label>
          <label className="weeks-field">
            Semanas FL
            <input type="number" min={1} max={MAX_WEEKS} value={cls.weeksFL} onChange={(e) => p.onWeeks('FL', Number(e.target.value))} />
          </label>
          <button type="button" className="btn ghost" onClick={p.onExportCSV} disabled={cls.students.length === 0}>⬇ CSV</button>
          <button type="button" className="btn ghost danger" onClick={p.onRemoveClass}>Eliminar clase</button>
        </div>
      </header>

      <section className="stats">
        <Stat label="Estudiantes" value={String(stats.n)} />
        <Stat label="Promedio final" value={stats.n ? formatPoints(stats.final) : '—'} hint="/100" accent />
        <Stat label="Promedio MT" value={stats.n ? formatPoints(stats.mt) : '—'} hint="/40" />
        <Stat label="Promedio FL" value={stats.n ? formatPoints(stats.fl) : '—'} hint="/60" />
        <Stat label={`Aprobados (≥${PASSING_GRADE})`} value={stats.n ? `${stats.passed}/${stats.n}` : '—'} />
        <Stat label="Nota más alta" value={stats.n ? formatPoints(stats.best) : '—'} />
      </section>

      <section className="card">
        <div className="toolbar">
          <div className="tabs" role="tablist">
            {([
              ['notas', 'Notas y totales'],
              ['MT', `Participación MT (${cls.weeksMT} sem.)`],
              ['FL', `Participación FL (${cls.weeksFL} sem.)`],
            ] as [Tab, string][]).map(([t, label]) => (
              <button key={t} type="button" role="tab" aria-selected={p.tab === t} className={`tab${p.tab === t ? ' active' : ''}`} onClick={() => p.setTab(t)}>
                {label}
              </button>
            ))}
          </div>
          <div className="toolbar-right">
            <input className="search" type="search" placeholder="Buscar estudiante…" value={p.query} onChange={(e) => p.setQuery(e.target.value)} aria-label="Buscar estudiante" />
          </div>
        </div>

        <form className="add-students" onSubmit={submitStudents}>
          {bulk ? (
            <textarea
              value={entry}
              onChange={(e) => setEntry(e.target.value)}
              rows={4}
              placeholder={'Pega un nombre por línea\nAna Martínez\nCarlos Pérez'}
              aria-label="Lista de estudiantes"
              autoFocus
            />
          ) : (
            <input value={entry} onChange={(e) => setEntry(e.target.value)} placeholder="Nombre del estudiante" aria-label="Nombre del estudiante" />
          )}
          <button type="submit" className="btn primary" disabled={!entry.trim()}>{bulk ? 'Agregar lista' : 'Agregar'}</button>
          <button type="button" className="btn link" onClick={() => setBulk((b) => !b)}>
            {bulk ? 'Agregar uno' : 'Pegar lista'}
          </button>
        </form>

        {cls.students.length === 0 ? (
          <p className="empty-row">Agrega estudiantes para empezar a registrar notas.</p>
        ) : p.tab === 'notas' ? (
          <GradesTable cls={cls} students={visible} onScore={p.onScore} onRemove={p.onRemoveStudent} onOpenWeeks={(h) => p.setTab(h)} />
        ) : (
          <WeeksTable
            half={p.tab}
            weeks={p.tab === 'MT' ? cls.weeksMT : cls.weeksFL}
            weekOffset={p.tab === 'MT' ? 0 : cls.weeksMT}
            students={visible}
            onWeek={p.onWeek}
          />
        )}
        <p className="hint muted small">
          Cada nota es sobre 100 y se convierte a puntos según su peso (ej.: 80 en el examen de MT = 16 pts). La participación es el
          promedio de las semanas registradas; las semanas vacías no cuentan. Usa Enter o las flechas para moverte entre celdas.
        </p>
      </section>
    </>
  )
}

function Stat({ label, value, hint, accent }: { label: string; value: string; hint?: string; accent?: boolean }) {
  return (
    <div className={`stat${accent ? ' accent' : ''}`}>
      <span className="stat-label">{label}</span>
      <span className="stat-value">
        {value}
        {hint && value !== '—' && <small>{hint}</small>}
      </span>
    </div>
  )
}
