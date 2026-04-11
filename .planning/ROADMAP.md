# Roadmap: Belgeİşlem Platformu — Geliştirme ve Production Hazırlık

## Overview

**7 phases** | **27 requirements mapped** | All v1 requirements covered ✓

| # | Phase | Goal | Requirements | Success Criteria |
|---|-------|------|--------------|------------------|
| 1 | Güvenlik Düzeltmeleri | Tüm IDOR ve auth açıklarını kapat | SEC-01–06 | 6 |
| 2 | Test Altyapısı | Backend + frontend test suite | TEST-01–08 | 8 |
| 3 | CI/CD & Docker | Pipeline ve container'lar | CI-01–05 | 5 |
| 4 | Logging & Rate Limiting | Observability ve koruma | INF-01–03 | 3 |
| 5 | Bildirim ve Roller | Multi-user destek | FEAT-01–02 | 2 |
| 6 | Dashboard ve Arama | Veri görünürlüğü | FEAT-03–05 | 3 |
| 7 | Export ve Şablonlar | Gelişmiş çıktı | FEAT-06–07 | 2 |

---

## Phase 1: Güvenlik Düzeltmeleri

**Goal:** Tüm yetkilendirme açıklarını kapat, token güvenliğini artır, kullanıcı API anahtarlarını aktif hale getir.

**Requirements:** SEC-01, SEC-02, SEC-03, SEC-04, SEC-05, SEC-06

**Must-haves:**
- `backend/app/api/documents.py` — tüm endpoint'lere `owner_id` kontrolü
- `backend/app/api/exports.py` — export endpoint'lerine `owner_id` kontrolü
- `backend/app/api/agent_chat.py` — WebSocket bağlantısında proje sahiplik doğrulaması
- `backend/app/ai/tool_executor.py` — `params.get("project_id", ...)` kalıbını kaldır, session `project_id` kullan
- `backend/app/api/templates.py` — şablon liste/upload'a sahiplik filtresi
- `backend/app/api/settings.py` → `provider_manager.py` zinciri: şifreli API key decrypt → provider config
- Token güvenliğini iyileştirme planı (httpOnly cookie migrasyon tasarımı)

**UI hint:** no

**Success Criteria:**
1. Farklı kullanıcı olarak giriş yapıp başka kullanıcının projesine erişim denendiğinde 403 döner
2. Agent WebSocket'e yabancı project_id ile bağlanılamaz
3. Tool executor'da model-supplied project_id parametresi görmezden gelinir
4. Export endpoint'leri cross-project erişimi reddeder
5. Settings'te kaydedilen API key ile AI çağrısı başarılı olur
6. Token storage güvenlik planı belgelenmiş ve uygulanmaya başlanmış

---

## Phase 2: Test Altyapısı

**Goal:** Backend pytest ve frontend Vitest altyapısını kur, kritik path'leri testlerle覆盖 et.

**Requirements:** TEST-01, TEST-02, TEST-03, TEST-04, TEST-05, TEST-06, TEST-07, TEST-08

**Must-haves:**
- `backend/requirements.txt` veya `requirements-dev.txt` → pytest, pytest-asyncio, httpx, pytest-cov
- `backend/tests/conftest.py` → async DB fixture, user/project fixtures
- `backend/tests/test_auth.py` → login, register, JWT decode
- `backend/tests/test_documents_auth.py` → IDOR testleri (SEC-01 test coverage)
- `backend/tests/test_exports_auth.py` → export route auth testleri
- `backend/tests/test_agent_chat.py` → WebSocket endpoint testleri
- `backend/tests/test_extraction_task.py` → Celery task happy/error path
- `frontend/package.json` → vitest, @testing-library/react, jsdom
- `frontend/src/__tests__/` → Login, Layout, AgentChat bileşen testleri
- `npm test` ve `pytest` komutları çalışır durumda

**UI hint:** no

**Success Criteria:**
1. `cd backend && pytest` → auth, documents, exports, agent testleri geçer
2. IDOR testleri açık kapatıldıktan sonra geçer
3. `cd frontend && npm test` → temel bileşen testleri geçer
4. Celery task testleri extraction happy path ve error path'i doğrular
5. Test coverage raporu üretilir (kritik modüllerde %50+ hedef)

---

## Phase 3: CI/CD & Docker

**Goal:** Otomatik test/build pipeline ve production container'ları.

**Requirements:** CI-01, CI-02, CI-03, CI-04, CI-05

**Must-haves:**
- `.github/workflows/ci.yml` → lint + test + build + security audit
- `backend/Dockerfile` → multi-stage production (Python slim, uvicorn)
- `frontend/Dockerfile` → multi-stage (Node build + nginx serve)
- `docker-compose.yml` → production profile (app + db + redis + minio)
- `docker-compose.yml` → dev profile (hot reload, debug)
- `pip-audit` ve `npm audit` CI step'leri
- Health check endpoint'leri container'larda çalışır

**UI hint:** no

**Success Criteria:**
1. `.github/workflows/ci.yml` push/PR'da otomatik çalışır
2. Backend Docker image build eder ve `/api/health` 200 döner
3. Frontend Docker image build eder ve statik dosyalar serve edilir
4. `docker compose --profile production up` tüm servisleri ayağa kaldırır
5. Security audit step'i bilinen açık raporlar

---

## Phase 4: Logging & Rate Limiting

**Goal:** Structured logging ve rate limiting ile observability ve koruma.

**Requirements:** INF-01, INF-02, INF-03

**Must-haves:**
- `backend/requirements.txt` → `structlog` veya `loguru`
- Module-level logger'lar tüm backend modüllerinde
- Request ID middleware (her request'e unique ID)
- Rate limiting: `slowapi` veya middleware ile auth/register endpoint koruması
- AI provider çağrılarında quota/rate limit kontrolü
- Sentry SDK entegrasyonu (backend + frontend)
- Hata durumunda structured log + Sentry event

**UI hint:** partial (Sentry error boundary frontend'de)

**Success Criteria:**
1. Her API log satırında request_id ve kullanıcı_id görünür
2. Login endpoint'ine art arda 10 başarısız istek rate limit'e takılır (429)
3. AI provider hatası structured log olarak kaydedilir
4. Frontend'de beklenmeyen hata Sentry'ye raporlanır
5. Development modunda console log, production'da JSON structured log

---

## Phase 5: Bildirim ve Rol Yönetimi

**Goal:** Kullanıcıları bilgilendirme ve ekip kullanımı için rol sistemi.

**Requirements:** FEAT-01, FEAT-02

**Must-haves:**
- `Notification` SQLAlchemy modeli (user_id, type, message, read, created_at)
- Bildirim API endpoint'leri (list, mark-as-read, count)
- Celery task → e-posta bildirimi (SMTP config)
- Celery task tamamlandığında notification oluştur
- Frontend bildirim merkezi bileşeni (zil ikonu + dropdown)
- `Role` enum veya modeli (admin, editor, viewer)
- `ProjectMember` modeli (user_id, project_id, role)
- Proje bazlı erişim kontrolü middleware/decorator
- Frontend'de rol bazlı UI (viewer düzenleyemez, editor kısıtlı)

**UI hint:** yes (bildirim merkezi, proje paylaşım UI)

**Success Criteria:**
1. Belge işleme tamamlandığında kullanıcı bildirim alır (uygulama içi)
2. SMTP yapılandırıldığında e-posta bildirimi gönderilir
3. Projeye üye eklendiğinde rol bazlı erişim uygulanır
4. Viewer rolündeki kullanıcı belge silemez/düzenleyemez
5. Admin proje ayarlarını yönetebilir, üye rollerini değiştirebilir

---

## Phase 6: Dashboard ve Arama

**Goal:** Veri görünürlüğü ve hızlı erişim.

**Requirements:** FEAT-03, FEAT-04, FEAT-05

**Must-haves:**
- Proje listesinde arama (isim, açıklama)
- Belge listesinde filtreleme (durum, tarih, proje)
- PostgreSQL full-text search ile extracted field araması
- Dashboard sayfası: belge sayısı, işlenen/bekleyen, hata oranı
- AI kullanım istatistikleri (provider bazlı çağrı sayısı)
- AuditLog görünümü (kim neyi değiştirdi, zaman çizelgesi)
- Frontend Dashboard page (`frontend/src/pages/Dashboard.tsx`)

**UI hint:** yes (dashboard sayfası, arama/filtre bileşenleri)

**Success Criteria:**
1. Dashboard'da kullanıcı kendi projelerinin özetini görür
2. Arama kutusu proje ve belge isimlerinde sonuç döner
3. Filtreler (durum, tarih aralığı) belge listesini daraltır
4. AI kullanım paneli provider bazlı istatistik gösterir
5. AuditLog zaman çizelgesi son değişiklikleri listeler

---

## Phase 7: Export ve Şablon Geliştirmeleri

**Goal:** Gelişmiş çıktı formatları ve şablon güvenliği.

**Requirements:** FEAT-06, FEAT-07

**Must-haves:**
- Şablon endpoint'lerinde kullanıcı bazlı filtre (`list_templates` → owner + global)
- Şablon upload'da ownership kaydı
- PDF rapor export (reportlab ile)
- CSV export endpoint (belge verileri için)
- Frontend'de export format seçimi UI
- Şablon önizleme endpoint

**UI hint:** yes (export format seçici, şablon önizleme)

**Success Criteria:**
1. Kullanıcı sadece kendi ve global şablonlarını görür
2. PDF export endpoint çalışır ve indirilebilir dosya döner
3. CSV export tablo verilerini doğru formatta verir
4. Frontend'de kullanıcı export formatı seçebilir
5. Şablon önizleme verisi API'den alınır ve gösterilir

---

*Roadmap created: 2026-04-11*
*7 phases | 27 requirements | Security-first brownfield development roadmap*
