import { useState, useRef, useEffect } from 'react'
import { Send, Bot, CheckSquare, FileSpreadsheet, Calculator, Package, Check, X } from 'lucide-react'

interface Message {
  role: 'user' | 'assistant' | 'system'
  content: string
  toolResults?: any[]
  timestamp: Date
}

export default function AgentChat({ projectId }: { projectId: string }) {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'system',
      content: 'AI Asistan hazır. Komut yazarak belgeleri yönetebilirsiniz.',
      timestamp: new Date(),
    },
  ])
  const [input, setInput] = useState('')
  const [isThinking, setIsThinking] = useState(false)
  const [isConnected, setIsConnected] = useState(false)
  const ws = useRef<WebSocket | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token || !projectId) return

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/api/agent/ws/${projectId}?token=${token}`
    ws.current = new WebSocket(wsUrl)

    ws.current.onopen = () => setIsConnected(true)
    ws.current.onclose = () => setIsConnected(false)

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === 'thinking') {
        setIsThinking(true)
        return
      }

      setIsThinking(false)
      setMessages(prev => [
        ...prev,
        {
          role: 'assistant',
          content: data.message || 'İşlem tamamlandı.',
          toolResults: data.tool_results,
          timestamp: new Date(),
        },
      ])
    }

    ws.current.onerror = () => {
      setIsConnected(false)
    }

    return () => {
      ws.current?.close()
    }
  }, [projectId])

  const sendMessage = () => {
    if (!input.trim()) return

    setMessages(prev => [
      ...prev,
      { role: 'user', content: input, timestamp: new Date() },
    ])

    if (ws.current?.readyState === WebSocket.OPEN) {
      ws.current.send(JSON.stringify({ message: input }))
    } else {
      // HTTP fallback
      fetch(`/api/agent/${projectId}/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
        body: JSON.stringify({ message: input }),
      })
        .then(r => r.json())
        .then(data => {
          setMessages(prev => [
            ...prev,
            {
              role: 'assistant',
              content: data.message || 'İşlem tamamlandı.',
              toolResults: data.tool_results,
              timestamp: new Date(),
            },
          ])
        })
        .catch(() => {
          setMessages(prev => [
            ...prev,
            {
              role: 'assistant',
              content: 'Bağlantı hatası. Lütfen tekrar deneyin.',
              timestamp: new Date(),
            },
          ])
        })
    }

    setInput('')
  }

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isThinking])

  return (
    <div className="agent-chat-panel">
      <div className="chat-header">
        <h3>
          <Bot size={20} style={{ color: 'var(--accent-primary)' }} />
          AI Asistan
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              background: isConnected ? 'var(--success)' : 'var(--danger)',
              display: 'inline-block',
              marginLeft: 4,
            }}
          />
        </h3>
      </div>

      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <div>{msg.content}</div>
            {msg.toolResults && msg.toolResults.length > 0 && (
              <div className="tool-results">
                {msg.toolResults.map((tr, j) => (
                  <div key={j} style={{ marginBottom: 4, display: 'flex', alignItems: 'flex-start', gap: '6px' }}>
                    <span style={{ marginTop: '2px', flexShrink: 0 }}>
                      {tr.success ? <Check size={14} color="var(--success)" /> : <X size={14} color="var(--danger)" />}
                    </span>
                    <span>
                      {tr.data
                        ? typeof tr.data === 'string'
                          ? tr.data
                          : JSON.stringify(tr.data, null, 2).substring(0, 200)
                        : tr.error || 'Sonuç yok'}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        ))}
        {isThinking && <div className="thinking">Düşünüyor...</div>}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input">
        <textarea
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              sendMessage()
            }
          }}
          placeholder="Komut yazın... (örn: 'Toplam tutarı hesapla')"
          rows={1}
        />
        <button onClick={sendMessage} title="Gönder">
          <Send size={18} />
        </button>
      </div>

      <div className="quick-commands" style={{ padding: '0 16px 16px', display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
        <button onClick={() => setInput('Onaylanmamış belgeleri listele')} className="btn btn-sm btn-secondary">
          <CheckSquare size={14} /> Bekleyenler
        </button>
        <button onClick={() => setInput('Excel oluştur')} className="btn btn-sm btn-secondary">
          <FileSpreadsheet size={14} /> Excel
        </button>
        <button onClick={() => setInput('Toplam tutarı hesapla')} className="btn btn-sm btn-secondary">
          <Calculator size={14} /> Toplam
        </button>
        <button onClick={() => setInput('Rapor paketi oluştur')} className="btn btn-sm btn-secondary">
          <Package size={14} /> Paket
        </button>
      </div>
    </div>
  )
}
