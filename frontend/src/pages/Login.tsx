import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useLogin, useRegister } from '../api/hooks'
import { Bot, Mail, Lock, User } from 'lucide-react'

export default function Login() {
  const [isRegister, setIsRegister] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const login = useLogin()
  const register = useRegister()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    try {
      let data: any
      if (isRegister) {
        data = await register.mutateAsync({ email, password, full_name: fullName })
      } else {
        data = await login.mutateAsync({ email, password })
      }

      localStorage.setItem('token', data.access_token)
      localStorage.setItem('user', JSON.stringify(data.user))
      navigate('/projects')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Bir hata oluştu')
    }
  }

  return (
    <div className="login-page">
      <div className="login-card">
        <div className="login-logo">
          <div className="logo-icon">
            <Bot size={28} color="white" />
          </div>
          <h1>DocuAgent</h1>
          <p>Belge İşleme & Raporlama Sistemi</p>
        </div>

        <form onSubmit={handleSubmit}>
          {isRegister && (
            <div className="form-group">
              <label><User size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />Ad Soyad</label>
              <input
                className="input"
                type="text"
                value={fullName}
                onChange={e => setFullName(e.target.value)}
                placeholder="Adınız Soyadınız"
                required
                id="register-name"
              />
            </div>
          )}

          <div className="form-group">
            <label><Mail size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />Email</label>
            <input
              className="input"
              type="email"
              value={email}
              onChange={e => setEmail(e.target.value)}
              placeholder="ornek@email.com"
              required
              id="login-email"
            />
          </div>

          <div className="form-group">
            <label><Lock size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />Şifre</label>
            <input
              className="input"
              type="password"
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              id="login-password"
            />
          </div>

          {error && (
            <div style={{
              padding: '10px 14px',
              background: 'rgba(255, 107, 107, 0.1)',
              border: '1px solid rgba(255, 107, 107, 0.3)',
              borderRadius: 'var(--radius-md)',
              color: 'var(--danger)',
              fontSize: '0.85rem',
              marginBottom: 20,
            }}>
              {error}
            </div>
          )}

          <button
            className="btn btn-primary btn-lg"
            type="submit"
            style={{ width: '100%', justifyContent: 'center' }}
            disabled={login.isPending || register.isPending}
            id="login-submit"
          >
            {(login.isPending || register.isPending) ? 'İşleniyor...' : isRegister ? 'Kayıt Ol' : 'Giriş Yap'}
          </button>
        </form>

        <div style={{ textAlign: 'center', marginTop: 24 }}>
          <button
            style={{
              background: 'none',
              border: 'none',
              color: 'var(--accent-secondary)',
              cursor: 'pointer',
              fontFamily: 'var(--font)',
              fontSize: '0.9rem',
            }}
            onClick={() => { setIsRegister(!isRegister); setError('') }}
          >
            {isRegister ? 'Zaten hesabım var → Giriş Yap' : 'Hesabım yok → Kayıt Ol'}
          </button>
        </div>
      </div>
    </div>
  )
}
