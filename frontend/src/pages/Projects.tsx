import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useProjects, useCreateProject, useDeleteProject } from '../api/hooks'
import { Plus, FolderOpen, FileText, Trash2, X } from 'lucide-react'

export default function Projects() {
  const navigate = useNavigate()
  const { data, isLoading } = useProjects()
  const createProject = useCreateProject()
  const deleteProject = useDeleteProject()
  const [showModal, setShowModal] = useState(false)
  const [name, setName] = useState('')
  const [desc, setDesc] = useState('')

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const result = await createProject.mutateAsync({ name, description: desc })
      setShowModal(false)
      setName('')
      setDesc('')
      navigate(`/projects/${result.id}`)
    } catch { /* ignore */ }
  }

  const projects = data?.projects || []

  return (
    <>
      <div className="page-header" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
        <div>
          <h2>Projeler</h2>
          <p>Belge işleme projelerinizi yönetin</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowModal(true)} id="new-project-btn">
          <Plus size={18} /> Yeni Proje
        </button>
      </div>

      <div className="page-body">
        {isLoading ? (
          <div className="empty-state"><div className="thinking">Yükleniyor...</div></div>
        ) : projects.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📁</div>
            <h3>Henüz proje yok</h3>
            <p>Yeni bir proje oluşturarak belge işlemeye başlayın.</p>
            <button className="btn btn-primary" onClick={() => setShowModal(true)}>
              <Plus size={18} /> İlk Projeyi Oluştur
            </button>
          </div>
        ) : (
          <div className="projects-grid">
            {projects.map((p: any) => (
              <div
                key={p.id}
                className="card project-card"
                onClick={() => navigate(`/projects/${p.id}`)}
              >
                <div className="card-body">
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
                      <div style={{
                        width: 40, height: 40, borderRadius: 'var(--radius-md)',
                        background: 'rgba(108, 92, 231, 0.15)', display: 'flex',
                        alignItems: 'center', justifyContent: 'center',
                      }}>
                        <FolderOpen size={20} color="var(--accent-secondary)" />
                      </div>
                      <div className="project-name">{p.name}</div>
                    </div>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={(e) => { e.stopPropagation(); deleteProject.mutate(p.id) }}
                      title="Sil"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                  {p.description && <div className="project-desc">{p.description}</div>}
                  <div className="project-meta">
                    <span><FileText size={14} /> {p.document_count} belge</span>
                    <span className={`badge badge-${p.status === 'active' ? 'success' : 'default'}`}>
                      {p.status === 'active' ? 'Aktif' : p.status}
                    </span>
                    {p.created_at && (
                      <span>{new Date(p.created_at).toLocaleDateString('tr-TR')}</span>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Yeni Proje Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Yeni Proje</h3>
              <button className="modal-close" onClick={() => setShowModal(false)}><X size={20} /></button>
            </div>
            <form onSubmit={handleCreate}>
              <div className="form-group">
                <label>Proje Adı</label>
                <input
                  className="input"
                  value={name}
                  onChange={e => setName(e.target.value)}
                  placeholder="Örn: Ocak 2024 Harcamaları"
                  required
                  id="project-name-input"
                />
              </div>
              <div className="form-group">
                <label>Açıklama</label>
                <textarea
                  className="textarea"
                  value={desc}
                  onChange={e => setDesc(e.target.value)}
                  placeholder="Proje açıklaması (opsiyonel)"
                />
              </div>
              <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>
                  İptal
                </button>
                <button type="submit" className="btn btn-primary" disabled={createProject.isPending}>
                  {createProject.isPending ? 'Oluşturuluyor...' : 'Oluştur'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </>
  )
}
