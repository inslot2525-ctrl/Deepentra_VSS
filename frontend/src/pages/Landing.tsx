import { ArrowRight, BellRing, Camera, ClipboardCheck, FileWarning, Gauge, MessagesSquare, ShieldCheck, TriangleAlert, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Logo } from '../components/ui'

const PROBLEMS = [
  { icon: FileWarning, title: 'Paper registers', text: 'Monthly Avlokan lives on paper. Comparing six months for every student at review time takes hours.' },
  { icon: BellRing, title: 'Warnings come late', text: 'A slow slide in yoga or academics is noticed at the six-month interview, when it has already become a crisis.' },
  { icon: Gauge, title: 'Scores that judge', text: 'Typical tools give a student a risk score. It explains nothing, and the student never gets a voice.' },
]
const STEPS = [
  { icon: Camera, title: 'Capture', text: 'Snap the register (Marathi handwriting is read by AI), or speak a Marathi voice note.' },
  { icon: TriangleAlert, title: 'Flag with evidence', text: 'Declines, sudden drops, missing participation and conduct, each with its months and values.' },
  { icon: Users, title: 'Learn from the past', text: 'Similar past students, what happened next, and which interventions actually helped.' },
  { icon: ClipboardCheck, title: 'Six-month review', text: 'Evidence against VSS criteria and an advisory suggestion. The mentor decides and writes the report.' },
]

export default function Landing() {
  return (
    <div className="min-h-full bg-white">
      <section className="relative overflow-hidden bg-gradient-to-b from-brand-700 via-brand-600 to-brand-200 pb-24">
        <div className="pointer-events-none absolute -left-40 top-20 size-[520px] rounded-full bg-white/10 blur-3xl" />
        <div className="pointer-events-none absolute -right-40 top-60 size-[420px] rounded-full bg-sky-300/30 blur-3xl" />
        <div className="relative mx-auto max-w-6xl px-4 pt-6">
          <nav className="flex items-center justify-between rounded-full bg-white px-4 py-3 shadow-lg shadow-brand-900/10 sm:px-6">
            <Logo />
            <div className="hidden items-center gap-7 text-sm font-medium text-slate-700 md:flex">
              <a href="#problem" className="hover:text-brand-700">Problem</a>
              <a href="#how" className="hover:text-brand-700">How it works</a>
              <a href="#trust" className="hover:text-brand-700">Guardrails</a>
            </div>
            <Link to="/app" className="btn-primary">Open dashboard <ArrowRight className="size-4" /></Link>
          </nav>

          <div className="mx-auto mt-16 max-w-4xl text-center text-white sm:mt-20">
            <span className="inline-flex items-center gap-2 rounded-full bg-white/15 px-4 py-1.5 text-sm font-medium ring-1 ring-white/25 backdrop-blur">
              Built for Vidyarthi Sahayyak Samiti, Pune · 1,377 students · 10 hostels
            </span>
            <h1 className="mt-6 text-4xl font-bold leading-[1.08] tracking-tight sm:text-6xl">
              From report card<br />to support conversation
            </h1>
            <p className="mx-auto mt-5 max-w-2xl text-lg text-blue-50">
              Avlokan Setu turns paper registers and Marathi voices into evidence-backed early warnings, so mentors help students before a slide becomes a drop-out.
            </p>
            <div className="mt-8 flex flex-wrap justify-center gap-3">
              <Link to="/app" className="btn bg-white px-6 py-3 text-base text-brand-700 shadow-lg hover:bg-brand-50">Open dashboard <ArrowRight className="size-4" /></Link>
              <Link to="/app/students/S012" className="btn border border-white/40 px-6 py-3 text-base text-white hover:bg-white/10">See Rahul's journey</Link>
            </div>
          </div>

          <div className="mx-auto mt-14 grid max-w-5xl gap-4 sm:grid-cols-3">
            {[['No scores', 'every flag shows its evidence'], ['Mentor decides', 'the system only advises'], ['Marathi-first', 'photos and voice, not forms']].map(([a, b]) => (
              <div key={a} className="rounded-2xl bg-white/90 p-5 text-center shadow-xl shadow-brand-900/10 backdrop-blur">
                <p className="text-lg font-bold text-brand-700">{a}</p><p className="text-sm text-slate-600">{b}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="problem" className="mx-auto max-w-6xl px-4 py-20 text-center">
        <span className="inline-flex items-center gap-2 rounded-full border border-line px-3 py-1 text-sm font-medium"><TriangleAlert className="size-4 text-brand-700" /> Problems</span>
        <h2 className="mt-4 text-3xl font-bold tracking-tight sm:text-5xl">What holds mentors back</h2>
        <p className="mx-auto mt-3 max-w-2xl text-muted">Every semester, mentors decide whether a student keeps their hostel place, using six months of observations kept on paper.</p>
        <div className="mt-10 grid gap-5 text-left md:grid-cols-3">
          {PROBLEMS.map(({ icon: Icon, title, text }) => (
            <div key={title} className="card p-6">
              <Icon className="size-7 text-brand-700" />
              <h3 className="mt-4 text-lg font-semibold">{title}</h3>
              <p className="mt-2 text-sm text-slate-600">{text}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="bg-canvas py-20">
        <div className="mx-auto max-w-6xl px-4 text-center">
          <span className="inline-flex items-center gap-2 rounded-full border border-line bg-white px-3 py-1 text-sm font-medium"><MessagesSquare className="size-4 text-brand-700" /> How it works</span>
          <h2 className="mt-4 text-3xl font-bold tracking-tight sm:text-5xl">VSS's own review cycle, made visible</h2>
          <div className="mt-10 grid gap-5 text-left md:grid-cols-4">
            {STEPS.map(({ icon: Icon, title, text }, i) => (
              <div key={title} className="card p-6">
                <div className="flex items-center gap-3">
                  <span className="grid size-10 place-items-center rounded-full bg-brand-700 font-bold text-white">{i + 1}</span>
                  <Icon className="size-6 text-brand-700" />
                </div>
                <h3 className="mt-4 text-lg font-semibold">{title}</h3>
                <p className="mt-2 text-sm text-slate-600">{text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="trust" className="mx-auto max-w-6xl px-4 py-20">
        <div className="grid items-center gap-8 rounded-3xl bg-gradient-to-br from-brand-700 to-brand-500 p-8 text-white sm:p-12 md:grid-cols-2">
          <div>
            <ShieldCheck className="size-10" />
            <h2 className="mt-4 text-3xl font-bold tracking-tight">AI you can check</h2>
            <p className="mt-3 text-blue-50">Every AI sentence carries a receipt to the record it came from, and code re-checks every number. The system never scores a student and never suggests expulsion.</p>
          </div>
          <ul className="space-y-3 text-sm">
            {['Evidence flags, not risk scores', 'Advisory review suggestion; the mentor decides and writes the report', "The student's own words, quoted, not interpreted", 'Dummy data only in this prototype'].map((t) => (
              <li key={t} className="flex items-start gap-3 rounded-xl bg-white/10 p-3"><ShieldCheck className="mt-0.5 size-4 shrink-0" />{t}</li>
            ))}
          </ul>
        </div>
        <div className="mt-10 text-center">
          <Link to="/app" className="btn-primary px-6 py-3 text-base">Open the dashboard <ArrowRight className="size-4" /></Link>
          <p className="mt-6 text-xs text-muted">Team FORT · deepEntra BuildFest 2026 · Problem HES-01</p>
        </div>
      </section>
    </div>
  )
}
