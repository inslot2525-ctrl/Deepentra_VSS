import clsx from 'clsx'
import {
  BarChart3, Bell, Camera, ClipboardCheck, HelpCircle, Home, LayoutDashboard, MessageSquareText, PanelLeft, Search,
  Smile, Users,
} from 'lucide-react'
import { useMemo, useState } from 'react'
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useApi, type ReviewQueueRow, type StudentRow } from '../lib/api'
import { Avatar, Logo } from './ui'

const NAV = [
  { to: '/app', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/app/students', label: 'Students', icon: Users },
  { to: '/app/reviews', label: 'Six-month reviews', icon: ClipboardCheck },
  { to: '/app/capture', label: 'Register Lens', icon: Camera },
  { to: '/app/self-check', label: 'Student self-check', icon: Smile },
  { to: '/app/ask', label: 'Ask Avlokan', icon: MessageSquareText },
  { to: '/app/insights', label: 'Insights', icon: BarChart3 },
]

export default function AppShell() {
  const [collapsed, setCollapsed] = useState(false)
  return (
    <div className="flex min-h-full">
      <aside className={clsx('no-print hidden shrink-0 border-r border-line bg-white transition-all md:block', collapsed ? 'w-[76px]' : 'w-64')}>
        <div className="sticky top-0 flex h-screen flex-col">
        <div className="flex h-[72px] items-center justify-between border-b border-line px-4">
          <Link to="/" className={clsx(collapsed && 'mx-auto')}><Logo iconOnly={collapsed} /></Link>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to} to={to} end={end} title={label}
              className={({ isActive }) => clsx(
                'flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium transition',
                isActive ? 'bg-brand-50 text-brand-700' : 'text-slate-700 hover:bg-slate-50',
                collapsed && 'justify-center px-0',
              )}
            >
              <Icon className="size-5 shrink-0" />
              {!collapsed && label}
            </NavLink>
          ))}
        </nav>
        <div className="space-y-1 border-t border-line p-3">
          <Link to="/" className={clsx('flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium text-slate-700 hover:bg-slate-50', collapsed && 'justify-center px-0')}>
            <Home className="size-5" />{!collapsed && 'About Avlokan Setu'}
          </Link>
          <a href={import.meta.env.DEV ? 'http://localhost:8000/docs' : '/api/docs'} target="_blank" rel="noreferrer" className={clsx('flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium text-slate-700 hover:bg-slate-50', collapsed && 'justify-center px-0')}>
            <HelpCircle className="size-5" />{!collapsed && 'API docs'}
          </a>
        </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar onToggle={() => setCollapsed((c) => !c)} />
        <main className="mx-auto w-full max-w-[1400px] flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
        <footer className="no-print px-8 pb-6 text-xs text-muted">
          Dummy data only · Advisory, never a decision: the mentor decides · Built for Vidyarthi Sahayyak Samiti, Pune
        </footer>
      </div>
    </div>
  )
}

function Topbar({ onToggle }: { onToggle: () => void }) {
  const navigate = useNavigate()
  const { data: students } = useApi<StudentRow[]>('/students')
  const { data: reviews } = useApi<ReviewQueueRow[]>('/reviews')
  const [q, setQ] = useState('')
  const [open, setOpen] = useState(false)
  const matches = useMemo(() => {
    const s = q.trim().toLowerCase()
    if (!s || !students) return []
    return students.filter((x) => x.id.toLowerCase().includes(s) || x.alias.toLowerCase().includes(s)).slice(0, 6)
  }, [q, students])
  const pending = reviews?.filter((r) => !r.decision && r.suggestion === 'discuss_at_interview').length ?? 0

  return (
    <header className="no-print sticky top-0 z-20 flex h-[72px] items-center gap-4 border-b border-line bg-white/90 px-4 backdrop-blur sm:px-6">
      <button onClick={onToggle} className="hidden rounded-lg p-2 text-slate-600 hover:bg-slate-100 md:block" aria-label="Toggle sidebar">
        <PanelLeft className="size-5" />
      </button>
      <div className="md:hidden"><Logo /></div>
      <div className="relative w-full max-w-md">
        <Search className="pointer-events-none absolute left-4 top-1/2 size-4 -translate-y-1/2 text-muted" />
        <input
          value={q} onChange={(e) => { setQ(e.target.value); setOpen(true) }} onBlur={() => setTimeout(() => setOpen(false), 150)}
          placeholder="Search students by name or ID…"
          className="w-full rounded-full border border-line bg-slate-50 py-2.5 pl-11 pr-4 text-sm outline-none focus:border-brand-500 focus:bg-white focus:ring-2 focus:ring-brand-100"
        />
        {open && matches.length > 0 && (
          <div className="absolute left-0 right-0 top-12 overflow-hidden rounded-2xl border border-line bg-white shadow-card">
            {matches.map((m) => (
              <button key={m.id} onMouseDown={() => { navigate(`/app/students/${m.id}`); setQ(''); setOpen(false) }}
                className="flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm hover:bg-slate-50">
                <span className="w-12 font-mono text-xs text-muted">{m.id}</span>
                <span className="flex-1 font-medium">{m.alias}</span>
                {m.open_flags > 0 && <span className="pill bg-red-50 text-red-700">{m.open_flags} flags</span>}
              </button>
            ))}
          </div>
        )}
      </div>
      <div className="ml-auto flex items-center gap-3">
        <button onClick={() => navigate('/app/reviews')} className="relative grid size-10 place-items-center rounded-full border border-line bg-white hover:bg-slate-50" title="Reviews to discuss at interview">
          <Bell className="size-5 text-slate-700" />
          {pending > 0 && <span className="absolute -right-1 -top-1 grid min-w-5 place-items-center rounded-full bg-brand-700 px-1 text-[11px] font-bold text-white">{pending}</span>}
        </button>
        <div className="flex items-center gap-2">
          <Avatar text="MA" className="size-10 text-sm" />
          <div className="hidden leading-tight sm:block">
            <p className="text-sm font-semibold">Mentor A</p>
            <p className="text-xs text-muted">Hostel H2 · Pune</p>
          </div>
        </div>
      </div>
    </header>
  )
}
