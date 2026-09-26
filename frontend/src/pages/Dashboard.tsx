import { Activity, ArrowRight, Camera, ClipboardCheck, HeartHandshake, MessageCircleWarning, Sparkles, Users } from 'lucide-react'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import AskAvlokan from '../components/AskAvlokan'
import { Avatar, Card, DeltaPill, ErrorBox, Loading, PageHeader, StatusPill, SuggestionPill } from '../components/ui'
import { useApi, type QueueFlag, type ReviewQueueRow, type StudentRow, type Trends } from '../lib/api'
import { FLAG_META, initials } from '../lib/ui'

const CONCERN = ['repeated_decline', 'sudden_change', 'missing_participation', 'conduct_concern'] as const

function Kpi({ title, value, pill, sub, icon }: { title: string; value: ReactNode; pill?: ReactNode; sub: string; icon: ReactNode }) {
  return (
    <div className="card p-5">
      <div className="flex items-start justify-between">
        <p className="text-[15px] font-medium text-slate-700">{title}</p>
        <span className="text-brand-700">{icon}</span>
      </div>
      <div className="mt-4 flex items-center gap-3">
        <p className="text-3xl font-semibold tracking-tight">{value}</p>
        {pill}
      </div>
      <p className="mt-1.5 text-xs text-muted">{sub}</p>
    </div>
  )
}

export default function Dashboard() {
  const students = useApi<StudentRow[]>('/students')
  const flags = useApi<QueueFlag[]>('/flags')
  const reviews = useApi<ReviewQueueRow[]>('/reviews')
  const trends = useApi<Trends>('/insights/trends')

  if (students.error) return <ErrorBox error={students.error} />
  if (!students.data || !flags.data || !reviews.data || !trends.data) return <Loading label="Loading the hostel dashboard…" />

  const n = students.data.length
  const concernStudents = new Set(flags.data.filter((f) => (CONCERN as readonly string[]).includes(f.type)).map((f) => f.student.id))
  const improved = flags.data.filter((f) => f.type === 'improved_after_intervention').length
  const discuss = reviews.data.filter((r) => r.suggestion === 'discuss_at_interview')
  const decided = reviews.data.filter((r) => r.decision).length
  const hostels = new Set(students.data.map((s) => s.hostel)).size

  const trend = trends.data.averages.map((a) => ({
    month: a.month,
    'Academics %': a.academics_pct,
    'Class attendance %': a.class_attendance_pct,
    'Yoga attendance %': a.yoga_days !== undefined ? Math.round((a.yoga_days / 30) * 100) : undefined,
  }))
  const attention = [...reviews.data]
    .filter((r) => r.suggestion !== 'continue')
    .sort((a, b) => (a.suggestion === b.suggestion ? a.student.id.localeCompare(b.student.id) : a.suggestion === 'discuss_at_interview' ? -1 : 1))
    .slice(0, 7)

  return (
    <div>
      <PageHeader
        title="Dashboard"
        subtitle="Jul–Dec cycle · monthly Avlokan records, evidence flags and six-month review readiness"
        actions={<>
          <Link to="/app/capture" className="btn-ghost"><Camera className="size-4" /> Capture register</Link>
          <Link to="/app/reviews" className="btn-primary"><ClipboardCheck className="size-4" /> Six-month reviews</Link>
        </>}
      />

      <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <Kpi title="Students monitored" value={n} icon={<Users className="size-5" />} pill={<DeltaPill tone="blue">{hostels} hostels</DeltaPill>} sub="current cohort, 6 monthly records each" />
        <Kpi title="Students with active concerns" value={concernStudents.size} icon={<MessageCircleWarning className="size-5" />}
          pill={<DeltaPill tone="amber">{Math.round((100 * concernStudents.size) / n)}% of cohort</DeltaPill>} sub="each flag shows its rule, months and values" />
        <Kpi title="To discuss at interview" value={discuss.length} icon={<ClipboardCheck className="size-5" />}
          pill={<DeltaPill tone="blue">{decided} decided</DeltaPill>} sub="advisory only: the mentor decides" />
        <Kpi title="Improved after help" value={improved} icon={<HeartHandshake className="size-5" />}
          pill={<DeltaPill tone="green">▲ recovered</DeltaPill>} sub="students who bounced back after an intervention" />
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <Card title="Cohort trend (monthly average)" className="xl:col-span-2">
          <div className="h-72">
            <ResponsiveContainer>
              <AreaChart data={trend} margin={{ left: -18, right: 8, top: 8 }}>
                <defs>
                  {[['a', '#1d4ed8'], ['b', '#22c55e'], ['c', '#38bdf8']].map(([id, c]) => (
                    <linearGradient key={id} id={`g${id}`} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={c} stopOpacity={0.25} />
                      <stop offset="100%" stopColor={c} stopOpacity={0} />
                    </linearGradient>
                  ))}
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e6eaf1" />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ borderRadius: 12, border: '1px solid #e6eaf1' }} />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
                <Area type="monotone" dataKey="Class attendance %" stroke="#38bdf8" fill="url(#gc)" strokeWidth={2} dot={{ r: 3, fill: '#fff' }} />
                <Area type="monotone" dataKey="Yoga attendance %" stroke="#22c55e" fill="url(#gb)" strokeWidth={2} dot={{ r: 3, fill: '#fff' }} />
                <Area type="monotone" dataKey="Academics %" stroke="#1d4ed8" fill="url(#ga)" strokeWidth={2} dot={{ r: 3, fill: '#fff' }} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card title="New concerns by month">
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={trends.data.flags_raised} margin={{ left: -24, right: 4, top: 8 }} barCategoryGap={10}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e6eaf1" vertical={false} />
                <XAxis dataKey="month" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip cursor={{ fill: '#f1f5f9' }} contentStyle={{ borderRadius: 12, border: '1px solid #e6eaf1' }} />
                <Legend iconType="square" wrapperStyle={{ fontSize: 11 }} />
                {CONCERN.map((t) => (
                  <Bar key={t} dataKey={t} name={FLAG_META[t].label} stackId="a" fill={FLAG_META[t].color} radius={t === 'conduct_concern' ? [4, 4, 0, 0] : 0} />
                ))}
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-3">
        <Card
          title="Students needing attention"
          className="xl:col-span-2"
          action={<Link to="/app/reviews" className="flex items-center gap-1 text-sm font-semibold text-brand-700 hover:underline">All reviews <ArrowRight className="size-4" /></Link>}
        >
          <div className="-mx-5 overflow-x-auto">
            <table className="w-full min-w-[640px] text-sm">
              <thead>
                <tr className="border-b border-line text-left text-[13px] font-semibold text-slate-600">
                  <th className="px-5 py-2.5">Student</th>
                  <th className="px-2 py-2.5">Hostel</th>
                  <th className="px-2 py-2.5">Attendance</th>
                  <th className="px-2 py-2.5">Conduct</th>
                  <th className="px-2 py-2.5">Participation</th>
                  <th className="px-5 py-2.5">Suggestion (advisory)</th>
                </tr>
              </thead>
              <tbody>
                {attention.map((r) => (
                  <tr key={r.student.id} className="border-b border-line/70 last:border-0 hover:bg-slate-50">
                    <td className="px-5 py-3">
                      <Link to={`/app/students/${r.student.id}`} className="flex items-center gap-3">
                        <Avatar text={initials(r.student.alias)} />
                        <span>
                          <span className="block font-medium">{r.student.alias}</span>
                          <span className="font-mono text-xs text-muted">{r.student.id} · {r.student.year}</span>
                        </span>
                      </Link>
                    </td>
                    <td className="px-2 py-3">{r.student.hostel}</td>
                    <td className="px-2 py-3"><StatusPill status={r.criteria.Attendance} /></td>
                    <td className="px-2 py-3"><StatusPill status={r.criteria.Conduct} /></td>
                    <td className="px-2 py-3"><StatusPill status={r.criteria.Participation} /></td>
                    <td className="px-5 py-3"><SuggestionPill s={r.suggestion} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card title={<span className="flex items-center gap-2">Ask Avlokan <Activity className="size-4 text-muted" /></span>} action={<Sparkles className="size-5 text-brand-600" />}>
          <AskAvlokan compact />
        </Card>
      </div>
    </div>
  )
}
