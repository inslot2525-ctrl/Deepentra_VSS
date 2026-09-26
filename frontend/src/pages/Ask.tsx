import { ShieldCheck } from 'lucide-react'
import AskAvlokan from '../components/AskAvlokan'
import { Card, PageHeader } from '../components/ui'

export default function AskPage() {
  return (
    <div>
      <PageHeader title="Ask Avlokan" subtitle="Questions in Marathi or English about your students. The assistant can only read the records, and every claim links to the record it came from." />
      <div className="grid gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2"><AskAvlokan /></Card>
        <Card title={<span className="flex items-center gap-2"><ShieldCheck className="size-5 text-green-600" /> Why you can trust the answers</span>}>
          <ul className="space-y-3 text-sm text-slate-700">
            <li><b>Read-only tools.</b> The assistant looks up students, trajectories, flags and intervention effects. It can't change anything or run free queries.</li>
            <li><b>Receipts.</b> Each claim carries a chip like <span className="pill bg-brand-50 font-mono text-[11px] text-brand-700">S012 · Oct · Yoga days 4</span>. Click it to open the record.</li>
            <li><b>Number check.</b> Every number in the answer is compared with the register. Anything that doesn't match is shown in red with a warning.</li>
            <li><b>No verdicts.</b> It never ranks students by a score or recommends whether someone stays. That's the mentor's decision.</li>
          </ul>
        </Card>
      </div>
    </div>
  )
}
