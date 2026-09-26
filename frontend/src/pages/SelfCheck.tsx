import clsx from 'clsx'
import { CheckCircle2 } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Card, PageHeader } from '../components/ui'
import { api, MONTHS, useApi, type Gap, type StudentRow } from '../lib/api'

const SCALE = [
  { v: 1, emoji: '😟', mr: 'कमी', en: 'poor' },
  { v: 2, emoji: '🙂', mr: 'ठीक', en: 'okay' },
  { v: 3, emoji: '😄', mr: 'छान', en: 'good' },
]

function Scale({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  return (
    <div className="grid grid-cols-3 gap-2">
      {SCALE.map((s) => (
        <button key={s.v} type="button" onClick={() => onChange(s.v)}
          className={clsx('rounded-2xl border p-3 text-center transition', value === s.v ? 'border-brand-500 bg-brand-50 ring-2 ring-brand-100' : 'border-line hover:bg-slate-50')}>
          <span className="block text-3xl">{s.emoji}</span>
          <span className="mt-1 block text-sm font-semibold">{s.mr}</span>
          <span className="block text-xs text-muted">{s.en}</span>
        </button>
      ))}
    </div>
  )
}

export default function SelfCheck() {
  const { data: students } = useApi<StudentRow[]>('/students')
  const [f, setF] = useState({ student_id: 'S012', month: 'Dec', yoga_self: 0, studies_self: 0, hard_thing_mr: '' })
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [done, setDone] = useState<{ themes: string[]; gap: Gap } | null>(null)

  async function submit() {
    setErr('')
    if (!f.yoga_self || !f.studies_self) return setErr('दोन्ही प्रश्नांची उत्तरे द्या · Please answer both questions.')
    setBusy(true)
    try { setDone(await api.post('/selfcheck', f)) } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }

  return (
    <div>
      <PageHeader title="Student self-check · स्व-तपासणी" subtitle="Three questions, once a month, on the hostel tablet. The student's words are quoted as written; nothing here is scored." />
      <div className="grid gap-5 lg:grid-cols-5">
        <div className="mx-auto w-full max-w-md lg:col-span-3">
          <div className="card overflow-hidden">
            <div className="bg-gradient-to-br from-brand-700 to-brand-500 p-5 text-white">
              <p className="text-sm opacity-80">नमस्कार! Hello!</p>
              <p className="text-lg font-semibold">हा महिना तुमच्यासाठी कसा होता?</p>
              <p className="text-sm opacity-80">How was this month for you?</p>
            </div>
            <div className="space-y-5 p-5">
              <div className="grid grid-cols-2 gap-2">
                <select className="input" value={f.student_id} onChange={(e) => setF({ ...f, student_id: e.target.value })}>
                  {students?.map((s) => <option key={s.id} value={s.id}>{s.id} · {s.alias.replace(' (DUMMY)', '')}</option>)}
                </select>
                <select className="input" value={f.month} onChange={(e) => setF({ ...f, month: e.target.value })}>
                  {MONTHS.map((m) => <option key={m}>{m}</option>)}
                </select>
              </div>
              <div><p className="mb-2 font-semibold">१. योग कसा झाला? <span className="font-normal text-muted">How did yoga go?</span></p><Scale value={f.yoga_self} onChange={(v) => setF({ ...f, yoga_self: v })} /></div>
              <div><p className="mb-2 font-semibold">२. अभ्यास कसा झाला? <span className="font-normal text-muted">How did studies go?</span></p><Scale value={f.studies_self} onChange={(v) => setF({ ...f, studies_self: v })} /></div>
              <div>
                <p className="mb-2 font-semibold">३. या महिन्यात काय अवघड वाटले? <span className="font-normal text-muted">What felt hard this month?</span></p>
                <textarea className="input min-h-24" placeholder="मराठी किंवा English मध्ये लिहा…" value={f.hard_thing_mr} onChange={(e) => setF({ ...f, hard_thing_mr: e.target.value })} />
              </div>
              {err && <p className="text-sm text-red-700">{err}</p>}
              <button onClick={submit} disabled={busy} className="btn-primary w-full justify-center py-3 text-base">{busy ? 'पाठवत आहे…' : 'पाठवा · Submit'}</button>
            </div>
          </div>
        </div>
        <div className="lg:col-span-2">
          <Card title="What the mentor sees">
            {!done ? <p className="text-sm text-muted">After submitting, the mentor sees the student's own view next to the register, plus a conversation starter where they differ. It's never a verdict.</p> : (
              <div className="space-y-3 text-sm">
                <p className="flex items-center gap-2 font-semibold text-green-700"><CheckCircle2 className="size-4" /> Saved</p>
                {done.themes.length > 0 && <p>Themes (from what they wrote): {done.themes.map((t) => <span key={t} className="pill mr-1 bg-brand-50 text-brand-700">{t}</span>)}</p>}
                {done.gap.selfchecks.filter((s) => s.month === f.month).flatMap((s) => s.areas).map((a) => (
                  <p key={a.area} className={clsx('rounded-xl p-3', a.starter ? 'border border-amber-200 bg-amber-50 text-amber-900' : 'bg-slate-50')}>
                    {a.starter ?? `${a.area}: self "${a.self_label}", register ${a.record_label ?? 'not recorded yet'}; no gap.`}
                  </p>
                ))}
                <Link to={`/app/students/${f.student_id}`} className="font-semibold text-brand-700">Open {f.student_id}'s journey →</Link>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  )
}
