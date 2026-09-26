import clsx from 'clsx'
import { CheckCircle2, FileText, Info, Loader2, Printer, Quote, ShieldCheck, Sparkles, Trash2 } from 'lucide-react'
import { useState } from 'react'
import { Card, ErrorBox, Loading, StatusPill, SuggestionPill } from '../../components/ui'
import { api, useApi, type Decision, type MentorDecision, type Review } from '../../lib/api'
import { DECISION_LABEL, SUGGESTION_META, pretty } from '../../lib/ui'

interface Sentence { text_en: string; text_mr: string; status: 'verified' | 'quote' | 'opinion' | 'removed'; claims: { dimension: string; month: string; value: number; recorded?: number | null; ok?: boolean }[]; reasons?: string[]; section?: string }
interface ReviewPack { sections: Record<string, Sentence[]>; questions_for_mentor_meeting: string[]; removed: Sentence[]; stats: Record<string, number>; note: string }
interface MeetingCard { strengths: Sentence[]; evidence: Sentence[]; student_voice: Sentence[]; questions: string[]; lookalike?: { summary: string } | null; targets: { text: string; status: string }[]; removed_count: number; note: string }

const SECTION_LABEL: Record<string, string> = { strengths: 'Strengths', concerns: 'Concerns', interventions_and_effect: 'Interventions and effect', student_voice: "Student's voice" }

function SentenceRow({ s }: { s: Sentence }) {
  const icon = s.status === 'verified' ? <CheckCircle2 className="size-4 text-green-600" /> : s.status === 'quote' ? <Quote className="size-4 text-brand-600" /> : <Info className="size-4 text-slate-400" />
  return (
    <li className="flex gap-2.5">
      <span className="mt-0.5">{icon}</span>
      <div className="text-sm">
        <p>{s.text_en}</p>
        {s.text_mr && <p className="text-muted">{s.text_mr}</p>}
      </div>
    </li>
  )
}

export default function ReviewTab({ id, review, onChange }: { id: string; review: Review | null; onChange: () => void }) {
  const history = useApi<MentorDecision[]>(`/students/${id}/decision`)
  const [form, setForm] = useState<{ decision: Decision | ''; conditions: string; report: string }>({ decision: '', conditions: '', report: '' })
  const [saving, setSaving] = useState(false)
  const [err, setErr] = useState('')
  const [pack, setPack] = useState<ReviewPack | null>(null)
  const [card, setCard] = useState<MeetingCard | null>(null)
  const [aiBusy, setAiBusy] = useState<'' | 'pack' | 'card'>('')
  const [aiErr, setAiErr] = useState('')

  if (!review) return <Loading />

  async function save() {
    setErr('')
    if (!form.decision) return setErr('Choose a decision.')
    setSaving(true)
    try {
      await api.post(`/students/${id}/decision`, { ...form, decided_by: 'Mentor A' })
      setForm({ decision: '', conditions: '', report: '' }); history.reload(); onChange()
    } catch (e) { setErr((e as Error).message) } finally { setSaving(false) }
  }
  async function loadPack() {
    setAiBusy('pack'); setAiErr('')
    try { setPack(await api.post<ReviewPack>(`/review/${id}`)) } catch (e) { setAiErr((e as Error).message) } finally { setAiBusy('') }
  }
  async function loadCard() {
    setAiBusy('card'); setAiErr('')
    try { setCard(await api.get<MeetingCard>(`/students/${id}/meeting-card`)) } catch (e) { setAiErr((e as Error).message) } finally { setAiBusy('') }
  }
  function draftFromPack() {
    if (!pack) return
    const lines = Object.entries(pack.sections).flatMap(([, ss]) => ss.filter((s) => s.status === 'verified').map((s) => s.text_en))
    setForm((f) => ({ ...f, report: [...lines, '', 'Mentor assessment: '].join('\n') }))
  }
  const sm = SUGGESTION_META[review.suggestion]

  return (
    <div className="grid gap-5 xl:grid-cols-3">
      <div className="space-y-5 xl:col-span-2">
        <Card title={`VSS criteria · ${review.cycle} cycle`}>
          <div className="divide-y divide-line">
            {review.criteria.map((c) => (
              <div key={c.criterion} className="flex flex-wrap items-start gap-3 py-3 first:pt-0">
                <div className="w-44 shrink-0 text-sm font-semibold">{c.criterion.split(' (')[0]}</div>
                <StatusPill status={c.status} />
                <p className="min-w-0 flex-1 text-sm text-slate-700">{c.evidence}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card title={<span className="flex items-center gap-2"><Sparkles className="size-5 text-brand-700" /> Fact-checked review pack (AI)</span>}
          action={<div className="no-print flex gap-2">
            <button onClick={loadPack} disabled={!!aiBusy} className="btn-ghost">{aiBusy === 'pack' ? <Loader2 className="size-4 animate-spin" /> : <FileText className="size-4" />} Generate review</button>
            <button onClick={loadCard} disabled={!!aiBusy} className="btn-ghost">{aiBusy === 'card' ? <Loader2 className="size-4 animate-spin" /> : <Printer className="size-4" />} Meeting card</button>
          </div>}>
          {aiErr && <ErrorBox error={new Error(aiErr)} hint="The AI needs a Gemini key or DEMO_MODE cache on the backend." />}
          {!pack && !card && !aiErr && <p className="text-sm text-muted">A bilingual draft written by AI from this student's record. Every number in it is re-checked against the register, and sentences that don't match are removed.</p>}
          {pack && (
            <div className="space-y-4">
              <div className="flex flex-wrap gap-2 text-xs">
                <span className="pill bg-green-50 text-green-700"><ShieldCheck className="size-3.5" /> {pack.stats.verified} verified</span>
                <span className="pill bg-brand-50 text-brand-700">{pack.stats.quote} quotes</span>
                <span className="pill bg-slate-100 text-slate-600">{pack.stats.claims_checked} numbers checked</span>
                <span className="pill bg-red-50 text-red-700"><Trash2 className="size-3.5" /> {pack.stats.removed} removed by fact-check</span>
              </div>
              {Object.entries(pack.sections).map(([sec, ss]) => ss.length > 0 && (
                <div key={sec}>
                  <p className="label">{SECTION_LABEL[sec] ?? pretty(sec)}</p>
                  <ul className="space-y-2">{ss.map((s, i) => <SentenceRow key={i} s={s} />)}</ul>
                </div>
              ))}
              {pack.questions_for_mentor_meeting.length > 0 && (
                <div><p className="label">Questions for the interview</p>
                  <ul className="list-disc space-y-1 pl-5 text-sm">{pack.questions_for_mentor_meeting.map((q) => <li key={q}>{q}</li>)}</ul></div>
              )}
              {pack.removed.length > 0 && (
                <details className="rounded-xl border border-red-200 bg-red-50/50 p-3">
                  <summary className="cursor-pointer text-sm font-semibold text-red-800">Removed by fact-check ({pack.removed.length})</summary>
                  <ul className="mt-2 space-y-2 text-sm">{pack.removed.map((r, i) => (
                    <li key={i}><p className="text-red-900 line-through decoration-red-400">{r.text_en}</p><p className="text-xs text-red-700">{r.reasons?.join('; ')}</p></li>
                  ))}</ul>
                </details>
              )}
              <p className="text-xs text-muted">{pack.note}</p>
            </div>
          )}
          {card && (
            <div className={clsx('rounded-2xl border border-line p-5', pack && 'mt-5')}>
              <p className="text-xs font-semibold uppercase tracking-wide text-brand-700">Mentor meeting card</p>
              <div className="mt-3 grid gap-4 sm:grid-cols-2">
                <div><p className="label">Strengths first</p><ul className="space-y-1.5">{card.strengths.map((s, i) => <SentenceRow key={i} s={s} />)}</ul></div>
                <div><p className="label">Evidence to discuss</p><ul className="space-y-1.5">{card.evidence.map((s, i) => <SentenceRow key={i} s={s} />)}</ul></div>
                <div><p className="label">In their words</p><ul className="space-y-1.5">{card.student_voice.map((s, i) => <SentenceRow key={i} s={s} />)}</ul></div>
                <div><p className="label">Ask</p><ul className="list-disc space-y-1 pl-5 text-sm">{card.questions.map((q) => <li key={q}>{q}</li>)}</ul></div>
              </div>
              {card.lookalike && <p className="mt-3 text-sm"><b>Similar past students:</b> {card.lookalike.summary}</p>}
              {card.targets.length > 0 && <p className="mt-1 text-sm"><b>Target:</b> {card.targets.map((t) => t.text).join(' ')}</p>}
              <button onClick={() => window.print()} className="btn-ghost no-print mt-4"><Printer className="size-4" /> Print</button>
            </div>
          )}
        </Card>
      </div>

      <div className="space-y-5">
        <section className="card overflow-hidden">
          <div className="p-5" style={{ background: `linear-gradient(135deg, ${sm.bg}, #ffffff)` }}>
            <p className="label">System suggestion (advisory)</p>
            <SuggestionPill s={review.suggestion} large />
            <ul className="mt-3 space-y-1.5 text-sm">{review.because.map((b, i) => <li key={i}>• {b}</li>)}</ul>
          </div>
          <div className="border-t border-line p-5 text-xs text-muted">
            <p><b>Rule:</b> {review.rule}</p>
            <p className="mt-2">{review.advisory_note}</p>
          </div>
        </section>

        <Card title="Mentor's decision">
          <div className="space-y-2">
            {(Object.keys(DECISION_LABEL) as Decision[]).map((d) => (
              <label key={d} className={clsx('flex cursor-pointer items-center gap-3 rounded-xl border p-3 text-sm font-medium', form.decision === d ? 'border-brand-500 bg-brand-50' : 'border-line hover:bg-slate-50')}>
                <input type="radio" name="decision" className="accent-brand-700" checked={form.decision === d} onChange={() => setForm({ ...form, decision: d })} />
                {DECISION_LABEL[d]}
              </label>
            ))}
          </div>
          {form.decision === 'continue_with_conditions' && (
            <input className="input mt-3" placeholder="Conditions (required), e.g. keep yoga buddy until Feb" value={form.conditions} onChange={(e) => setForm({ ...form, conditions: e.target.value })} />
          )}
          <div className="mt-3 flex items-center justify-between">
            <span className="label mb-0">Report (required)</span>
            {pack && <button onClick={draftFromPack} className="text-xs font-semibold text-brand-700 hover:underline">Draft from review pack</button>}
          </div>
          <textarea className="input mt-1 min-h-32" placeholder="What you saw, what you discussed at the interview, and why you decided this…" value={form.report} onChange={(e) => setForm({ ...form, report: e.target.value })} />
          {err && <p className="mt-2 text-sm text-red-700">{err}</p>}
          <button onClick={save} disabled={saving} className="btn-primary mt-3 w-full justify-center">{saving ? 'Saving…' : 'Record decision'}</button>
          <p className="mt-2 text-[11px] text-muted">The decision and report are yours. The suggestion shown is stored alongside for the record.</p>

          {history.data && history.data.length > 0 && (
            <div className="mt-5 space-y-3 border-t border-line pt-4">
              <p className="label">Recorded decisions</p>
              {history.data.map((d) => (
                <div key={d.id} className="rounded-xl bg-slate-50 p-3 text-sm">
                  <p className="font-semibold">{DECISION_LABEL[d.decision]} <span className="font-normal text-muted">· {d.decided_by} · {new Date(d.decided_at).toLocaleString()}</span></p>
                  {d.conditions && <p className="mt-1"><b>Conditions:</b> {d.conditions}</p>}
                  <p className="mt-1 whitespace-pre-line text-slate-700">{d.report}</p>
                  {d.differs_from_suggestion && <p className="mt-1 text-xs text-amber-700">Differs from the suggestion shown ({SUGGESTION_META[d.suggestion_shown].label}): the mentor's call.</p>}
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
