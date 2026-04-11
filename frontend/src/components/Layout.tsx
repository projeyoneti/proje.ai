import { NavLink, useNavigate, useParams } from 'react-router-dom'
import {
  LayoutDashboard, FolderOpen, Upload, CheckSquare,
  Table2, FileText, Download, Settings, LogOut, Bot
} from 'lucide-react'

const mainNav = [
  { to: '/projects', icon: FolderOpen, label: 'Projeler' },
  { to: '/settings', icon: Settings, label: 'Ayarlar' },
]

export default function Layout({ children }: { children: React.ReactNode }) {
  const navigate = useNavigate()
  const params = useParams()
  const projectId = params.id || params['*']?.split('/')[1]

  const user = JSON.parse(localStorage.getItem('user') || '{}')

  const handleLogout = () => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    navigate('/login')
  }

  // Proje alt menüsü
  const projectNav = projectId ? [
    { to: `/projects/${projectId}`, icon: LayoutDashboard, label: 'Özet', end: true },
    { to: `/projects/${projectId}/upload`, icon: Upload, label: 'Belge Yükle' },
    { to: `/projects/${projectId}/review`, icon: CheckSquare, label: 'Doğrulama' },
    { to: `/projects/${projectId}/data`, icon: Table2, label: 'Veri Görünümü' },
    { to: `/projects/${projectId}/templates`, icon: FileText, label: 'Formlar' },
    { to: `/projects/${projectId}/export`, icon: Download, label: 'Dışa Aktar' },
  ] : []

  return (
    <div className="app-layout">
      <aside className="sidebar">
        <div className="sidebar-logo">
          <div className="logo-icon">
            <Bot size={22} color="white" />
          </div>
          <h1 className="brand-title">
            Proje Yönetimi <span className="brand-ai">AI</span>
          </h1>
        </div>

        <nav className="sidebar-nav">
          {mainNav.map(item => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
            >
              <item.icon size={20} />
              {item.label}
            </NavLink>
          ))}

          {projectNav.length > 0 && (
            <>
              <div style={{
                padding: '16px 16px 8px',
                fontSize: '0.7rem',
                fontWeight: 700,
                textTransform: 'uppercase',
                letterSpacing: '1px',
                color: 'var(--text-muted)',
              }}>
                Proje
              </div>
              {projectNav.map(item => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) => `nav-item ${isActive ? 'active' : ''}`}
                >
                  <item.icon size={20} />
                  {item.label}
                </NavLink>
              ))}
            </>
          )}
        </nav>

        <div className="sidebar-footer">
          <div style={{ padding: '8px 16px', fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
            {user.full_name || 'Kullanıcı'}
          </div>
          <button className="nav-item" onClick={handleLogout}>
            <LogOut size={20} />
            Çıkış Yap
          </button>
        </div>
      </aside>

      <main className="main-content">
        {children}
      </main>
    </div>
  )
}
