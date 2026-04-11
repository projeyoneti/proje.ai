import { useParams } from 'react-router-dom'
import { useProject } from '../api/hooks'
import AgentChat from '../components/AgentChat'
import { FileText, CheckCircle, Clock, XCircle, Upload, CheckSquare, BarChart, Package } from 'lucide-react'

export default function ProjectDashboard() {
  const { id } = useParams<{ id: string }>()
  const { data: project, isLoading } = useProject(id!)

  if (isLoading) return <div className="page-body"><div className="thinking">Yükleniyor...</div></div>

  const sc = project?.status_counts || {}

  const stats = [
    { label: 'Toplam Belge', value: project?.document_count || 0, icon: <FileText size={24} />, color: 'rgba(59, 130, 246, 0.15)' },
    { label: 'Onaylanan', value: sc.approved || 0, icon: <CheckCircle size={24} />, color: 'rgba(16, 185, 129, 0.15)' },
    { label: 'Bekleyen', value: (sc.uploaded || 0) + (sc.extracted || 0), icon: <Clock size={24} />, color: 'rgba(245, 158, 11, 0.15)' },
    { label: 'Reddedilen', value: sc.rejected || 0, icon: <XCircle size={24} />, color: 'rgba(239, 68, 68, 0.15)' },
  ]

  return (
    <>
      <div className="page-header">
        <h2>{project?.name || 'Proje'}</h2>
        <p>{project?.description || 'Proje özet görünümü'}</p>
      </div>

      <div className="page-body">
        <div className="dashboard-with-chat">
          <div className="dashboard-main">
            {/* İstatistik kartları */}
            <div className="stats-grid">
              {stats.map((s, i) => (
                <div className="stat-card" key={i}>
                  <div className="stat-icon" style={{ background: s.color, fontSize: '1.5rem' }}>
                    {s.icon}
                  </div>
                  <div className="stat-value">{s.value}</div>
                  <div className="stat-label">{s.label}</div>
                </div>
              ))}
            </div>

            {/* Proje bilgileri */}
            <div className="card" style={{ marginBottom: 24 }}>
              <div className="card-header">
                <h3 style={{ fontSize: '1rem', fontWeight: 700 }}>Proje Bilgileri</h3>
                <span className={`badge badge-${project?.status === 'active' ? 'success' : 'default'}`}>
                  {project?.status === 'active' ? 'Aktif' : project?.status}
                </span>
              </div>
              <div className="card-body">
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20 }}>
                  <div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 4 }}>Başlangıç</div>
                    <div>{project?.start_date || '—'}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 4 }}>Bitiş</div>
                    <div>{project?.end_date || '—'}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 4 }}>Oluşturulma</div>
                    <div>{project?.created_at ? new Date(project.created_at).toLocaleDateString('tr-TR') : '—'}</div>
                  </div>
                  <div>
                    <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 4 }}>Son Güncelleme</div>
                    <div>{project?.updated_at ? new Date(project.updated_at).toLocaleDateString('tr-TR') : '—'}</div>
                  </div>
                </div>
              </div>
            </div>

            {/* Hızlı iş akışı */}
            <div className="card">
              <div className="card-header">
                <h3 style={{ fontSize: '1rem', fontWeight: 700 }}>Hızlı İşlemler</h3>
              </div>
              <div className="card-body" style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                <a href={`/projects/${id}/upload`} className="btn btn-secondary">
                  <Upload size={16} /> Belge Yükle
                </a>
                <a href={`/projects/${id}/review`} className="btn btn-secondary">
                  <CheckSquare size={16} /> Doğrulama
                </a>
                <a href={`/projects/${id}/data`} className="btn btn-secondary">
                  <BarChart size={16} /> Veri Görünümü
                </a>
                <a href={`/projects/${id}/export`} className="btn btn-secondary">
                  <Package size={16} /> Dışa Aktar
                </a>
              </div>
            </div>
          </div>

          {/* Sağdaki chat paneli */}
          <div className="dashboard-chat-wrapper">
            <AgentChat projectId={id!} />
          </div>
        </div>
      </div>
    </>
  )
}
