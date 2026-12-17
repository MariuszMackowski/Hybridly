import { Navigate, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import ExercisesPage from './features/exercises/ExercisesPage'
import HistoryPage from './features/history/HistoryPage'
import WorkoutDetailPage from './features/history/WorkoutDetailPage'
import LoggerPage from './features/logger/LoggerPage'
import PlanPage from './features/plan/PlanPage'
import RecordsPage from './features/records/RecordsPage'
import RoutinesPage from './features/plan/RoutinesPage'
import RecoveryPage from './features/recovery/RecoveryPage'
import RunDetailPage from './features/runs/RunDetailPage'
import SettingsPage from './features/settings/SettingsPage'
import TemplateEditor from './features/templates/TemplateEditor'
import TemplatesPage from './features/templates/TemplatesPage'
import WeekPage from './features/templates/WeekPage'
import TodayPage from './features/today/TodayPage'
import ExerciseProgressPage from './features/progress/ExerciseProgressPage'

const TABS = [
  { to: '/', label: 'Today' },
  { to: '/history', label: 'History' },
  { to: '/plan', label: 'Plan' },
  { to: '/records', label: 'Records' },
  { to: '/settings', label: 'Settings' },
]

/** Pages reached from Settings keep the Settings tab highlighted. */
const SETTINGS_PATHS = ['/settings', '/exercises', '/templates', '/week', '/routines']

/** Bottom navigation; hidden while logging or editing a workout. */
function TabBar() {
  const { pathname } = useLocation()
  if (pathname.startsWith('/log') || pathname.endsWith('/edit')) return null
  return (
    <nav className="tabbar">
      {TABS.map((tab) => (
        <NavLink
          key={tab.to}
          to={tab.to}
          end={tab.to === '/'}
          className={({ isActive }) =>
            isActive || (tab.to === '/settings' && SETTINGS_PATHS.some((p) => pathname.startsWith(p))) ? 'active' : ''
          }
        >
          {tab.label}
        </NavLink>
      ))}
    </nav>
  )
}

export default function App() {
  return (
    <>
      <Routes>
        <Route path="/" element={<TodayPage />} />
        <Route path="/log" element={<LoggerPage key="log" />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="/history/:id" element={<WorkoutDetailPage />} />
        <Route path="/history/:id/edit" element={<LoggerPage key="edit" />} />
        <Route path="/runs" element={<Navigate to="/history" replace />} />
        <Route path="/runs/:id" element={<RunDetailPage />} />
        <Route path="/plan" element={<PlanPage />} />
        <Route path="/routines" element={<RoutinesPage />} />
        <Route path="/recovery" element={<RecoveryPage />} />
        <Route path="/records" element={<RecordsPage />} />
        <Route path="/exercises" element={<ExercisesPage />} />
        <Route path="/exercises/:id/progress" element={<ExerciseProgressPage />} />
        <Route path="/templates" element={<TemplatesPage />} />
        <Route path="/templates/:id" element={<TemplateEditor />} />
        <Route path="/week" element={<WeekPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Routes>
      <TabBar />
    </>
  )
}
