import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { FileText, Folder, CheckCircle, Clock, AlertCircle, Search, TrendingUp } from 'lucide-react'
import api from '../api/client'

interface DashboardData {
  total_projects: number
  total_documents: number
  documents_by_status: Record<string, number>
  pending_documents: number
  error_count: number
  recent_activity: Array<{ action: string; entity_type: string; created_at: string }>
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<{ projects: any[]; documents: any[]; fields: any[] }>({
    projects: [], documents: [], fields: [],
  })
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  useEffect(() => {
    api.get('/analytics/dashboard').then(r => {
      setData(r.data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }, [])

  const handleSearch = async (q: string) => {
    setSearchQuery(q)
    if (q.length < 2) {
      setSearchResults({ projects: [], documents: [], fields: [] })
      return
    }
    try {
      const r = await api.get(`/analytics/search?q=${encodeURIComponent(q)}`)
      setSearchResults(r.data)
    } catch {
      // ignore
    }
  }

  if (loading) return <div className="dashboard-page" style={{ padding: 40 }}>Yükleniyor...</div>
  if (!data) return <div className="dashboard-page" style={{ padding: 40 }}>Veri bulunamadı</div>

  const stats = [
    { label: 'Toplam Proje', value: data.total_projects, icon: Folder, color: 'var(--accent-primary)' },
    { label: 'Toplam Belge', value: data.total_documents, icon: FileText, color: 'var(--info)' },
    { label: 'Onaylanan', value: data.documents_by_status['approved'] || 0, icon: CheckCircle, color: 'var(--success)' },
    { label: 'Bekleyen', value: data.pending_documents, icon: Clock, color: 'var(--warning)' },
    { label: 'Hatalı', value: data.error_count, icon: AlertCircle, color: 'var(--danger)' },
  ]

  return (
    <div className="dashboard-page" style={{ padding: 24, maxWidth: 1200, margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <TrendingUp size={24} color="var(--accent-primary)" />
          <h2 style={{ margin: 0 }}>Dashboard</h2>
        </div>
        <div style={{ position: 'relative', width: 300 }}>
          <Search size={16} style={{ position: 'absolute', left: 10, top: 10, color: 'var(--text-secondary)' }} />
          <input
            className="input"
            type="text"
            placeholder="Proje, belge veya alan ara..."
            value={searchQuery}
            onChange={e => handleSearch(e.target.value)}
            style={{ paddingLeft: 34 }}
          />
          {searchResults.projects.length + searchResults.documents.length + searchResults.fields.length > 0 && (
            <div style={{
              position: 'absolute', top: '100%', left: 0, right: 0,
              background: 'var(--bg-secondary)', border: '1px solid var(--border)',
              borderRadius: 'var(--radius-md)', marginTop: 4, maxHeight: 300,
              overflow: 'auto', zIndex: 10,
            }}>
              {searchResults.projects.map(p => (
                <div key={p.id} className="search-item" style={{ padding: '8px 12px', cursor: 'pointer' }}
                     onClick={() => navigate(`/projects/${p.id}`)}>
                  <Folder size={14} style={{ display: 'inline', marginRight: 6 }} /> {p.name}
                </div>
              ))}
              {searchResults.documents.map(d => (
                <div key={d.id} className="search-item" style={{ padding: '8px 12px', cursor: 'pointer' }}
                     onClick={() => navigate(`/documents/${d.id}`)}>
                  <FileText size={14} style={{ display: 'inline', marginRight: 6 }} /> {d.name}
                  <span style={{ color: 'var(--text-secondary)', marginLeft: 8, fontSize: '0.8rem' }}>({d.status})</span>
                </div>
              ))}
              {searchResults.fields.map((f, i) => (
                <div key={i} className="search-item" style={{ padding: '8px 12px', cursor: 'pointer' }}>
                  <span style={{ color: 'var(--text-secondary)' }}>{f.field_name}: {f.value}</span>
                  <span style={{ color: 'var(--text-secondary)', marginLeft: 8, fontSize: '0.8rem' }}>({f.document})</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Stats Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 16, marginBottom: 32 }}>
        {stats.map(s => (
          <div key={s.label} className="stat-card" style={{
            background: 'var(--bg-secondary)', borderRadius: 'var(--radius-lg)',
            padding: 20, border: '1px solid var(--border)',
          }}>
            <s.icon size={24} color={s.color} />
            <div style={{ fontSize: 32, fontWeight: 700, margin: '8px 0 4px' }}>{s.value}</div>
            <div style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>{s.label}</div>
          </div>
        ))}
      </div>

      {/* Status Breakdown */}
      <div className="stat-card" style={{
        background: 'var(--bg-secondary)', borderRadius: 'var(--radius-lg)',
        padding: 20, border: '1px solid var(--border)', marginBottom: 24,
      }}>
        <h3 style={{ margin: '0 0 16px' }}>Belge Durumları</h3>
        <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
          {Object.entries(data.documents_by_status).map(([status, count]) => (
            <div key={status} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <div style={{
                width: 12, height: 12, borderRadius: '50%',
                background: status === 'approved' ? 'var(--success)' : status === 'processing' ? 'var(--warning)' : status === 'error' ? 'var(--danger)' : 'var(--info)',
              }} />
              <span style={{ textTransform: 'capitalize' }}>{status}</span>
              <strong>{count}</strong>
            </div>
          ))}
        </div>
      </div>

      {/* Recent Activity */}
      {data.recent_activity.length > 0 && (
        <div className="stat-card" style={{
          background: 'var(--bg-secondary)', borderRadius: 'var(--radius-lg)',
          padding: 20, border: '1px solid var(--border)',
        }}>
          <h3 style={{ margin: '0 0 16px' }}>Son Aktiviteler</h3>
          {data.recent_activity.slice(0, 5).map((a, i) => (
            <div key={i} style={{ padding: '8px 0', borderBottom: i < 4 ? '1px solid var(--border)' : 'none' }}>
              <strong>{a.action}</strong>
              <span style={{ color: 'var(--text-secondary)', marginLeft: 8 }}>{a.entity_type}</span>
              {a.created_at && <span style={{ color: 'var(--text-secondary)', marginLeft: 8, fontSize: '0.8rem' }}>{new Date(a.created_at).toLocaleDateString('tr-TR')}</span>}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
