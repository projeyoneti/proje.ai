import { useParams } from 'react-router-dom'
import { FileSpreadsheet, Package, FileText } from 'lucide-react'

export default function Export() {
  const { id: projectId } = useParams<{ id: string }>()

  const handleDownloadExcel = () => {
    const token = localStorage.getItem('token')
    window.open(`/api/exports/projects/${projectId}/excel?token=${token}`, '_blank')
  }

  const handleDownloadPackage = () => {
    const token = localStorage.getItem('token')
    window.open(`/api/exports/projects/${projectId}/package?token=${token}`, '_blank')
  }

  return (
    <>
      <div className="page-header">
        <h2>Dışa Aktarma</h2>
        <p>Proje raporlarını ve belgelerini indirin</p>
      </div>

      <div className="page-body">
        <div className="export-options">
          {/* Excel Raporu */}
          <div className="card export-card">
            <div className="card-body" style={{ textAlign: 'center', padding: 40 }}>
              <div className="export-icon">
                <FileSpreadsheet size={48} color="var(--success)" />
              </div>
              <h3>Excel Raporu</h3>
              <p>Tüm makbuz ve dekont verilerini Excel formatında indirin. Makbuzlar, Dekontlar ve Özet sayfaları içerir.</p>
              <button className="btn btn-primary" onClick={handleDownloadExcel}>
                <FileSpreadsheet size={18} /> Excel İndir
              </button>
            </div>
          </div>

          {/* Rapor Paketi */}
          <div className="card export-card">
            <div className="card-body" style={{ textAlign: 'center', padding: 40 }}>
              <div className="export-icon">
                <Package size={48} color="var(--accent-secondary)" />
              </div>
              <h3>Rapor Paketi (ZIP)</h3>
              <p>Excel raporu, doldurulmuş formlar ve orijinal belgeler tek bir ZIP dosyasında.</p>
              <button className="btn btn-primary" onClick={handleDownloadPackage}>
                <Package size={18} /> Paketi İndir
              </button>
            </div>
          </div>

          {/* Doldurulmuş Formlar */}
          <div className="card export-card">
            <div className="card-body" style={{ textAlign: 'center', padding: 40 }}>
              <div className="export-icon">
                <FileText size={48} color="var(--info)" />
              </div>
              <h3>Doldurulmuş Formlar</h3>
              <p>Şablonlar sayfasından form seçip proje verileriyle doldurun.</p>
              <a href={`/projects/${projectId}/templates`} className="btn btn-secondary">
                <FileText size={18} /> Formlara Git
              </a>
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
