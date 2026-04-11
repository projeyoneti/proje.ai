import { useParams } from 'react-router-dom'
import { useTemplates } from '../api/hooks'
import { FileText, FileSpreadsheet, File } from 'lucide-react'

export default function Templates() {
  useParams<{ id: string }>()
  const { data: templatesData, isLoading } = useTemplates()

  const templates = templatesData?.templates || []

  const getIcon = (type: string) => {
    if (type === 'xlsx') return <FileSpreadsheet size={32} color="var(--success)" />
    if (type === 'docx') return <FileText size={32} color="var(--info)" />
    return <File size={32} color="var(--text-muted)" />
  }

  return (
    <>
      <div className="page-header">
        <h2>Form Şablonları</h2>
        <p>Hazır form şablonlarını proje verileriyle doldurun</p>
      </div>

      <div className="page-body">
        {isLoading ? (
          <div className="thinking">Yükleniyor...</div>
        ) : templates.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon"><FileText size={48} style={{ opacity: 0.5 }} /></div>
            <h3>Henüz şablon yok</h3>
            <p>Yönetici panelinden form şablonları yükleyebilirsiniz.</p>
            <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginTop: 12 }}>
              Desteklenen formatlar: DOCX, XLSX, PDF
            </p>
          </div>
        ) : (
          <div className="projects-grid">
            {templates.map((t: any) => (
              <div key={t.id} className="card" style={{ cursor: 'pointer' }}>
                <div className="card-body" style={{ textAlign: 'center', padding: 32 }}>
                  <div style={{ marginBottom: 16 }}>
                    {getIcon(t.file_type)}
                  </div>
                  <h3 style={{ fontSize: '1rem', marginBottom: 8 }}>{t.name}</h3>
                  {t.description && (
                    <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginBottom: 16 }}>
                      {t.description}
                    </p>
                  )}
                  <div style={{ display: 'flex', gap: 8, justifyContent: 'center' }}>
                    <span className="badge badge-info">{t.file_type.toUpperCase()}</span>
                  </div>
                  <button className="btn btn-primary btn-sm" style={{ marginTop: 16 }}>
                    Doldur & İndir
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  )
}
