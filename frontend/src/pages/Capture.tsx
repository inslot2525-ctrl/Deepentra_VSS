import clsx from 'clsx'
import { Camera, CheckCircle2, FileSpreadsheet, Loader2, Upload } from 'lucide-react'
import { useState } from 'react'
import { Card, ErrorBox, PageHeader } from '../components/ui'
import { api, MONTHS, type Dimension } from '../lib/api'
import { DIM_LABEL } from '../lib/ui'

// Register Lens reads ANY table (backend: ai/register_lens.py). Columns that match the dataset become editable
// cells; the rest are shown as "not in dataset" and never saved. Rows for students not in the dataset are shown
// greyed out and skipped when saving.
type Field = Dimension | 'conduct_incidents' | 'conduct_note'
const FIELD_LABEL: Record<Field, string> = { ...DIM_LABEL, conduct_incidents: 'Conduct incidents', conduct_note: 'Conduct note' }
const TARGET_LABEL: Record<string, string> = { ...FIELD_LABEL, student_id: 'Student ID', student_name: 'Student name', month: 'Month' }

interface Cell { value: number | string | null; raw_text: string; confidence: number; amber: boolean; reasons: string[] }
interface Column { index: number; header: string; maps_to: string; month: string | null; in_dataset: boolean; note: string }
interface LensRow {
  student_id: string | null; student_label: string; student_name_read: string; student_reasons: string[]
  month: string | null; saveable: boolean; source_row: number
  cells: Partial<Record<Field, Cell>>; extra: Record<string, { raw_text: string; confidence: number }>
}
interface LensResult {
  title: string; columns: Column[]; fields_found: Field[]; extra_columns: string[]; rows: LensRow[]; unreadable_notes: string[]
  stats: { table_rows: number; rows: number; cells: number; amber: number; saveable_rows: number; extra_columns: number }
}

export default function Capture() {
  const [preview, setPreview] = useState<string | null>(null)
  const [fileName, setFileName] = useState<string | null>(null)
  const [month, setMonth] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<Error | null>(null)
  const [result, setResult] = useState<LensResult | null>(null)
  const [edits, setEdits] = useState<Record<string, string>>({})
  const [confirmed, setConfirmed] = useState<Set<string>>(new Set())
  const [saved, setSaved] = useState<{ saved: number; open_flags?: number } | null>(null)

  async function read(file: File) {
    // A CSV goes to /capture/csv (no AI; columns mapped by name); a photo goes to /capture/register (Gemini reads it).
    // Both return the same shape, so the confirm grid below is shared.
    const isCsv = /\.(csv|tsv|txt)$/i.test(file.name) || file.type === 'text/csv'
    setPreview(isCsv ? null : URL.createObjectURL(file)); setFileName(isCsv ? file.name : null)
    setBusy(true); setErr(null); setResult(null); setSaved(null); setEdits({}); setConfirmed(new Set())
    const form = new FormData()
    form.append(isCsv ? 'file' : 'image', file)
    form.append('month', month)
    try { setResult(await api.upload<LensResult>(isCsv ? '/capture/csv' : '/capture/register', form)) } catch (e) { setErr(e as Error) } finally { setBusy(false) }
  }
  const k = (i: number, f: string) => `${i}|${f}`
  const confirm = (key: string) => setConfirmed(new Set(confirmed).add(key))
  const fields = result?.fields_found ?? []
  const saveable = result ? result.rows.map((r, i) => [r, i] as const).filter(([r]) => r.saveable) : []
  const toCheck = saveable.flatMap(([r, i]) => [
    ...(r.student_reasons.length && !confirmed.has(k(i, 'student')) ? [k(i, 'student')] : []),
    ...fields.filter((f) => r.cells[f]?.amber && !confirmed.has(k(i, f))).map((f) => k(i, f)),
  ]).length

  async function save() {
    if (!result) return
    const rows = saveable.map(([r, i]) => ({
      student_id: r.student_id, month: r.month,
      ...Object.fromEntries(fields.filter((f) => r.cells[f]).map((f) => {
        const e = edits[k(i, f)]
        const v = e !== undefined ? (e === '' ? null : f === 'conduct_note' ? e : Number(e)) : r.cells[f]!.value
        return [f, v]
      })),
    }))
    setBusy(true)
    try { setSaved(await api.post('/capture/confirm', { rows })) } catch (e) { setErr(e as Error) } finally { setBusy(false) }
  }

  return (
    <div>
      <PageHeader title="Register Lens" subtitle="Photograph any register or table, or upload a CSV. Every column is read; columns that match the Avlokan dataset become rows to confirm, the rest are shown but flagged as not in the dataset. Anything the AI isn't sure about is marked amber." />
      <div className="grid gap-5 xl:grid-cols-3">
        <Card title="1 · Photo or CSV of the register">
          <label className="mb-3 flex items-center gap-2 text-sm">
            <span className="text-muted">Month (if the register doesn't say)</span>
            <select value={month} onChange={(e) => setMonth(e.target.value)} className="rounded-lg border border-line px-2 py-1">
              <option value="">Read from photo</option>
              {MONTHS.map((m) => <option key={m} value={m}>{m}</option>)}
            </select>
          </label>
          <label className="flex cursor-pointer flex-col items-center justify-center gap-3 rounded-2xl border-2 border-dashed border-brand-200 bg-brand-50/40 p-8 text-center hover:bg-brand-50">
            {preview ? <img src={preview} alt="Register" className="max-h-72 rounded-xl object-contain" /> : fileName ? (
              <>
                <span className="grid size-14 place-items-center rounded-full bg-brand-700 text-white"><FileSpreadsheet className="size-6" /></span>
                <span className="text-sm font-semibold">{fileName}</span>
                <span className="text-xs text-muted">CSV read by column names · click to take a photo instead</span>
              </>
            ) : (
              <>
                <span className="grid size-14 place-items-center rounded-full bg-brand-700 text-white"><Camera className="size-6" /></span>
                <span className="text-sm font-semibold">Take a photo or upload</span>
                <span className="text-xs text-muted">Any layout · JPEG, PNG, WEBP, HEIC</span>
              </>
            )}
            <input type="file" accept="image/*" capture="environment" hidden onChange={(e) => e.target.files?.[0] && read(e.target.files[0])} />
          </label>
          <label className="btn mt-3 w-full cursor-pointer justify-center border border-line bg-white text-sm hover:bg-slate-50">
            <FileSpreadsheet className="size-4" /> Or upload a CSV file
            <input type="file" accept=".csv,.tsv,text/csv" hidden onChange={(e) => e.target.files?.[0] && read(e.target.files[0])} />
          </label>
          <p className="mt-1 text-center text-[11px] text-muted">From Excel: File → Save As → CSV UTF-8</p>
          {busy && <p className="mt-3 flex items-center gap-2 text-sm text-muted"><Loader2 className="size-4 animate-spin" /> Reading the table…</p>}
          {err && <div className="mt-3"><ErrorBox error={err} hint="Register Lens needs the Gemini key (or DEMO_MODE cache) on the backend." /></div>}
          {result && (
            <div className="mt-4">
              <p className="mb-2 text-xs font-semibold text-slate-600">Columns found ({result.columns.length})</p>
              <div className="flex flex-wrap gap-1.5">
                {result.columns.map((c) => (
                  <span key={c.index} title={c.note} className={clsx('pill', c.in_dataset ? 'bg-green-100 text-green-800' : 'bg-slate-100 text-slate-600')}>
                    {c.header} → {c.in_dataset ? `${TARGET_LABEL[c.maps_to] ?? c.maps_to}${c.month ? ` (${c.month})` : ''}` : 'not in dataset'}
                  </span>
                ))}
              </div>
            </div>
          )}
        </Card>

        <Card title="2 · Check and confirm" className="xl:col-span-2"
          action={result && <span className={clsx('pill', toCheck ? 'bg-amber-100 text-amber-800' : 'bg-green-100 text-green-700')}>{toCheck ? `${toCheck} cells to confirm` : 'All cells checked'}</span>}>
          {!result ? <p className="text-sm text-muted">The rows read from the photo will appear here. Nothing is saved until you confirm.</p> : (
            <>
              {fields.length === 0 && <p className="mb-3 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">None of this table's columns are in the Avlokan dataset, so there is nothing to save. The table is shown below as read.</p>}
              <div className="-mx-5 overflow-x-auto">
                <table className="w-full text-sm">
                  <thead><tr className="border-b border-line text-left text-[12px] font-semibold text-slate-600">
                    <th className="px-5 py-2">Student</th><th className="px-2">Month</th>
                    {fields.map((f) => <th key={f} className="px-2">{FIELD_LABEL[f]}</th>)}
                    {result.extra_columns.map((h) => (
                      <th key={h} className="px-2 font-normal text-slate-400" title="Read from the photo, but not a field in the Avlokan dataset: shown only, never saved">
                        {h}<span className="ml-1 rounded bg-slate-100 px-1 text-[10px]">not in dataset</span>
                      </th>
                    ))}
                  </tr></thead>
                  <tbody>{result.rows.map((r, i) => {
                    const studentAmber = r.saveable && r.student_reasons.length > 0 && !confirmed.has(k(i, 'student'))
                    return (
                      <tr key={i} className={clsx('border-b border-line/70', !r.saveable && 'bg-slate-50 text-slate-400')}>
                        <td className="px-5 py-2">
                          <button type="button" onClick={() => confirm(k(i, 'student'))} title={r.student_reasons.join('; ')}
                            className={clsx('rounded-lg px-2 py-1 text-left', studentAmber && 'bg-amber-50 ring-2 ring-amber-200')}>
                            <span className="font-mono">{r.student_id ?? '—'}</span>
                            <span className="block text-[11px] text-muted">{r.student_name_read || r.student_label}</span>
                            {!r.saveable && <span className="block text-[11px] text-amber-700">{r.student_reasons.at(-1)}</span>}
                          </button>
                        </td>
                        <td className="px-2">{r.month ?? '?'}</td>
                        {fields.map((f) => {
                          const c = r.cells[f]
                          if (!c) return <td key={f} className="px-2 text-muted">–</td>
                          const amber = r.saveable && c.amber && !confirmed.has(k(i, f))
                          return (
                            <td key={f} className="px-1.5 py-1.5">
                              <input
                                disabled={!r.saveable}
                                title={`Written: "${c.raw_text}" · confidence ${(c.confidence * 100).toFixed(0)}%${c.reasons.length ? ' · ' + c.reasons.join('; ') : ''}`}
                                value={edits[k(i, f)] ?? (c.value ?? '')}
                                onChange={(e) => setEdits({ ...edits, [k(i, f)]: e.target.value })}
                                onFocus={() => confirm(k(i, f))}
                                className={clsx('rounded-lg border px-2 py-1 text-center tabular-nums outline-none', f === 'conduct_note' ? 'w-40' : 'w-16',
                                  amber ? 'border-amber-300 bg-amber-50 ring-2 ring-amber-200' : 'border-line')}
                              />
                            </td>
                          )
                        })}
                        {result.extra_columns.map((h) => <td key={h} className="px-2 text-slate-400">{r.extra[h]?.raw_text ?? ''}</td>)}
                      </tr>
                    )
                  })}</tbody>
                </table>
              </div>
              {result.unreadable_notes.length > 0 && <p className="mt-3 text-xs text-amber-800">Couldn't read: {result.unreadable_notes.join('; ')}</p>}
              <div className="mt-4 flex flex-wrap items-center gap-3">
                <button onClick={save} disabled={busy || toCheck > 0 || saveable.length === 0} className="btn-primary"><Upload className="size-4" /> Save {saveable.length} rows</button>
                {result.rows.length > saveable.length && <span className="text-xs text-muted">{result.rows.length - saveable.length} rows skipped: student or month not in the dataset.</span>}
                {toCheck > 0 && <span className="text-xs text-muted">Click each amber cell (and amber student) to check it against the photo first.</span>}
                {saved && <span className="flex items-center gap-1.5 text-sm font-semibold text-green-700"><CheckCircle2 className="size-4" /> Saved {saved.saved} rows · flags re-checked</span>}
              </div>
            </>
          )}
        </Card>
      </div>
    </div>
  )
}
