import { useParams } from 'react-router-dom'
import { useDocuments } from '../api/hooks'
import AgentChat from '../components/AgentChat'

export default function DataView() {
  const { id: projectId } = useParams<{ id: string }>()
  const { data: docsData, isLoading } = useDocuments(projectId!)

  const documents = docsData?.documents || []

  return (
    <>
      <div className="page-header">
        <h2>Veri Görünümü</h2>
        <p>Projedeki tüm verileri tablo halinde görüntüleyin</p>
      </div>

      <div className="page-body">
        <div className="dashboard-with-chat">
          <div className="dashboard-main">
            {isLoading ? (
              <div className="thinking">Yükleniyor...</div>
            ) : documents.length === 0 ? (
              <div className="empty-state">
                <div className="empty-icon">📊</div>
                <h3>Henüz veri yok</h3>
                <p>Belge yükleyip işledikten sonra veriler burada görünecek.</p>
              </div>
            ) : (
              <div className="data-table-wrapper">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Dosya Adı</th>
                      <th>Belge Türü</th>
                      <th>Durum</th>
                      <th>Yükleme Tarihi</th>
                    </tr>
                  </thead>
                  <tbody>
                    {documents.map((doc: any, idx: number) => (
                      <tr key={doc.id}>
                        <td>{idx + 1}</td>
                        <td style={{ fontWeight: 500 }}>{doc.file_name}</td>
                        <td>
                          <span className="badge badge-info">
                            {doc.document_type === 'makbuz' ? '🧾 Makbuz' :
                             doc.document_type === 'dekont' ? '🏦 Dekont' :
                             doc.document_type === 'fatura' ? '📃 Fatura' : doc.document_type}
                          </span>
                        </td>
                        <td>
                          <span className={`badge badge-${
                            doc.status === 'approved' ? 'success' :
                            doc.status === 'rejected' ? 'danger' :
                            doc.status === 'extracted' ? 'info' : 'warning'
                          }`}>
                            {doc.status === 'uploaded' ? 'Yüklendi' :
                             doc.status === 'processing' ? 'İşleniyor' :
                             doc.status === 'extracted' ? 'Çıkarıldı' :
                             doc.status === 'approved' ? 'Onaylandı' :
                             doc.status === 'rejected' ? 'Reddedildi' : doc.status}
                          </span>
                        </td>
                        <td style={{ color: 'var(--text-muted)' }}>
                          {new Date(doc.created_at).toLocaleString('tr-TR')}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          <div className="dashboard-chat-wrapper">
            <AgentChat projectId={projectId!} />
          </div>
        </div>
      </div>
    </>
  )
}
