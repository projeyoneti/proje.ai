# Token Güvenlik Planı

**Tarih:** 2026-04-11  
**Durum:** Tasarım — Implementation sonraki fazda

## Mevcut Durum

| Risk | Şu Anki Durum |
|------|---------------|
| JWT URL'de | WebSocket auth query param `token=` ile yapılıyor — access log'larına, Referer header'a sızabilir |
| localStorage | Token `localStorage`'da saklanıyor — XSS durumunda tüm token okunabilir |
| Token ömrü | `JWT_EXPIRE_MINUTES` (default uzun süre) — çalıntı token uzun süre geçerli |

## Hedef Tasarım

### 1. httpOnly Cookie Auth (HTTP)

- Login sonrası JWT httpOnly, Secure, SameSite=Strict cookie olarak set edilir
- Frontend token'ı okuyamaz — XSS durumunda çalınamaz
- CSRF koruması: SameSite=Strict + custom header (`X-CSRF-Token`) ile double-submit cookie pattern
- Logout'ta cookie silinir

### 2. Short-Lived WS Ticket (WebSocket)

- WebSocket bağlantısı için doğrudan JWT kullanılmaz
- Önce HTTP POST `/api/auth/ws-ticket` endpoint'ine istek atılır (mevcut JWT cookie ile auth yapılır)
- Backend 1 dakika geçerli, tek kullanımlık kısa ömürlü ticket üretir
- WebSocket bağlantısı `?ticket=XYZ` ile yapılır
- Ticket kullanıldıktan sonra invalidate edilir

### 3. Token Ömrü

| Token Tipi | Ömür | Kullanım |
|------------|------|----------|
| Access token (cookie) | 15 dakika | API çağrıları |
| Refresh token (cookie) | 7 gün | Access token yenileme |
| WS ticket | 1 dakika, tek kullanım | WebSocket upgrade |

### 4. Migration Stratejisi

Bu değişiklik **breaking change** olduğu için aşamalı yapılır:

1. **Adım 1:** `/api/auth/login` hem JWT token (eski) hem httpOnly cookie (yeni) döndürür
2. **Adım 2:** Frontend cookie-based auth'a geçirilir
3. **Adım 3:** Eski JWT query param WebSocket auth kaldırılır, ticket sistemi aktif edilir
4. **Adım 4:** `/api/auth/token` endpoint'i kaldırılır (opsiyonel)

### 5. İlgili Değişiklikler

| Dosya | Değişiklik |
|-------|------------|
| `backend/app/api/auth.py` | `/auth/login` → httpOnly cookie set; `/auth/refresh` endpoint; `/auth/ws-ticket` endpoint |
| `backend/app/main.py` | CORS `credentials: true`, cookie config |
| `frontend/src/api/client.ts` | `withCredentials: true`, token okuma kaldırılır |
| `frontend/src/pages/Login.tsx` | localStorage temizlenir, cookie redirect |
| `frontend/src/App.tsx` | Auth kontrolü cookie-based |
| `backend/app/api/agent_chat.py` | Query param auth → ws-ticket auth |

## Kabul Kriterleri

- [ ] Login sonrası token localStorage'da değil, httpOnly cookie'de
- [ ] WebSocket bağlantısı ticket üzerinden, JWT URL'de görünmüyor
- [ ] Access token 15 dakikada yenileniyor (refresh token ile)
- [ ] XSS durumunda token çalınamıyor
- [ ] Eski client'lar migration süresince çalışmaya devam ediyor
