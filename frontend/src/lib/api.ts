// Thin client for the Avlokan Setu API. Vite proxies /api -> http://127.0.0.1:8000 (see vite.config.ts).
import { useCallback, useEffect, useState } from 'react'

export const MONTHS = ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'] as const
export type Month = (typeof MONTHS)[number]

export const DIMENSIONS = [
  'academics_pct', 'class_attendance_pct', 'yoga_days', 'earn_learn_hrs', 'volunteering_count', 'duty_completion_pct',
] as const
export type Dimension = (typeof DIMENSIONS)[number]

export type FlagType =
  | 'repeated_decline' | 'sudden_change' | 'missing_participation' | 'conduct_concern' | 'improved_after_intervention'

export interface StudentInfo { id: string; alias: string; hostel: string; gender?: string; year: string; course?: string }
export interface StudentRow extends StudentInfo { open_flags: number }

export interface Flag {
  id?: number; type: FlagType; dimension: string; months: string[]; values: (number | null)[]; rule: string
  status?: 'open' | 'dismissed'; dismiss_reason?: string | null; state?: 'active' | 'resolved' | 'positive'
}
export interface QueueFlag extends Flag { student: StudentInfo; student_open_flags: number }

export interface Target {
  flag_id: number; flag_type: FlagType; dimension: string; label: string; month: string; clear_if: string
  goal: number | null; actual: number | null; status: 'met' | 'not met' | 'pending'; text: string
}

export interface Journey {
  student: StudentInfo; months: string[]; series: Record<Dimension, (number | null)[]>; missing_months: string[]
  conduct: { incidents: (number | null)[]; notes: (string | null)[] }
  flags: Flag[]; interventions: { month: string; type: string; note: string; by: string }[]
  notes: { month: string; text_mr: string; text_en: string; source: string }[]
  selfchecks: { month: string; yoga_self: number; studies_self: number; hard_thing_mr: string; hard_thing_en: string; themes: string[] }[]
  targets: Target[]
}

export interface Lookalikes {
  key_dimension: Dimension; key_label: string; compared_months: string[]; outcome_months: string[]
  student_key_series: (number | null)[]; summary: string; note: string
  matches: { student: StudentInfo; distance: number; matched_on: string[]; outcome: string; key_series: (number | null)[]; interventions: { month: string; type: string }[] }[]
  what_helped: Record<string, { n: number; recovered: number }>
}

export interface GapArea {
  area: 'yoga' | 'studies'; self_rating: number; self_label: string; record_value: number | null
  record_level: number | null; record_label?: string; gap: number | null; starter: string | null
}
export interface Gap {
  selfchecks: { month: string; areas: GapArea[]; student_words: { mr: string; en: string; themes: string[] }; has_gap: boolean }[]
  note: string
}

export type Suggestion = 'continue' | 'continue_with_support_plan' | 'discuss_at_interview'
export type Decision = 'continue' | 'continue_with_conditions' | 'not_continue'
export interface MentorDecision {
  id: number; decision: Decision; conditions: string; report: string; decided_by: string; decided_at: string
  suggestion_shown: Suggestion; differs_from_suggestion: boolean
}
export interface Review {
  student_id: string; cycle: string; suggestion: Suggestion; suggestion_label: string; because: string[]; rule: string
  advisory_note: string; decision: MentorDecision | null
  criteria: { criterion: string; status: 'OK' | 'Watch' | 'Concern'; evidence: string }[]
}
export interface ReviewQueueRow {
  student: StudentInfo; suggestion: Suggestion; suggestion_label: string; criteria: Record<string, 'OK' | 'Watch' | 'Concern'>
  decision: Decision | null
}

export interface GradeCard {
  month: string; months_covered: string[]; record_present: boolean; summary: string
  table: Record<Dimension, (number | null)[]>; conduct: { incidents: (number | null)[]; notes: (string | null)[] }
  this_month: Record<Dimension, { value: number | null; change: number | null }>
  flags: Flag[]; changes: { new: Flag[]; still_active: Flag[]; resolved_this_month: Flag[] }
}

export interface Trends {
  averages: ({ month: string; records: number; conduct_incidents: number } & Partial<Record<Dimension, number>>)[]
  flags_raised: ({ month: string } & Partial<Record<FlagType, number>>)[]
}

export interface Effects {
  headline: string; method: string; recovered_means: string
  interventions: { type: string; n_treated: number; n_controls: number; treated_change_pts: number; control_change_pts: number | null; effect_pts: number | null; treated_recovered_pct: number; control_recovered_pct: number | null; dimensions: Record<string, number> }[]
}
export interface Fairness {
  overall_flagged_pct: number; summary: string; note: string; highlights: string[]
  attributes: Record<string, { value: string; n: number; flagged: number; rate_pct: number; ratio_to_overall: number | null; too_small: boolean; highlight: boolean }[]>
}

export interface AskResult {
  answer: string; guardrail?: boolean; tools_used?: string[]
  sentences: { text: string; refs: string[]; ok: boolean; reasons: string[] }[]
  receipts: { ref: string; parts: string[] }[]; unverified: unknown[]
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.status = status }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`/api${path}`, init)
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    } catch { /* not JSON */ }
    throw new ApiError(res.status, detail)
  }
  return res.json() as Promise<T>
}

export const api = {
  get: <T,>(path: string) => request<T>(path),
  post: <T,>(path: string, body?: unknown) =>
    request<T>(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body) }),
  upload: <T,>(path: string, form: FormData) => request<T>(path, { method: 'POST', body: form }),
}

/** GET with loading / error state and a reload() for after mutations. Pass null to skip. */
export function useApi<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<ApiError | Error | null>(null)
  const [loading, setLoading] = useState(Boolean(path))
  const [tick, setTick] = useState(0)
  const reload = useCallback(() => setTick((t) => t + 1), [])

  useEffect(() => {
    if (!path) return
    let alive = true
    setLoading(true)
    setError(null)
    api.get<T>(path)
      .then((d) => { if (alive) setData(d) })
      .catch((e) => { if (alive) setError(e) })
      .finally(() => { if (alive) setLoading(false) })
    return () => { alive = false }
  }, [path, tick])

  return { data, error, loading, reload }
}
