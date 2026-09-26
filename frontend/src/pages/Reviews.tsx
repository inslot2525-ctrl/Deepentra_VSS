import clsx from 'clsx'
import { ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Avatar, Card, ErrorBox, Loading, PageHeader, StatusPill, SuggestionPill } from '../components/ui'
import { useApi, type ReviewQueueRow, type Suggestion } from '../lib/api'
import { DECISION_LABEL, SUGGESTION_META, initials } from '../lib/ui'

const CRITERIA = ['Attendance', 'Conduct', 'Academics', 'Participation', 'Monthly records']

export default function Reviews() {
  const { data, error } = useApi<ReviewQueueRow[]>('/reviews')
  const [filter, setFilter] = useState<Suggestion | 'decided' | ''>('')
  if (error) return <ErrorBox error={error} />
  if (!data) return <Loading />

  const count = (s: Suggestion) => data.filter((r) => r.suggestion === s && !r.decision).length
  const rows = data.filter((r) => !filter || (filter === 'decided' ? r.decision : r.suggestion === filter && !r.decision))
  const tabs: { id: Suggestion | 'decided' | ''; label: string; n: number }[] = [
    { id: '', label: 'All', n: data.length },
    { id: 'discuss_at_interview', label: 'Discuss at interview', n: count('discuss_at_interview') },
    { id: 'continue_with_support_plan', label: 'Support plan', n: count('continue_with_support_plan') },
    { id: 'continue', label: 'Continue', n: count('continue') },
    { id: 'decided', label: 'Decided', n: data.filter((r) => r.decision).length },
  ]

  return (
    <div>
      <PageHeader title="Six-month reviews" subtitle="Jul–Dec cycle. Suggestions are advisory; each decision and its report are the mentor's." />
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        {(['discuss_at_interview', 'continue_with_support_plan', 'continue'] as Suggestion[]).map((s) => (
          <button key={s} onClick={() => setFilter(s)} className="card p-5 text-left transition hover:-translate-y-0.5">
            <p className="text-sm font-medium text-slate-700">{SUGGESTION_META[s].label}</p>
            <p className="mt-2 text-3xl font-semibold" style={{ color: SUGGESTION_META[s].color }}>{count(s)}</p>
            <p className="mt-1 text-xs text-muted">awaiting the mentor's decision</p>
          </button>
        ))}
      </div>
      <Card>
        <div className="mb-4 flex flex-wrap gap-1">
          {tabs.map((t) => (
            <button key={t.id} onClick={() => setFilter(t.id)}
              className={clsx('rounded-full px-3.5 py-1.5 text-sm font-semibold', filter === t.id ? 'bg-brand-700 text-white' : 'text-slate-600 hover:bg-slate-100')}>
              {t.label} <span className="opacity-70">{t.n}</span>
            </button>
          ))}
        </div>
        <div className="-mx-5 overflow-x-auto">
          <table className="w-full min-w-[860px] text-sm">
            <thead>
              <tr className="border-b border-line text-left text-[13px] font-semibold text-slate-600">
                <th className="px-5 py-2.5">Student</th>
                {CRITERIA.map((c) => <th key={c} className="px-2">{c}</th>)}
                <th className="px-2">Suggestion</th><th className="px-2">Decision</th><th />
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.student.id} className="border-b border-line/70 last:border-0 hover:bg-slate-50">
                  <td className="px-5 py-2.5">
                    <Link to={`/app/students/${r.student.id}?tab=review`} className="flex items-center gap-3">
                      <Avatar text={initials(r.student.alias)} />
                      <span><span className="block font-medium">{r.student.alias}</span><span className="font-mono text-xs text-muted">{r.student.id} · {r.student.hostel}</span></span>
                    </Link>
                  </td>
                  {CRITERIA.map((c) => <td key={c} className="px-2">{r.criteria[c] && <StatusPill status={r.criteria[c]} />}</td>)}
                  <td className="px-2"><SuggestionPill s={r.suggestion} /></td>
                  <td className="px-2">{r.decision ? <span className="pill bg-slate-900 text-white">{DECISION_LABEL[r.decision]}</span> : <span className="text-muted">pending</span>}</td>
                  <td className="px-5 text-right"><Link to={`/app/students/${r.student.id}?tab=review`} className="text-brand-700"><ChevronRight className="ml-auto size-4" /></Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
