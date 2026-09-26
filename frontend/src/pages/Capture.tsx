import clsx from 'clsx'
import { Camera, CheckCircle2, Loader2, Upload } from 'lucide-react'
import { useState } from 'react'
import { Card, ErrorBox, PageHeader } from '../components/ui'
import { api, DIMENSIONS, type Dimension } from '../lib/api'
import { DIM_LABEL } from '../lib/ui'

interface Cell { value: number | null; raw_text: string; confidence: number; amber: boolean; reasons: string[] }
interface LensRow { student_id: string; month: string; cells: Partial<Record<Dimension, Cell>> }
interface LensResult { rows: LensRow[]; unreadable_notes: string[]; stats: { rows: number; cells: number; amber: number } }

export default function Capture() {
  const [preview, setPreview] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<Error | null>(null)
  const [result, setResult] = useState<LensResult | null>(null)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [confirmed, setConfirmed] = useState<Set<string>>(new Set())
  const [saved, setSaved] = useState<{ saved: number; open_flags?: Record<string, number> } | null>(null)

  async function read(file: File) {
    setPreview(URL.createObjectURL(file)); setBusy(true); setErr(null); setResult(null); setSaved(null); setEdits({}); setConfirmed(new Set())
    const form = new FormData()
    form.append('image', file)
    try { setResult(await api.upload<LensResult>('/capture/register', form)) } catch (e) { setErr(e as Error) } finally { setBusy(false) }
  }
  const k = (r: LensRow, d: string) => `${r.student_id}|${r.month}|${d}`
  const amberLeft = result ? result.rows.flatMap((r) => DIMENSIONS.filter((d) => r.cells[d]?.amber && !confirmed.has(k(r, d)))).length : 0

  async function save() {
    if (!result) return
    const rows = result.rows.map((r) => ({
      student_id: r.student_id, month: r.month,
      ...Object.fromEntries(DIMENSIONS.filter((d) => r.cells[d]).map((d) => {
        const e = edits[k(r, d)]
        return [d, e !== undefined ? (e === '' ? null : Number(e)) : r.cells[d]!.value]
      })),
    }))
    setBusy(true)
    try { setSaved(await api.post('/capture/confirm', { rows })) } catch (e) { setErr(e as Error) } finally { setBusy(false) }
  }

  return (
    <div>
      <PageHeader title="Register Lens" subtitle="Photograph the paper Avlokan register. Handwriting (Marathi or English) becomes rows; anything the AI isn't sure about is marked amber for you to confirm." />
      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="1 · Photo of the register">
          <label className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed border-brand-200 bg-brand-50/40 p-8 text-center hover:bg-brand-50">
            {preview ? <img src={preview} alt="Register" className="max-h-72 rounded-xl object-contain" /> : (
              <>
                <span className="grid size-14 place-items-center rounded-full bg-brand-700 text-white"><Camera className="size-6" /></span>
                <span className="text-sm font-semibold">Take a photo or upload</span>
                <span className="text-xs text-muted">JPEG, PNG, HEIC</span>
              </>
            )}
            <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => e.target.files?.[0] && read(e.target.files[0])} />
          </label>
          {busy && <p className="mt-3 flex items-center gap-2 text-sm text-muted"><Loader2 className="size-4 animate-spin" /> Reading the register…</p>}
          {err && <div className="mt-3"><ErrorBox error={err} hint="Register Lens needs the Gemini key (or DEMO_MODE cache) on the backend." /></div>}
        </Card>

        <Card title="2 · Check and confirm" className="xl:col-span-2"
          action={result && <span className={clsx('pill', amberLeft ? 'bg-amber-100 text-amber-800' : 'bg-green-100 text-green-700')}>{amberLeft ? `${amberLeft} cells to confirm` : 'All cells checked'}</span>}>
          {!result ? <p className="text-sm text-muted">The rows read from the photo will appear here. Nothing is saved until you confirm.</p> : (
            <>
              <div className="-mx-5 overflow-x-auto">
                <table className="w-full min-w-[760px] text-sm">
                  <thead><tr className="border-b border-line text-left text-[12px] font-semibold text-slate-600">
                    <th className="px-5 py-2">Student</th><th className="px-2">Month</th>
                    {DIMENSIONS.map((d) => <th key={d} className="px-2">{DIM_LABEL[d]}</th>)}
                  </tr></thead>
                  <tbody>{result.rows.map((r) => (
                    <tr key={`${r.student_id}${r.month}`} className="border-b border-line/70">
                      <td className="px-5 py-2 font-mono">{r.student_id}</td><td className="px-2">{r.month}</td>
                      {DIMENSIONS.map((d) => {
                        const c = r.cells[d]
                        if (!c) return <td key={d} className="px-2 text-muted">–</td>
                        const amber = c.amber && !confirmed.has(k(r, d))
                        return (
                          <td key={d} className="px-1.5 py-1.5">
                            <input
                              title={`Written: "${c.raw_text}" · confidence ${(c.confidence * 100).toFixed(0)}%${c.reasons.length ? ' · ' + c.reasons.join('; ') : ''}`}
                              value={edits[k(r, d)] ?? (c.value ?? '')}
                              onChange={(e) => setEdits({ ...edits, [k(r, d)]: e.target.value })}
                              onFocus={() => setConfirmed(new Set(confirmed).add(k(r, d)))}
                              className={clsx('w-16 rounded-lg border px-2 py-1 text-center tabular-nums outline-none', amber ? 'border-amber-300 bg-amber-50 ring-2 ring-amber-200' : 'border-line')}
                            />
                          </td>
                        )
                      })}
                    </tr>
                  ))}</tbody>
                </table>
              </div>
              {result.unreadable_notes.length > 0 && <p className="mt-3 text-xs text-amber-800">Couldn't read: {result.unreadable_notes.join('; ')}</p>}
              <div className="mt-4 flex items-center gap-3">
                <button onClick={save} disabled={busy || amberLeft > 0} className="btn-primary"><Upload className="size-4" /> Save {result.rows.length} rows</button>
                {amberLeft > 0 && <span className="text-xs text-muted">Click each amber cell to check it against the photo first.</span>}
                {saved && <span className="flex items-center gap-1.5 text-sm font-semibold text-green-700"><CheckCircle2 className="size-4" /> Saved {saved.saved} rows · flags re-checked</span>}
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  )
}
