import { useState, useEffect, useRef } from 'react'
import { useParams } from 'react-router-dom'
import { useDocuments, useDocument, useUpdateField } from '../api/hooks'
import { AlertCircle, ZoomIn, ZoomOut, CheckCircle, ListTodo, Clock, FileText, XCircle, Maximize } from 'lucide-react'
import AgentChat from '../components/AgentChat'

const FIELD_LABELS: Record<string, string> = {
  ad: 'Ad',
  soyad: 'Soyad',
  tutar: 'Tutar',
  tarih: 'Tarih',
  makbuz_no: 'Makbuz No',
  aciklama: 'Açıklama',
  iban: 'IBAN',
  referans_no: 'Referans No',
  para_birimi: 'Para Birimi',
  imza_var: 'İmza',
}

export default function ExtractionReview() {
  const { id: projectId } = useParams<{ id: string }>()
  const { data: docsData } = useDocuments(projectId!)
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null)
  const { data: docDetail } = useDocument(selectedDocId || '')
  const updateField = useUpdateField()

  // Zoom & Pan states
  const [scale, setScale] = useState(1)
  const [position, setPosition] = useState({ x: 0, y: 0 })
  const [isDragging, setIsDragging] = useState(false)
  const dragStart = useRef({ x: 0, y: 0 })
  const imageRef = useRef<HTMLImageElement>(null)

  const handleWheel = (e: React.WheelEvent) => {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault()
      const zoomFactor = -e.deltaY * 0.01
      setScale(s => Math.min(Math.max(0.5, s + zoomFactor), 4))
    }
  }

  const handleMouseDown = (e: React.MouseEvent) => {
    setIsDragging(true)
    dragStart.current = { x: e.clientX - position.x, y: e.clientY - position.y }
  }

  const handleMouseMove = (e: React.MouseEvent) => {
    if (isDragging) {
      setPosition({
        x: e.clientX - dragStart.current.x,
        y: e.clientY - dragStart.current.y
      })
    }
  }

  const handleMouseUp = () => setIsDragging(false)

  const documents = docsData?.documents || []

  useEffect(() => {
    if (documents.length > 0 && !selectedDocId) {
      setSelectedDocId(documents[0].id)
    }
  }, [documents, selectedDocId])

  // Reset zoom on document change
  useEffect(() => {
    setScale(1)
    setPosition({ x: 0, y: 0 })
  }, [selectedDocId])

  const fields = docDetail?.fields || []

  const handleFieldUpdate = async (fieldId: string, value: string) => {
    await updateField.mutateAsync({
      fieldId,
      data: { corrected_value: value },
    })
  }

  return (
    <>
      <div className="page-header">
        <h2>Doğrulama Ekranı</h2>
        <p>AI tarafından çıkarılan verileri inceleyin ve onaylayın</p>
      </div>

      <div className="review-layout">
        {/* Sol — Belge Listesi */}
        <div className="doc-list-sidebar">
          <h3>Belgeler ({documents.length})</h3>
          {documents.length === 0 ? (
            <div style={{ padding: 16, color: 'var(--text-muted)', fontSize: '0.85rem' }}>
              Henüz belge yok
            </div>
          ) : (
            documents.map((doc: any) => (
              <div
                key={doc.id}
                className={`doc-item ${selectedDocId === doc.id ? 'active' : ''}`}
                onClick={() => setSelectedDocId(doc.id)}
              >
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {doc.file_name}
                </span>
                <span className={`badge badge-${
                  doc.status === 'approved' ? 'success' :
                  doc.status === 'extracted' ? 'info' : 'warning'
                }`} style={{ fontSize: '0.65rem', flexShrink: 0 }}>
                  {doc.status === 'approved' ? <CheckCircle size={14} /> :
                   doc.status === 'extracted' ? <ListTodo size={14} /> : <Clock size={14} />}
                </span>
              </div>
            ))
          )}
        </div>

        {/* Orta — Belge Önizleme */}
        <div 
          className="doc-preview" 
          onWheel={handleWheel}
          onMouseDown={handleMouseDown}
          onMouseMove={handleMouseMove}
          onMouseUp={handleMouseUp}
          onMouseLeave={handleMouseUp}
          style={{ position: 'relative', overflow: 'hidden', cursor: isDragging ? 'grabbing' : 'grab' }}
        >
          {selectedDocId ? (
            <>
              <div style={{
                position: 'absolute', top: 16, right: 16, zIndex: 10,
                display: 'flex', gap: 8, background: 'var(--bg-glass)', padding: 8, borderRadius: 8, backdropFilter: 'blur(10px)'
              }}>
                <button className="btn btn-secondary btn-sm" onClick={() => setScale(s => Math.min(s + 0.2, 4))}><ZoomIn size={16} /></button>
                <button className="btn btn-secondary btn-sm" onClick={() => setScale(s => Math.max(s - 0.2, 0.5))}><ZoomOut size={16} /></button>
                <button className="btn btn-secondary btn-sm" onClick={() => { setScale(1); setPosition({x:0, y:0}) }}><Maximize size={16} /></button>
              </div>
              <img
                ref={imageRef}
                src={`/api/documents/${selectedDocId}/preview`}
                alt="Belge önizleme"
                draggable={false}
                style={{
                  transform: `translate(${position.x}px, ${position.y}px) scale(${scale})`,
                  transformOrigin: 'center center',
                  transition: isDragging ? 'none' : 'transform 0.1s ease',
                  maxWidth: '100%',
                  maxHeight: '100%',
                  objectFit: 'contain'
                }}
                onError={(e) => {
                  (e.target as HTMLImageElement).style.display = 'none'
                }}
              />
            </>
          ) : (
            <div className="empty-state">
              <div className="empty-icon"><FileText size={48} style={{ opacity: 0.5 }} /></div>
              <h3>Belge seçin</h3>
              <p>Soldan bir belge seçerek önizleyin</p>
            </div>
          )}
        </div>

        {/* Sağ — Çıkarılan Alanlar */}
        <div className="fields-panel">
          <h3>Çıkarılan Veriler</h3>

          {fields.length === 0 ? (
            <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', padding: '16px 0' }}>
              {selectedDocId ? 'Bu belge henüz işlenmemiş' : 'Belge seçin'}
            </div>
          ) : (
            <>
              {fields.map((field: any) => (
                <FieldRow
                  key={field.id}
                  field={field}
                  onUpdate={(val) => handleFieldUpdate(field.id, val)}
                />
              ))}

              <div style={{ display: 'flex', gap: 8, marginTop: 20 }}>
                <button className="btn btn-success btn-sm" style={{ flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '4px' }}>
                  Tümünü Onayla <CheckCircle size={14} />
                </button>
                <button className="btn btn-danger btn-sm" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '4px' }}>
                  Reddet <XCircle size={14} />
                </button>
              </div>
            </>
          )}

          {/* Mini Chat */}
          <div style={{ marginTop: 24, height: 300 }}>
            <AgentChat projectId={projectId!} />
          </div>
        </div>
      </div>
    </>
  )
}

function FieldRow({ field, onUpdate }: { field: any; onUpdate: (val: string) => void }) {
  const [editing, setEditing] = useState(false)
  const [value, setValue] = useState(field.final_value || field.raw_value || '')

  const confidenceColor =
    field.confidence >= 0.80 ? 'green' :
    field.confidence >= 0.50 ? 'orange' : 'red'

  return (
    <div className={`field-row ${field.needs_review ? 'needs-review' : ''}`}>
      <label>{FIELD_LABELS[field.field_name] || field.field_name}</label>

      {editing ? (
        <input
          className="input"
          style={{ padding: '4px 8px', fontSize: '0.85rem' }}
          value={value}
          onChange={e => setValue(e.target.value)}
          onBlur={() => { onUpdate(value); setEditing(false) }}
          onKeyDown={e => { if (e.key === 'Enter') { onUpdate(value); setEditing(false) } }}
          autoFocus
        />
      ) : (
        <span
          className="field-value"
          onClick={() => setEditing(true)}
          title="Düzenlemek için tıklayın"
        >
          {value || '—'}
        </span>
      )}

      <span className={`confidence ${confidenceColor}`}>
        %{Math.round(field.confidence * 100)}
      </span>

      {field.needs_review && <span title="İnceleme gerekli" style={{ marginLeft: 4, display: 'flex' }}><AlertCircle size={14} color="var(--warning)" /></span>}
    </div>
  )
}
