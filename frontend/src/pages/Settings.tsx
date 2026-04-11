import { useState } from 'react'
import { useProviders, useCurrentProvider, useSetProvider } from '../api/hooks'
import { Eye, Wrench, Check, Key } from 'lucide-react'

export default function Settings() {
  const { data: providersData } = useProviders()
  const { data: currentData } = useCurrentProvider()
  const setProvider = useSetProvider()
  const [apiKey, setApiKey] = useState('')
  const [showKeyInput, setShowKeyInput] = useState<string | null>(null)

  const providers = providersData?.providers || []
  const currentProvider = currentData?.provider || 'claude'

  const handleSelect = async (providerId: string) => {
    if (showKeyInput === providerId && apiKey) {
      await setProvider.mutateAsync({ provider: providerId, api_key: apiKey })
      setApiKey('')
      setShowKeyInput(null)
    } else {
      await setProvider.mutateAsync({ provider: providerId })
    }
  }

  return (
    <>
      <div className="page-header">
        <h2>Ayarlar</h2>
        <p>AI provider ve API anahtarı yapılandırması</p>
      </div>

      <div className="page-body">
        <h3 style={{ fontSize: '1.1rem', marginBottom: 20 }}>AI Provider Seçimi</h3>

        <div className="settings-grid">
          {providers.map((p: any) => (
            <div
              key={p.id}
              className={`card provider-card ${currentProvider === p.id ? 'selected' : ''}`}
              onClick={() => handleSelect(p.id)}
            >
              <div className="card-body">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <div className="provider-name">{p.name}</div>
                    <div className="provider-models">
                      {p.models.join(', ')}
                    </div>
                  </div>
                  {currentProvider === p.id && (
                    <span className="badge badge-success">
                      <Check size={12} /> Aktif
                    </span>
                  )}
                </div>

                <div className="provider-badges">
                  {p.supports_vision && (
                    <span className="badge badge-info"><Eye size={12} /> Vision</span>
                  )}
                  {p.supports_tools && (
                    <span className="badge badge-success"><Wrench size={12} /> Tools</span>
                  )}
                </div>

                {/* API Key girişi - Ollama ve Mock için gerekmez */}
                {p.id !== 'ollama' && p.id !== 'mock' && (
                  <div style={{ marginTop: 16 }}>
                    {showKeyInput === p.id ? (
                      <div style={{ display: 'flex', gap: 8 }}>
                        <input
                          className="input"
                          type="password"
                          value={apiKey}
                          onChange={e => setApiKey(e.target.value)}
                          placeholder="API anahtarını girin..."
                          onClick={e => e.stopPropagation()}
                          style={{ fontSize: '0.85rem', padding: '8px 12px' }}
                        />
                        <button
                          className="btn btn-primary btn-sm"
                          onClick={(e) => { e.stopPropagation(); handleSelect(p.id) }}
                        >
                          Kaydet
                        </button>
                      </div>
                    ) : (
                      <button
                        className="btn btn-secondary btn-sm"
                        onClick={(e) => { e.stopPropagation(); setShowKeyInput(p.id) }}
                        style={{ width: '100%' }}
                      >
                        <Key size={14} /> API Key Ayarla
                      </button>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Bilgi */}
        <div className="card" style={{ marginTop: 32 }}>
          <div className="card-body">
            <h3 style={{ fontSize: '1rem', marginBottom: 12 }}>ℹ️ Bilgi</h3>
            <ul style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', lineHeight: 2, paddingLeft: 20 }}>
              <li>API anahtarları sunucuda <strong>AES-256</strong> ile şifreli olarak saklanır</li>
              <li>Vision özelliği makbuz ve dekont görsel analizinde kullanılır</li>
              <li>Tools desteği olan provider'lar daha gelişmiş agent komutları çalıştırabilir</li>
              <li>Ollama lokal olarak çalışır, API anahtarı gerektirmez</li>
            </ul>
          </div>
        </div>
      </div>
    </>
  )
}
