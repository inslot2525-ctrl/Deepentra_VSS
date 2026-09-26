import { ChevronRight } from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Avatar, Card, ErrorBox, Loading, PageHeader, SuggestionPill } from '../components/ui'
import { useApi, type ReviewQueueRow, type StudentRow } from '../lib/api'
import { initials } from '../lib/ui'

export default function Students() {
  const { data, error } = useApi<StudentRow[]>('/students')
  const reviews = useApi<ReviewQueueRow[]>('/reviews')
  const [q, setQ] = useState('')
  const [hostel, setHostel] = useState('')
  const [onlyFlagged, setOnlyFlagged] = useState(false)
  const suggestion = useMemo(() => new Map(reviews.data?.map((r) => [r.student.id, r.suggestion])), [reviews.data])

  const rows = useMemo(() => (data ?? []).filter((s) =>
    (!q || s.alias.toLowerCase().includes(q.toLowerCase()) || s.id.toLowerCase().includes(q.toLowerCase()))
    && (!hostel || s.hostel === hostel) && (!onlyFlagged || s.open_flags > 0)), [data, q, hostel, onlyFlagged])

  if (error) return <ErrorBox error={error} />
  if (!data) return <Loading />
  const hostels = [...new Set(data.map((s) => s.hostel))].sort()

  return (
    <div>
      <PageHeader title="Students" subtitle={`${data.length} students in the current cohort (dummy data)`} />
      <Card>
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <input className="input max-w-xs" placeholder="Search name or ID" value={q} onChange={(e) => setQ(e.target.value)} />
          <select className="input w-auto" value={hostel} onChange={(e) => setHostel(e.target.value)}>
            <option value="">All hostels</option>
            {hostels.map((h) => <option key={h}>{h}</option>)}
          </select>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={onlyFlagged} onChange={(e) => setOnlyFlagged(e.target.checked)} className="accent-brand-700" />
            Only students with open flags
          </label>
          <span className="ml-auto text-sm text-muted">{rows.length} shown</span>
        </div>
        <div className="-mx-5 overflow-x-auto">
          <table className="w-full min-w-[640px] text-sm">
            <thead>
              <tr className="border-b border-line text-left text-[13px] font-semibold text-slate-600">
                <th className="px-5 py-2.5">Student</th><th className="px-2">Hostel</th><th className="px-2">Year</th>
                <th className="px-2">Course</th><th className="px-2">Open flags</th><th className="px-2">Review suggestion</th><th />
              </tr>
            </thead>
            <tbody>
              {rows.map((s) => (
                <tr key={s.id} className="border-b border-line/70 last:border-0 hover:bg-slate-50">
                  <td className="px-5 py-2.5">
                    <Link to={`/app/students/${s.id}`} className="flex items-center gap-3">
                      <Avatar text={initials(s.alias)} />
                      <span><span className="block font-medium">{s.alias}</span><span className="font-mono text-xs text-muted">{s.id}</span></span>
                    </Link>
                  </td>
                  <td className="px-2">{s.hostel}</td><td className="px-2">{s.year}</td><td className="px-2">{s.course}</td>
                  <td className="px-2">{s.open_flags ? <span className="pill bg-red-50 text-red-700">{s.open_flags}</span> : <span className="text-muted">–</span>}</td>
                  <td className="px-2">{suggestion.get(s.id) && <SuggestionPill s={suggestion.get(s.id)!} />}</td>
                  <td className="px-5 text-right"><Link to={`/app/students/${s.id}`} className="text-brand-700"><ChevronRight className="ml-auto size-4" /></Link></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}
