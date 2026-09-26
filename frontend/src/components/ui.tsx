import clsx from 'clsx'
import { AlertTriangle, Loader2 } from 'lucide-react'
import type { ReactNode } from 'react'
import { Line, LineChart, ResponsiveContainer, YAxis } from 'recharts'
import type { FlagType, Suggestion } from '../lib/api'
import { FLAG_META, STATUS_META, SUGGESTION_META } from '../lib/ui'

export function Logo({ light = false, size = 'md', iconOnly = false }: { light?: boolean; size?: 'md' | 'lg'; iconOnly?: boolean }) {
  const big = size === 'lg'
  return (
    <div className="flex items-center gap-2.5">
      <span className={clsx('grid place-items-center rounded-full bg-brand-700 text-white shadow-sm ring-4 ring-brand-100/60', big ? 'size-11' : 'size-9')}>
        <svg viewBox="0 0 32 32" className={big ? 'size-6' : 'size-5'} aria-hidden>
          <path d="M6 20c3.5-7 16.5-7 20 0" stroke="currentColor" strokeWidth="3" fill="none" strokeLinecap="round" />
          <circle cx="16" cy="11.5" r="3" fill="currentColor" />
        </svg>
      </span>
      {!iconOnly && <span className={clsx('font-bold tracking-tight', big ? 'text-xl' : 'text-lg', light ? 'text-white' : 'text-ink')}>
        Avlokan <span className={light ? 'text-brand-100' : 'text-brand-700'}>Setu</span>
      </span>}
    </div>
  )
}

export function Card({ title, action, children, className }: { title?: ReactNode; action?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={clsx('card p-5', className)}>
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          {title && <h2 className="h-card">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  )
}

export function FlagChip({ type }: { type: FlagType }) {
  const m = FLAG_META[type]
  return <span className="pill" style={{ color: m.color, background: m.bg }}>{m.label}</span>
}

export function SuggestionPill({ s, large = false }: { s: Suggestion; large?: boolean }) {
  const m = SUGGESTION_META[s]
  return (
    <span className={clsx('pill', large && 'px-3 py-1 text-sm')} style={{ color: m.color, background: m.bg }}>
      {m.label}
    </span>
  )
}

export function StatusPill({ status }: { status: 'OK' | 'Watch' | 'Concern' }) {
  const m = STATUS_META[status]
  return <span className="pill" style={{ color: m.color, background: m.bg }}>{status}</span>
}

export function DeltaPill({ children, tone = 'green' }: { children: ReactNode; tone?: 'green' | 'amber' | 'red' | 'blue' }) {
  const tones = { green: 'bg-green-100 text-green-700', amber: 'bg-amber-100 text-amber-700', red: 'bg-red-100 text-red-700', blue: 'bg-brand-50 text-brand-700' }
  return <span className={clsx('pill', tones[tone])}>{children}</span>
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 py-8 text-sm text-muted">
      <Loader2 className="size-4 animate-spin" /> {label}
    </div>
  )
}

export function ErrorBox({ error, hint }: { error: Error; hint?: string }) {
  return (
    <div className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-800">
      <AlertTriangle className="mt-0.5 size-4 shrink-0" />
      <div>
        <p className="font-semibold">{error.message}</p>
        <p className="mt-1 text-red-700/80">{hint ?? 'Is the backend running? cd backend && uvicorn main:app --reload'}</p>
      </div>
    </div>
  )
}

export function Sparkline({ values, color = '#1d4ed8', height = 36, max }: { values: (number | null)[]; color?: string; height?: number; max?: number }) {
  const data = values.map((v, i) => ({ i, v }))
  return (
    <div style={{ height }} className="w-full">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 4, bottom: 4, left: 2, right: 2 }}>
          <YAxis hide domain={[0, max ?? 'dataMax']} />
          <Line type="monotone" dataKey="v" stroke={color} strokeWidth={2} dot={false} connectNulls isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}

export function Avatar({ text, className }: { text: string; className?: string }) {
  return (
    <span className={clsx('grid shrink-0 place-items-center rounded-full bg-brand-50 font-semibold text-brand-700', className ?? 'size-9 text-sm')}>
      {text}
    </span>
  )
}

export function PageHeader({ title, subtitle, actions }: { title: ReactNode; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="h-title">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}
