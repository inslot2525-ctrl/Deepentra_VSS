import type { Decision, Dimension, FlagType, Suggestion } from './api'

export const DIM_LABEL: Record<Dimension, string> = {
  academics_pct: 'Academics %',
  class_attendance_pct: 'Class attendance %',
  yoga_days: 'Yoga days',
  earn_learn_hrs: 'Earn & Learn hours',
  volunteering_count: 'Volunteering',
  duty_completion_pct: 'Hostel duty %',
}
export const DIM_MAX: Record<Dimension, number> = {
  academics_pct: 100, class_attendance_pct: 100, yoga_days: 30, earn_learn_hrs: 40, volunteering_count: 8, duty_completion_pct: 100,
}

export const FLAG_META: Record<FlagType, { label: string; color: string; bg: string }> = {
  repeated_decline: { label: 'Repeated decline', color: '#c63b3b', bg: '#fdecec' },
  sudden_change: { label: 'Sudden drop', color: '#e07a10', bg: '#fff1e0' },
  missing_participation: { label: 'Missing participation', color: '#6b4bc8', bg: '#f0ebff' },
  conduct_concern: { label: 'Conduct concern', color: '#b4235f', bg: '#fde8f1' },
  improved_after_intervention: { label: 'Improved after help', color: '#1e8e4e', bg: '#e6f6ec' },
}

export const SUGGESTION_META: Record<Suggestion, { label: string; color: string; bg: string }> = {
  continue: { label: 'Continue', color: '#1e8e4e', bg: '#e6f6ec' },
  continue_with_support_plan: { label: 'Continue with support plan', color: '#1d4ed8', bg: '#eef4ff' },
  discuss_at_interview: { label: 'Discuss at interview', color: '#b45309', bg: '#fff4e0' },
}

export const DECISION_LABEL: Record<Decision, string> = {
  continue: 'Continue',
  continue_with_conditions: 'Continue with conditions',
  not_continue: 'Not continue',
}

export const STATUS_META = {
  OK: { color: '#1e8e4e', bg: '#e6f6ec' },
  Watch: { color: '#b45309', bg: '#fff4e0' },
  Concern: { color: '#c63b3b', bg: '#fdecec' },
} as const

export const INTERVENTION_TYPES = ['yoga_buddy', 'mentor_call', 'study_group', 'parent_call', 'other'] as const
export const pretty = (s: string) => s.replace(/_/g, ' ').replace(/^\w/, (c) => c.toUpperCase())
export const fmt = (v: number | null | undefined, digits = 0) =>
  v === null || v === undefined ? '–' : Number.isInteger(v) ? String(v) : v.toFixed(digits)
export const initials = (alias: string) =>
  alias.replace(/\(DUMMY\)/, '').trim().split(/\s+/).map((p) => p[0]).join('').slice(0, 2).toUpperCase()
export const firstName = (alias: string) => alias.split(' ')[0]
