import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, ErrorBox, Loading, PageHeader } from '../components/ui'
import { useApi, type Effects, type Fairness } from '../lib/api'
import { pretty } from '../lib/ui'

interface EvalResp {
  report: { per_type: Record<string, { precision: number | null; recall: number | null; tp: number; fp: number; fn: number }>; calm_students: number; calm_students_with_any_flag: number } | null
  proof_md: string | null
}

export default function Insights() {
  const eff = useApi<Effects>('/insights/effects')
  const fair = useApi<Fairness>('/insights/fairness')
  const ev = useApi<EvalResp>('/insights/eval')
  if (eff.error) return <ErrorBox error={eff.error} />
  if (!eff.data || !fair.data || !ev.data) return <Loading />

  const chart = eff.data.interventions.map((r) => ({
    type: pretty(r.type), 'Helped students': r.treated_change_pts, 'Similar, no help': r.control_change_pts, n: r.n_treated,
  }))
  const proofLines = ev.data.proof_md?.split('\n').filter((l) => l.startsWith('| ') && !l.startsWith('| Flag') && !l.startsWith('| Seed') && !/^\| \d/.test(l)) ?? []

  return (
    <div>
      <PageHeader title="Insights" subtitle="What works at VSS, whether the system treats groups fairly, and how accurate the flags are." />
      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="Intervention effect ledger" className="xl:col-span-2">
          <p className="mb-3 text-sm font-medium">{eff.data.headline}</p>
          <div className="h-72">
            <ResponsiveContainer>
              <BarChart data={chart} margin={{ left: -16, right: 8, top: 8 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e6eaf1" vertical={false} />
                <XAxis dataKey="type" tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} axisLine={false} tickLine={false} unit=" pts" />
                <Tooltip cursor={{ fill: '#f1f5f9' }} contentStyle={{ borderRadius: 12 }} />
                <Legend iconType="circle" wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="Helped students" fill="#1d4ed8" radius={[6, 6, 0, 0]} />
                <Bar dataKey="Similar, no help" fill="#cbd5e1" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 grid gap-2 text-xs sm:grid-cols-2">
            {eff.data.interventions.map((r) => (
              <p key={r.type} className="rounded-lg bg-slate-50 p-2"><b>{pretty(r.type)}</b>: {r.treated_recovered_pct}% recovered vs {r.control_recovered_pct}% of similar students (n={r.n_treated})</p>
            ))}
          </div>
          <p className="mt-3 text-xs text-muted">{eff.data.method} On this prototype the data is simulated, so this shows the method VSS would use on its own records, not a finding.</p>
        </Card>

        <Card title="Flag accuracy (proof)">
          {ev.data.report && (
            <table className="w-full text-sm">
              <thead><tr className="text-left text-xs text-muted"><th className="py-1">Flag</th><th>Precision</th><th>Recall</th></tr></thead>
              <tbody>{Object.entries(ev.data.report.per_type).map(([t, m]) => (
                <tr key={t} className="border-t border-line"><td className="py-2">{pretty(t)}</td><td>{m.precision ?? '–'}</td><td>{m.recall ?? '–'}</td></tr>
              ))}</tbody>
            </table>
          )}
          {proofLines.length > 0 && (
            <div className="mt-4 rounded-xl bg-brand-50 p-3 text-xs text-brand-900">
              <p className="mb-1 font-semibold">Across 4 test cohorts</p>
              {proofLines.map((l) => { const [, f, p, r] = l.split('|').map((x) => x.trim()); return <p key={l}>{f}: precision {p}, recall {r}</p> })}
            </div>
          )}
          <p className="mt-3 text-xs text-muted">Synthetic data with planted patterns: this shows the rules work as designed, not real-world accuracy.</p>
        </Card>

        <Card title="Fairness audit" className="xl:col-span-3">
          <p className="mb-4 text-sm">{fair.data.summary}</p>
          <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
            {Object.entries(fair.data.attributes).map(([attr, rows]) => (
              <div key={attr}>
                <p className="label">{attr}</p>
                <div className="space-y-2">{rows.map((r) => (
                  <div key={r.value} className="text-sm">
                    <div className="flex justify-between"><span>{r.value}{r.too_small && <span className="text-xs text-muted"> (small)</span>}</span><span className={r.highlight ? 'font-semibold text-red-700' : 'text-muted'}>{r.rate_pct}% · {r.flagged}/{r.n}</span></div>
                    <div className="mt-1 h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full" style={{ width: `${r.rate_pct}%`, background: r.highlight ? '#c63b3b' : '#1d4ed8' }} /></div>
                  </div>
                ))}</div>
              </div>
            ))}
          </div>
          <p className="mt-4 text-xs text-muted">{fair.data.note} Overall: {fair.data.overall_flagged_pct}% of students have an open concern.</p>
        </Card>
      </div>
    </div>
  )
}
