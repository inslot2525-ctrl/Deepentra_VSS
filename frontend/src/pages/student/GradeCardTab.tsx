import clsx from 'clsx'
import { ArrowDownRight, ArrowUpRight, CheckCircle2, CircleAlert, Printer, Sparkle } from 'lucide-react'
import { useState } from 'react'
import { Card, ErrorBox, FlagChip, Loading } from '../../components/ui'
import { DIMENSIONS, MONTHS, useApi, type Flag, type GradeCard } from '../../lib/api'
import { DIM_LABEL, fmt } from '../../lib/ui'

const STATE = {
  active: { label: 'Active', cls: 'bg-red-50 text-red-700', icon: CircleAlert },
  resolved: { label: 'Resolved', cls: 'bg-green-50 text-green-700', icon: CheckCircle2 },
  positive: { label: 'Positive', cls: 'bg-green-50 text-green-700', icon: Sparkle },
} as const

export default function GradeCardTab({ id }: { id: string }) {
  const [month, setMonth] = useState<string>('Dec')
  const { data, error, loading } = useApi<GradeCard>(`/students/${id}/grade-card?month=${month}`)
  const key = (f: Flag) => `${f.type}|${f.dimension}`
  const newKeys = new Set(data?.changes.new.map(key))
  const resolvedKeys = new Set(data?.changes.resolved_this_month.map(key))

  return (
    <div className="space-y-5">
      <div className="no-print flex flex-wrap items-center gap-3">
        <div className="flex gap-1 rounded-full border border-line bg-white p-1 shadow-card">
          {MONTHS.map((m) => (
            <button key={m} onClick={() => setMonth(m)}
              className={clsx('rounded-full px-3.5 py-1.5 text-sm font-semibold', m === month ? 'bg-brand-700 text-white' : 'text-slate-600 hover:bg-slate-50')}>
              {m}
            </button>
          ))}
        </div>
        <span className="text-sm text-muted">Each month's card adds that month's record; flags are re-checked as of that month.</span>
        <button onClick={() => window.print()} className="btn-ghost ml-auto"><Printer className="size-4" /> Print card</button>
      </div>

      {error && <ErrorBox error={error} />}
      {loading && !data && <Loading />}
      {data && (
        <>
          <Card title={`${data.month} grade card · ${data.months_covered.length} of 6 months`}
            action={<span className="text-sm text-muted">{data.summary.split(': ')[1]}</span>}>
            <div className="-mx-5 overflow-x-auto">
              <table className="w-full min-w-[620px] text-sm">
                <thead>
                  <tr className="border-b border-line text-left text-[13px] font-semibold text-slate-600">
                    <th className="px-5 py-2">Area</th>
                    {data.months_covered.map((m) => <th key={m} className={clsx('px-2 py-2 text-center', m === data.month && 'text-brand-700')}>{m}</th>)}
                    <th className="px-5 py-2 text-right">vs last month</th>
                  </tr>
                </thead>
                <tbody>
                  {DIMENSIONS.map((d) => {
                    const ch = data.this_month[d].change
                    return (
                      <tr key={d} className="border-b border-line/70">
                        <td className="px-5 py-2.5 font-medium">{DIM_LABEL[d]}</td>
                        {data.table[d].map((v, i) => (
                          <td key={i} className={clsx('px-2 py-2.5 text-center tabular-nums', data.months_covered[i] === data.month && 'bg-brand-50 font-semibold')}>{fmt(v)}</td>
                        ))}
                        <td className="px-5 py-2.5 text-right">
                          {ch === null ? <span className="text-muted">–</span> : ch === 0 ? <span className="text-muted">0</span> : (
                            <span className={clsx('inline-flex items-center gap-0.5 font-semibold', ch > 0 ? 'text-green-700' : 'text-red-700')}>
                              {ch > 0 ? <ArrowUpRight className="size-4" /> : <ArrowDownRight className="size-4" />}{ch > 0 ? '+' : ''}{fmt(ch)}
                            </span>
                          )}
                        </td>
                      </tr>
                    )
                  })}
                  <tr>
                    <td className="px-5 py-2.5 font-medium">Conduct incidents</td>
                    {data.conduct.incidents.map((n, i) => (
                      <td key={i} title={data.conduct.notes[i] ?? ''} className={clsx('px-2 py-2.5 text-center', n ? 'font-semibold text-pink-700' : 'text-muted')}>{n ?? '–'}</td>
                    ))}
                    <td />
                  </tr>
                </tbody>
              </table>
            </div>
            {!data.record_present && <p className="mt-3 text-sm font-medium text-red-700">No Avlokan record was submitted for {data.month}.</p>}
          </Card>

          <Card title="Flags on this card" action={<span className="text-xs text-muted">new this month · resolved this month are highlighted</span>}>
            {data.flags.length === 0 ? <p className="text-sm text-muted">No flags as of {data.month}.</p> : (
              <div className="space-y-2.5">
                {data.flags.map((f) => {
                  const st = STATE[f.state ?? 'active']
                  const Icon = st.icon
                  const isNew = newKeys.has(key(f)), isResolved = resolvedKeys.has(key(f))
                  return (
                    <div key={key(f)} className={clsx('flex items-start gap-3 rounded-xl border p-3.5', isNew ? 'border-red-200 bg-red-50/40' : isResolved ? 'border-green-200 bg-green-50/40' : 'border-line bg-white')}>
                      <Icon className={clsx('mt-0.5 size-5 shrink-0', f.state === 'active' ? 'text-red-600' : 'text-green-600')} />
                      <div className="min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2">
                          <FlagChip type={f.type} />
                          <span className={clsx('pill', st.cls)}>{st.label}</span>
                          {isNew && <span className="pill bg-red-600 text-white">New in {data.month}</span>}
                          {isResolved && <span className="pill bg-green-600 text-white">Resolved in {data.month}</span>}
                        </div>
                        <p className="mt-1.5 text-sm">{f.rule}</p>
                      </div>
                    </div>
                  )
                })}
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  )
}
