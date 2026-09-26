import { Check, Clock, Loader2, MessageCircleHeart, Mic, Square, Target as TargetIcon, Users, X } from 'lucide-react'
import { useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, FlagChip, Sparkline } from '../../components/ui'
import { api, DIMENSIONS, useApi, type Dimension, type Flag, type Gap, type Journey, type Lookalikes } from '../../lib/api'
import { DIM_LABEL, DIM_MAX, FLAG_META, INTERVENTION_TYPES, firstName, fmt, pretty } from '../../lib/ui'

function DimChart({ dim, journey }: { dim: Dimension; journey: Journey }) {
  const data = journey.months.map((m, i) => ({ month: m, v: journey.series[dim][i] }))
  const flags = journey.flags.filter((f) => f.dimension === dim && f.type !== 'improved_after_intervention')
  const improved = journey.flags.some((f) => f.dimension === dim && f.type === 'improved_after_intervention')
  const color = flags.length ? FLAG_META[flags[0].type].color : improved ? FLAG_META.improved_after_intervention.color : '#1d4ed8'
  return (
    <div className="card p-4">
      <div className="mb-1 flex items-center justify-between">
        <p className="text-sm font-semibold">{DIM_LABEL[dim]}</p>
        <div className="flex gap-1">{[...new Set(journey.flags.filter((f) => f.dimension === dim).map((f) => f.type))].map((t) => (
          <span key={t} className="size-2.5 rounded-full" style={{ background: FLAG_META[t].color }} title={FLAG_META[t].label} />
        ))}</div>
      </div>
      <div className="h-32">
        <ResponsiveContainer>
          <LineChart data={data} margin={{ top: 8, right: 8, left: -28, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#eef1f6" />
            <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
            <YAxis domain={[0, DIM_MAX[dim]]} tick={{ fontSize: 10, fill: '#94a3b8' }} axisLine={false} tickLine={false} />
            <Tooltip contentStyle={{ borderRadius: 10, fontSize: 12 }} formatter={(v) => [v as number, DIM_LABEL[dim]]} />
            {flags.map((f, i) => (
              <ReferenceArea key={i} x1={f.months[0]} x2={f.months[f.months.length - 1]} fill={FLAG_META[f.type].color} fillOpacity={0.07} />
            ))}
            {journey.interventions.map((iv, i) => (
              <ReferenceLine key={i} x={iv.month} stroke="#1e8e4e" strokeDasharray="4 3" label={{ value: pretty(iv.type), fontSize: 10, fill: '#1e8e4e', position: 'insideTopRight' }} />
            ))}
            <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2.5} dot={{ r: 3.5, fill: '#fff', strokeWidth: 2 }} connectNulls={false} isAnimationActive={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}

function FlagCard({ f, onDismiss }: { f: Flag; onDismiss: (f: Flag) => void }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-line bg-white p-3.5">
      <span className="mt-1.5 size-2.5 shrink-0 rounded-full" style={{ background: FLAG_META[f.type].color }} />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <FlagChip type={f.type} />
          <span className="text-xs text-muted">{f.months.join(' · ')}</span>
          {f.status === 'dismissed' && <span className="pill bg-slate-100 text-slate-600">dismissed: {f.dismiss_reason}</span>}
        </div>
        <p className="mt-1.5 text-sm">{f.rule}</p>
      </div>
      {f.status !== 'dismissed' && f.type !== 'improved_after_intervention' && f.id && (
        <button onClick={() => onDismiss(f)} className="rounded-lg p-1 text-muted hover:bg-slate-100 hover:text-ink" title="Dismiss with a reason">
          <X className="size-4" />
        </button>
      )}
    </div>
  )
}

function VoiceNote({ id, month, onSaved }: { id: string; month: string; onSaved: () => void }) {
  const [state, setState] = useState<'idle' | 'rec' | 'busy'>('idle')
  const [result, setResult] = useState<{ transcript_mr: string; translation_en: string; intervention_suggestion: { month: string; type: string; note: string } | null; not_saved_reason?: string } | null>(null)
  const [err, setErr] = useState('')
  const rec = useRef<MediaRecorder | null>(null)
  const chunks = useRef<Blob[]>([])

  async function send(blob: Blob, name: string) {
    setState('busy'); setErr('')
    const form = new FormData()
    form.append('audio', blob, name)
    try { setResult(await api.upload(`/voice?student_id=${id}&month=${month}`, form)); onSaved() } catch (e) { setErr((e as Error).message) } finally { setState('idle') }
  }
  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const r = new MediaRecorder(stream)
      chunks.current = []
      r.ondataavailable = (e) => chunks.current.push(e.data)
      r.onstop = () => { stream.getTracks().forEach((t) => t.stop()); send(new Blob(chunks.current, { type: 'audio/webm' }), 'note.webm') }
      r.start(); rec.current = r; setState('rec')
    } catch { setErr('Microphone not available; upload a clip instead.') }
  }
  async function confirm() {
    const s = result?.intervention_suggestion
    if (!s) return
    await api.post('/interventions', { student_id: id, month: s.month, type: s.type, note: s.note, by: 'Mentor A (voice)' })
    setResult(null); onSaved()
  }
  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        {state === 'rec'
          ? <button onClick={() => rec.current?.stop()} className="btn bg-red-600 text-white"><Square className="size-4" /> Stop</button>
          : <button onClick={start} disabled={state === 'busy'} className="btn-ghost"><Mic className="size-4" /> Record Marathi note</button>}
        <label className="btn-ghost cursor-pointer">Upload clip<input type="file" accept="audio/*" hidden onChange={(e) => e.target.files?.[0] && send(e.target.files[0], e.target.files[0].name)} /></label>
        {state === 'busy' && <Loader2 className="size-4 animate-spin text-muted" />}
      </div>
      {err && <p className="text-xs text-red-700">{err}</p>}
      {result && (
        <div className="rounded-xl bg-slate-50 p-3 text-sm">
          <p className="font-medium">{result.transcript_mr}</p>
          <p className="text-muted">{result.translation_en}</p>
          {result.not_saved_reason && <p className="mt-1 text-xs text-amber-700">{result.not_saved_reason}</p>}
          {result.intervention_suggestion && (
            <button onClick={confirm} className="btn-primary mt-2 px-3 py-1.5 text-xs"><Check className="size-3.5" /> Log intervention: {pretty(result.intervention_suggestion.type)} ({result.intervention_suggestion.month})</button>
          )}
        </div>
      )}
    </div>
  )
}

export default function JourneyTab({ id, journey, onChange }: { id: string; journey: Journey; onChange: () => void }) {
  const gap = useApi<Gap>(`/students/${id}/gap`)
  const look = useApi<Lookalikes>(`/students/${id}/lookalikes`)
  const [iv, setIv] = useState({ month: 'Oct', type: 'mentor_call', note: '' })
  const [saving, setSaving] = useState(false)
  const name = firstName(journey.student.alias)
  const incidents = journey.conduct.incidents

  async function dismiss(f: Flag) {
    const reason = window.prompt(`Why dismiss "${FLAG_META[f.type].label}" for ${name}? (recorded, not hidden)`)
    if (!reason?.trim()) return
    await api.post(`/flags/${f.id}/dismiss`, { reason })
    onChange()
  }
  async function addIntervention() {
    setSaving(true)
    try { await api.post('/interventions', { student_id: id, ...iv, by: 'Mentor A' }); setIv({ ...iv, note: '' }); onChange(); look.reload() } finally { setSaving(false) }
  }
  const order = { conduct_concern: 0, repeated_decline: 1, sudden_change: 2, missing_participation: 3, improved_after_intervention: 4 }
  const flags = [...journey.flags].sort((a, b) => order[a.type] - order[b.type])

  return (
    <div className="grid gap-5 xl:grid-cols-3">
      <div className="space-y-5 xl:col-span-2">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {DIMENSIONS.map((d) => <DimChart key={d} dim={d} journey={journey} />)}
        </div>

        <Card title={`Evidence flags (${flags.length})`} action={<span className="text-xs text-muted">No score: each flag shows its rule, months and values</span>}>
          {flags.length === 0 ? <p className="text-sm text-muted">No flags: steady record.</p> : (
            <div className="space-y-2.5">{flags.map((f, i) => <FlagCard key={f.id ?? i} f={f} onDismiss={dismiss} />)}</div>
          )}
          <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-line pt-4 text-sm">
            <span className="font-semibold">Conduct:</span>
            {journey.months.map((m, i) => (
              <span key={m} className={incidents[i] ? 'pill bg-pink-50 text-pink-800' : 'pill bg-slate-50 text-slate-500'} title={journey.conduct.notes[i] ?? ''}>
                {m} {incidents[i] === null ? '–' : incidents[i]}
              </span>
            ))}
          </div>
        </Card>
      </div>

      <div className="space-y-5">
        <Card title={<span className="flex items-center gap-2"><MessageCircleHeart className="size-5 text-brand-700" /> {name}'s own view</span>}>
          {!gap.data ? <p className="text-sm text-muted">Loading…</p> : gap.data.selfchecks.length === 0 ? (
            <p className="text-sm text-muted">No self-check yet. <Link to="/app/self-check" className="font-semibold text-brand-700">Add one</Link></p>
          ) : gap.data.selfchecks.map((sc) => (
            <div key={sc.month} className="space-y-2">
              {sc.student_words.mr && (
                <blockquote className="rounded-xl bg-brand-50 p-3 text-sm">
                  <p className="font-medium text-brand-800">“{sc.student_words.mr}”</p>
                  <p className="text-brand-700/80">{sc.student_words.en} <span className="text-xs">({sc.month})</span></p>
                </blockquote>
              )}
              {sc.areas.map((a) => (
                <div key={a.area} className="flex items-center justify-between text-sm">
                  <span className="capitalize">{a.area}</span>
                  <span className="text-muted">self: <b className="text-ink">{a.self_label}</b> · record: <b className="text-ink">{a.record_label?.replace(' of the hostel', '') ?? '–'}</b></span>
                </div>
              ))}
              {sc.areas.filter((a) => a.starter).map((a) => (
                <p key={a.area} className="rounded-xl border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">💬 {a.starter}</p>
              ))}
            </div>
          ))}
        </Card>

        <Card title={<span className="flex items-center gap-2"><TargetIcon className="size-5 text-brand-700" /> Next-month targets</span>}>
          {journey.targets.length === 0 ? <p className="text-sm text-muted">No open concerns, so no targets.</p> : (
            <ul className="space-y-2">{journey.targets.map((t) => (
              <li key={t.flag_id} className="flex items-start gap-2 text-sm">
                {t.status === 'met' ? <Check className="mt-0.5 size-4 text-green-600" /> : t.status === 'not met' ? <X className="mt-0.5 size-4 text-red-600" /> : <Clock className="mt-0.5 size-4 text-muted" />}
                <span>{t.text} {t.actual !== null && <span className="text-muted">(actual {fmt(t.actual)}{t.status === 'met' ? ': met' : ''})</span>}</span>
              </li>
            ))}</ul>
          )}
        </Card>

        <Card title={<span className="flex items-center gap-2"><Users className="size-5 text-brand-700" /> Look-alike journeys</span>}>
          {!look.data ? <p className="text-sm text-muted">Loading…</p> : (
            <>
              <p className="mb-3 text-sm">{look.data.summary}</p>
              <div className="mb-2 flex items-center gap-2 text-xs text-muted">
                <span className="w-16">{name}</span>
                <div className="flex-1"><Sparkline values={look.data.student_key_series} color="#1d4ed8" max={DIM_MAX[look.data.key_dimension]} height={28} /></div>
              </div>
              <ul className="space-y-1.5">{look.data.matches.map((m) => (
                <li key={m.student.id} className="flex items-center gap-2 text-xs">
                  <span className="w-16 font-mono text-muted">{m.student.id}</span>
                  <div className="flex-1"><Sparkline values={m.key_series} color={m.outcome === 'recovered' ? '#1e8e4e' : '#94a3b8'} max={DIM_MAX[look.data!.key_dimension]} height={24} /></div>
                  <span className={m.outcome === 'recovered' ? 'pill bg-green-50 text-green-700' : 'pill bg-slate-100 text-slate-600'}>{m.outcome}</span>
                  <span className="w-20 truncate text-muted" title={m.interventions.map((x) => pretty(x.type)).join(', ')}>{m.interventions.map((x) => pretty(x.type)).join(', ') || 'no help'}</span>
                </li>
              ))}</ul>
              <p className="mt-3 text-[11px] text-muted">{look.data.note}</p>
            </>
          )}
        </Card>

        <Card title="Log an intervention">
          <div className="grid grid-cols-2 gap-2">
            <select className="input" value={iv.type} onChange={(e) => setIv({ ...iv, type: e.target.value })}>
              {INTERVENTION_TYPES.map((t) => <option key={t} value={t}>{pretty(t)}</option>)}
            </select>
            <select className="input" value={iv.month} onChange={(e) => setIv({ ...iv, month: e.target.value })}>
              {journey.months.map((m) => <option key={m}>{m}</option>)}
            </select>
          </div>
          <input className="input mt-2" placeholder="Note (optional)" value={iv.note} onChange={(e) => setIv({ ...iv, note: e.target.value })} />
          <button onClick={addIntervention} disabled={saving} className="btn-primary mt-3 w-full justify-center">{saving ? 'Saving…' : 'Save intervention'}</button>
          <div className="mt-4 border-t border-line pt-4">
            <p className="label">Or speak it (Bol)</p>
            <VoiceNote id={id} month={journey.months[journey.months.length - 1]} onSaved={onChange} />
          </div>
          {journey.interventions.length > 0 && (
            <ul className="mt-4 space-y-1 border-t border-line pt-3 text-sm">
              {journey.interventions.map((x, i) => <li key={i}><b>{x.month}</b> · {pretty(x.type)} <span className="text-muted">{x.note} {x.by && `(${x.by})`}</span></li>)}
            </ul>
          )}
          {journey.notes.length > 0 && (
            <ul className="mt-3 space-y-1.5 text-sm">
              {journey.notes.map((n, i) => <li key={i} className="rounded-lg bg-slate-50 p-2"><b>{n.month}</b> {n.text_mr} <span className="block text-muted">{n.text_en}</span></li>)}
            </ul>
          )}
        </Card>
      </div>
    </div>
  )
}
