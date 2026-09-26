import clsx from 'clsx'
import { AlertTriangle, ArrowUp, Loader2, ShieldCheck, Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type AskResult } from '../lib/api'
import { DIM_LABEL } from '../lib/ui'

const SUGGESTIONS = [
  'कोणत्या विद्यार्थ्यांचा योग सहभाग सलग दोन महिने कमी झाला?',
  'Which students have a conduct concern?',
  'How did Rahul (S012) do in yoga after October?',
  'Which intervention helped most in the past?',
]

interface Turn { q: string; a?: AskResult; error?: string }

/** Receipt ref "S012|Oct|yoga_days|4" -> clickable chip "S012 · Oct · Yoga days 4" */
function Receipt({ parts }: { parts: string[] }) {
  const navigate = useNavigate()
  const [sid, month, dim, value] = parts
  const label = DIM_LABEL[dim as keyof typeof DIM_LABEL] ?? dim
  const isStudent = /^[SP]\d{3}$/.test(sid ?? '')
  return (
    <button
      onClick={() => isStudent && navigate(`/app/students/${sid}`)}
      className="pill border border-brand-100 bg-brand-50 font-mono text-[11px] text-brand-700 hover:bg-brand-100"
      title="Open the record this claim came from"
    >
      {[sid, month, value !== undefined ? `${label} ${value}` : label].filter(Boolean).join(' · ')}
    </button>
  )
}

function Answer({ a }: { a: AskResult }) {
  const bad = a.sentences.filter((s) => !s.ok).length
  return (
    <div className="space-y-2">
      {bad > 0 && (
        <div className="flex items-center gap-2 rounded-lg bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">
          <AlertTriangle className="size-4" /> {bad} claim{bad > 1 ? 's' : ''} unverified: check before relying on {bad > 1 ? 'them' : 'it'}
        </div>
      )}
      <div className="space-y-1.5 text-sm leading-relaxed">
        {(a.sentences.length ? a.sentences : [{ text: a.answer, refs: [], ok: true, reasons: [] }]).map((s, i) => (
          <p key={i} className={clsx(!s.ok && 'rounded bg-red-50 text-red-800')} title={s.reasons.join('; ')}>{s.text}</p>
        ))}
      </div>
      {a.receipts.length > 0 && (
        <div className="flex flex-wrap gap-1.5 pt-1">
          {a.receipts.map((r) => <Receipt key={r.ref} parts={r.parts} />)}
        </div>
      )}
      {a.guardrail && <p className="text-xs text-muted">Continuation decisions belong to the mentor; the assistant won't make them.</p>}
    </div>
  )
}

export default function AskAvlokan({ compact = false }: { compact?: boolean }) {
  const [turns, setTurns] = useState<Turn[]>([])
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)

  async function ask(question: string) {
    if (!question.trim() || busy) return
    setBusy(true)
    setQ('')
    setTurns((t) => [...t, { q: question }])
    try {
      const a = await api.post<AskResult>('/ask', { question })
      setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, a } : x)))
    } catch (e) {
      setTurns((t) => t.map((x, i) => (i === t.length - 1 ? { ...x, error: (e as Error).message } : x)))
    } finally {
      setBusy(false)
    }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); ask(q) }
  const last = turns[turns.length - 1]

  return (
    <div className="flex h-full flex-col">
      <div className={clsx('flex-1 space-y-4 overflow-y-auto', compact ? 'max-h-64' : 'min-h-[300px]')}>
        {turns.length === 0 ? (
          <div className="flex flex-col items-center py-4 text-center">
            <div className="relative mb-4">
              <div className="absolute inset-0 -m-6 rounded-full bg-brand-500/20 blur-2xl" />
              <div className="relative size-14 rounded-full bg-gradient-to-br from-brand-500 to-brand-800 shadow-lg shadow-brand-500/40 ring-4 ring-brand-100" />
            </div>
            <p className="text-sm text-muted">Ask in Marathi or English. Every answer comes with receipts.</p>
            <div className={clsx('mt-3 flex flex-wrap justify-center gap-2', compact && 'hidden')}>
              {SUGGESTIONS.map((s) => (
                <button key={s} onClick={() => ask(s)} className="rounded-full border border-line bg-white px-3 py-1.5 text-xs hover:border-brand-200 hover:bg-brand-50">{s}</button>
              ))}
            </div>
          </div>
        ) : (
          (compact ? turns.slice(-1) : turns).map((t, i) => (
            <div key={i} className="space-y-2">
              <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-sm bg-brand-700 px-3.5 py-2 text-sm text-white">{t.q}</p>
              <div className="max-w-[95%] rounded-2xl rounded-bl-sm border border-line bg-slate-50 px-3.5 py-2.5">
                {t.a ? <Answer a={t.a} /> : t.error ? (
                  <p className="text-sm text-red-700">Couldn't answer: {t.error}</p>
                ) : (
                  <span className="flex items-center gap-2 text-sm text-muted"><Loader2 className="size-4 animate-spin" /> Checking the records…</span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
      {compact && last?.a && <p className="mt-2 flex items-center gap-1 text-[11px] text-muted"><ShieldCheck className="size-3.5" /> Numbers verified against the register</p>}
      <form onSubmit={submit} className="mt-3 flex items-center gap-2 rounded-full border border-line bg-white p-1.5 pl-4 shadow-sm focus-within:border-brand-500 focus-within:ring-2 focus-within:ring-brand-100">
        <Sparkles className="size-4 text-brand-600" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Ask me anything about your students…" className="flex-1 bg-transparent text-sm outline-none" />
        <button disabled={busy || !q.trim()} className="grid size-8 place-items-center rounded-full bg-brand-700 text-white disabled:opacity-40" aria-label="Ask">
          {busy ? <Loader2 className="size-4 animate-spin" /> : <ArrowUp className="size-4" />}
        </button>
      </form>
    </div>
  )
}
