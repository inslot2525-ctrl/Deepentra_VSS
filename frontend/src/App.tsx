import { Navigate, Route, Routes } from 'react-router-dom'
import AppShell from './components/AppShell'
import AskPage from './pages/Ask'
import Capture from './pages/Capture'
import Dashboard from './pages/Dashboard'
import Insights from './pages/Insights'
import Landing from './pages/Landing'
import Reviews from './pages/Reviews'
import SelfCheck from './pages/SelfCheck'
import StudentDetail from './pages/StudentDetail'
import Students from './pages/Students'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/app" element={<AppShell />}>
        <Route index element={<Dashboard />} />
        <Route path="students" element={<Students />} />
        <Route path="students/:id" element={<StudentDetail />} />
        <Route path="reviews" element={<Reviews />} />
        <Route path="capture" element={<Capture />} />
        <Route path="self-check" element={<SelfCheck />} />
        <Route path="ask" element={<AskPage />} />
        <Route path="insights" element={<Insights />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
