import { useState, useRef } from 'react'
import { useParams } from 'react-router-dom'
import { useUploadDocuments, useDocuments } from '../api/hooks'
import { Upload as UploadIcon, FileImage, CheckCircle, AlertCircle, FileText } from 'lucide-react'

export default function Upload() {
  const { id: projectId } = useParams<{ id: string }>()
  const [files, setFiles] = useState<File[]>([])
  const [dragOver, setDragOver] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const upload = useUploadDocuments(projectId!)
  const { data: docsData } = useDocuments(projectId!)

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setDragOver(false)
    const droppedFiles = Array.from(e.dataTransfer.files)
    setFiles(prev => [...prev, ...droppedFiles])
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      setFiles(prev => [...prev, ...Array.from(e.target.files!)])
    }
  }

  const handleUpload = async () => {
    if (files.length === 0) return
    try {
      await upload.mutateAsync(files)
      setFiles([])
    } catch { /* ignore */ }
  }

  const removeFile = (index: number) => {
    setFiles(prev => prev.filter((_, i) => i !== index))
  }

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
  }

  return (
    <>
      <div className="page-header">
        <h2>Belge Yükle</h2>
        <p>Makbuz, dekont ve faturaları sürükle-bırak ile yükleyin</p>
      </div>

      <div className="page-body">
        {/* Yükleme alanı */}
        <div
          className={`upload-zone ${dragOver ? 'drag-over' : ''}`}
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => fileInput.current?.click()}
          id="upload-zone"
        >
          <div className="upload-icon">📤</div>
          <h3>Belgeleri sürükle-bırak ile yükleyin</h3>
          <p>veya dosya seçmek için tıklayın</p>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.8rem', marginTop: 8 }}>
            Desteklenen: JPG, PNG, PDF — Maks 25 MB
          </p>
          <input
            ref={fileInput}
            type="file"
            multiple
            accept="image/*,.pdf"
            onChange={handleFileSelect}
            style={{ display: 'none' }}
          />
        </div>

        {/* Seçilen dosyalar */}
        {files.length > 0 && (
          <div style={{ marginTop: 24 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
              <h3 style={{ fontSize: '1rem' }}>Seçilen Dosyalar ({files.length})</h3>
              <button className="btn btn-primary" onClick={handleUpload} disabled={upload.isPending}>
                <UploadIcon size={18} />
                {upload.isPending ? 'Yükleniyor...' : 'Tümünü Yükle'}
              </button>
            </div>
            <div className="upload-list">
              {files.map((file, i) => (
                <div className="upload-item" key={i}>
                  <FileImage size={20} color="var(--accent-secondary)" />
                  <span className="file-name">{file.name}</span>
                  <span className="file-size">{formatSize(file.size)}</span>
                  <button
                    className="btn btn-danger btn-sm"
                    onClick={() => removeFile(i)}
                    style={{ padding: '4px 8px' }}
                  >
                    ✕
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Yükleme sonuçları */}
        {upload.data && (
          <div style={{ marginTop: 24 }}>
            <h3 style={{ fontSize: '1rem', marginBottom: 12 }}>Yükleme Sonuçları</h3>
            <div className="upload-list">
              {upload.data.uploaded?.map((r: any, i: number) => (
                <div className="upload-item" key={i}>
                  {r.status === 'uploaded' ? (
                    <CheckCircle size={20} color="var(--success)" />
                  ) : r.status === 'duplicate' ? (
                    <AlertCircle size={20} color="var(--warning)" />
                  ) : (
                    <FileText size={20} />
                  )}
                  <span className="file-name">{r.file}</span>
                  <span className={`badge badge-${r.status === 'uploaded' ? 'success' : 'warning'}`}>
                    {r.status === 'uploaded' ? 'Yüklendi' : r.status === 'duplicate' ? 'Zaten Var' : r.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Mevcut belgeler */}
        {docsData?.documents?.length > 0 && (
          <div style={{ marginTop: 32 }}>
            <h3 style={{ fontSize: '1rem', marginBottom: 16 }}>Yüklü Belgeler ({docsData.documents.length})</h3>
            <div className="data-table-wrapper">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Dosya Adı</th>
                    <th>Tür</th>
                    <th>Boyut</th>
                    <th>Durum</th>
                    <th>Tarih</th>
                  </tr>
                </thead>
                <tbody>
                  {docsData.documents.map((d: any) => (
                    <tr key={d.id}>
                      <td>{d.file_name}</td>
                      <td><span className="badge badge-info">{d.document_type}</span></td>
                      <td>{formatSize(d.file_size)}</td>
                      <td>
                        <span className={`badge badge-${
                          d.status === 'approved' ? 'success' :
                          d.status === 'rejected' ? 'danger' :
                          d.status === 'extracted' ? 'info' : 'warning'
                        }`}>
                          {d.status === 'uploaded' ? 'Yüklendi' :
                           d.status === 'processing' ? 'İşleniyor' :
                           d.status === 'extracted' ? 'Çıkarıldı' :
                           d.status === 'approved' ? 'Onaylandı' : d.status}
                        </span>
                      </td>
                      <td>{new Date(d.created_at).toLocaleDateString('tr-TR')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </>
  )
}
