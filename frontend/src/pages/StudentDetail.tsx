import clsx from 'clsx'
import { ArrowLeft } from 'lucide-react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { Avatar, ErrorBox, Loading, SuggestionPill } from '../components/ui'
import { useApi, type Journey, type Review } from '../lib/api'
import { initials } from '../lib/ui'
import GradeCardTab from './student/GradeCardTab'
import JourneyTab from './student/JourneyTab'
import ReviewTab from './student/ReviewTab'

const TABS = [
  { id: 'journey', label: 'Journey' },
  { id: 'grade-card', label: 'Monthly grade cards' },
  { id: 'review', label: 'Six-month review' },
] as const

export default function StudentDetail() {
  const { id = '' } = useParams()
  const [params, setParams] = useSearchParams()
  const tab = (params.get('tab') ?? 'journey') as (typeof TABS)[number]['id']
  const journey = useApi<Journey>(`/students/${id}/journey`)
  const review = useApi<Review>(`/students/${id}/review`)

  if (journey.error) return <ErrorBox error={journey.error} hint="Check the student ID, or start the backend." />
  if (!journey.data) return <Loading />
  const st = journey.data.student
  const reload = () => { journey.reload(); review.reload() }

  return (
    <div>
      <Link to="/app/students" className="no-print mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-muted hover:text-ink">
        <ArrowLeft className="size-4" /> All students
      </Link>
      <div className="card mb-5 flex flex-wrap items-center gap-4 p-5">
        <Avatar text={initials(st.alias)} className="size-14 text-lg" />
        <div className="min-w-0 flex-1">
          <h1 className="text-xl font-bold tracking-tight">{st.alias}</h1>
          <p className="text-sm text-muted">
            <span className="font-mono">{st.id}</span> · Hostel {st.hostel} · {st.year} {st.course}
            {journey.data.missing_months.length > 0 && <span className="text-red-700"> · missing record: {journey.data.missing_months.join(', ')}</span>}
          </p>
        </div>
        {review.data && (
          <div className="text-right">
            <p className="text-xs font-semibold uppercase tracking-wide text-muted">Six-month suggestion (advisory)</p>
            <div className="mt-1"><SuggestionPill s={review.data.suggestion} large /></div>
          </div>
        )}
      </div>

      <div className="no-print mb-5 flex gap-1 rounded-full border border-line bg-white p-1 shadow-card sm:w-fit">
        {TABS.map((t) => (
          <button key={t.id} onClick={() => setParams({ tab: t.id })}
            className={clsx('flex-1 rounded-full px-4 py-2 text-sm font-semibold transition sm:flex-none', tab === t.id ? 'bg-brand-700 text-white shadow' : 'text-slate-600 hover:bg-slate-50')}>
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'journey' && <JourneyTab id={id} journey={journey.data} onChange={reload} />}
      {tab === 'grade-card' && <GradeCardTab id={id} />}
      {tab === 'review' && <ReviewTab id={id} review={review.data} onChange={reload} />}
    </div>
  )
}
