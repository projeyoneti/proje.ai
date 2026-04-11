import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Login from './pages/Login'
import Projects from './pages/Projects'
import ProjectDashboard from './pages/ProjectDashboard'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import ExtractionReview from './pages/ExtractionReview'
import DataView from './pages/DataView'
import Templates from './pages/Templates'
import Export from './pages/Export'
import Settings from './pages/Settings'

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const token = localStorage.getItem('token')
  if (!token) return <Navigate to="/login" replace />
  return <>{children}</>
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/*"
        element={
          <PrivateRoute>
            <Layout>
              <Routes>
                <Route path="/" element={<Navigate to="/dashboard" replace />} />
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/projects" element={<Projects />} />
                <Route path="/projects/:id" element={<ProjectDashboard />} />
                <Route path="/projects/:id/upload" element={<Upload />} />
                <Route path="/projects/:id/review" element={<ExtractionReview />} />
                <Route path="/projects/:id/data" element={<DataView />} />
                <Route path="/projects/:id/templates" element={<Templates />} />
                <Route path="/projects/:id/export" element={<Export />} />
                <Route path="/settings" element={<Settings />} />
              </Routes>
            </Layout>
          </PrivateRoute>
        }
      />
    </Routes>
  )
}
