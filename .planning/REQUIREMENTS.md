# Requirements: Belgeİşlem Platformu — Geliştirme ve Production Hazırlık

**Defined:** 2026-04-11
**Core Value:** Kullanıcılar belgelerini yükleyip AI ile otomatik veri çıkarabilmeli, güvenli bir şekilde yönetebilmeli ve çıktı üretebilmeli — bu temel akış kesintisiz ve güvenli çalışmalı.

## v1 Requirements

### Security

- [ ] **SEC-01**: Tüm document route'larında proje sahiplik (owner_id) doğrulaması yapılır
- [ ] **SEC-02**: Agent WebSocket bağlantısında proje sahiplik doğrulaması yapılır
- [ ] **SEC-03**: Tool executor'da session project_id dışında project_id parametresi kullanılamaz
- [ ] **SEC-04**: Export route'larında proje sahiplik doğrulaması yapılır
- [ ] **SEC-05**: Kullanıcı API anahtarları (settings'te kaydedilen) decryption sonrası AI provider'lara aktarılır
- [ ] **SEC-06**: Token storage güvenli hale getirilir (httpOnly cookie veya güvenli alternatif)

### Testing

- [ ] **TEST-01**: Backend pytest altyapısı kurulur (pytest-asyncio, httpx, fixtures)
- [ ] **TEST-02**: Auth route'ları için test suite yazılır (login, register, JWT)
- [ ] **TEST-03**: IDOR testleri: çapraz kullanıcı erişim denemeleri test edilir
- [ ] **TEST-04**: Document ve export route'ları için API testleri yazılır
- [ ] **TEST-05**: Agent WebSocket endpoint testleri yazılır
- [ ] **TEST-06**: Frontend Vitest + Testing Library altyapısı kurulur
- [ ] **TEST-07**: Kritik frontend bileşenleri test edilir (Login, Layout, AgentChat)
- [ ] **TEST-08**: Celery worker task testleri yazılır (process_document_task)

### CI/CD & DevOps

- [ ] **CI-01**: GitHub Actions pipeline oluşturulur (lint + test + build)
- [ ] **CI-02**: pip-audit ve npm audit otomatik güvenlik taraması eklenir
- [ ] **CI-03**: Backend Dockerfile oluşturulur (production-ready multi-stage)
- [ ] **CI-04**: Frontend Dockerfile oluşturulur (Vite build + nginx)
- [ ] **CI-05**: docker-compose.yml production profile'a güncellenir

### Infrastructure

- [ ] **INF-01**: Structured logging eklenir (request ID, kullanıcı ID, hata takibi)
- [ ] **INF-02**: Rate limiting eklenir (auth endpoints, AI çağrıları)
- [ ] **INF-03**: Sentry veya benzeri hata izleme entegrasyonu

### Features

- [ ] **FEAT-01**: Bildirim sistemi (Celery'den e-posta + uygulama içi bildirimler)
- [ ] **FEAT-02**: Rol ve izin yönetimi (admin, editor, viewer)
- [ ] **FEAT-03**: Proje ve belge arama + filtreleme
- [ ] **FEAT-04**: Dashboard ve analitik (belge sayısı, hata oranları, AI kullanımı)
- [ ] **FEAT-05**: AuditLog aktif kullanımı ve değişiklik geçmişi görünümü
- [ ] **FEAT-06**: Şablon erişim kontrolü (kullanıcı bazlı)
- [ ] **FEAT-07**: Ek export formatları (PDF rapor, CSV)

## v2 Requirements

### Notifications

- **NOTF-01**: Webhook entegrasyonu (dış sistemlere otomatik bildirim)
- **NOTF-02**: Push notification (tarayıcı)

### Integrations

- **INT-01**: OAuth2/Social login (Google, GitHub)
- **INT-02**: SSO / SAML kurumsal entegrasyon
- **INT-03**: Zapier/webhook ile dış otomasyon

### Advanced Features

- **ADV-01**: Belge versiyonlama
- **ADV-02**: Geri alma (undo) mekanizması
- **ADV-03**: OCR desteği (Tesseract/cloud vision)
- **ADV-04**: Toplu işlem kuyruğu önceliklendirme
- **ADV-05**: Mobil responsive iyileştirmeleri

## Out of Scope

| Feature | Reason |
|---------|--------|
| Mobil uygulama (native) | Web-first stratejisi, responsive yeterli |
| Video işleme | Belge odaklı platform |
| Gerçek zamanlı çoklu kullanıcı düzenleme | Karmaşıklık, v1 için gerekli değil |
| Özel LLM fine-tuning | Mevcut provider layer yeterli |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| SEC-01 | Phase 1 | Pending |
| SEC-02 | Phase 1 | Pending |
| SEC-03 | Phase 1 | Pending |
| SEC-04 | Phase 1 | Pending |
| SEC-05 | Phase 1 | Pending |
| SEC-06 | Phase 1 | Pending |
| TEST-01 | Phase 2 | Pending |
| TEST-02 | Phase 2 | Pending |
| TEST-03 | Phase 2 | Pending |
| TEST-04 | Phase 2 | Pending |
| TEST-05 | Phase 2 | Pending |
| TEST-06 | Phase 2 | Pending |
| TEST-07 | Phase 2 | Pending |
| TEST-08 | Phase 2 | Pending |
| CI-01 | Phase 3 | Pending |
| CI-02 | Phase 3 | Pending |
| CI-03 | Phase 3 | Pending |
| CI-04 | Phase 3 | Pending |
| CI-05 | Phase 3 | Pending |
| INF-01 | Phase 4 | Pending |
| INF-02 | Phase 4 | Pending |
| INF-03 | Phase 4 | Pending |
| FEAT-01 | Phase 5 | Pending |
| FEAT-02 | Phase 5 | Pending |
| FEAT-03 | Phase 6 | Pending |
| FEAT-04 | Phase 6 | Pending |
| FEAT-05 | Phase 6 | Pending |
| FEAT-06 | Phase 7 | Pending |
| FEAT-07 | Phase 7 | Pending |

**Coverage:**
- v1 requirements: 27 total
- Mapped to phases: 27
- Unmapped: 0 ✓

---
*Requirements defined: 2026-04-11*
*Last updated: 2026-04-11 after initial definition*
