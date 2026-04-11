# Belgeİşlem Platformu — Geliştirme ve Production Hazırlık

## What This Is

FastAPI (Python) + React (TypeScript/Vite) tabanlı bir belge işleme ve AI ajan platformu. Kullanıcılar proje oluşturur, belge (PDF, Word, Excel vb.) yükler, AI sağlayıcılarıyla (Claude, OpenAI, Gemini, Qwen, Ollama) belgelerden veri çıkarır, Excel/şablon raporlar üretir ve WebSocket üzerinden AI ajanıyla belgelerle sohbet eder. Mevcut kod tabanı temel işlevselliğe sahip ancak güvenlik açıkları, test eksikliği ve production hazırlığı konusunda önemli boşluklar içeriyor. Bu proje bu boşlukları kapatıp ürünü production-ready hale getirmeyi hedefliyor.

## Core Value

Kullanıcılar belgelerini yükleyip AI ile otomatik veri çıkarabilmeli, güvenli bir şekilde yönetebilmeli ve çıktı üretebilmeli — bu temel akış kesintisiz ve güvenli çalışmalı.

## Requirements

### Validated

(None yet — mevcut kod tabanı temel işlevleri sağlıyor ama henüz test/şhip edilmemiş)

### Active

- [ ] Tüm API route'larında sahiplik (owner_id) doğrulaması (IDOR koruması)
- [ ] Agent WebSocket ve tool executor'da proje kapsamı doğrulaması
- [ ] Tool parametrelerinde project_id override engelleme
- [ ] JWT auth: cookie tabanlı veya güvenli token taşıma
- [ ] Backend test altyapısı (pytest + async + coverage)
- [ ] Frontend test altyapısı (Vitest + Testing Library)
- [ ] CI/CD pipeline (lint, test, build, security audit)
- [ ] Structured logging (request ID, kullanıcı, hata izleme)
- [ ] Rate limiting (auth, register, AI çağrıları)
- [ ] Dockerfile ve production deployment hazırlığı
- [ ] Bildirim sistemi (işlem tamamlandı, hata bildirimleri)
- [ ] Rol ve izin yönetimi (admin, editor, viewer)
- [ ] Arama ve filtreleme (belgeler, projeler, alanlar)
- [ ] Dashboard ve analitik (kullanım istatistikleri)
- [ ] AuditLog aktif kullanımı ve değişiklik geçmişi
- [ ] Şablon güvenliği (kullanıcı bazlı erişim)
- [ ] Dışa aktarma seçenekleri (PDF, CSV rapor)
- [ ] Kullanıcı API anahtarlarının aktif olarak kullanılması (settings'te kaydedilen ama kullanılmayan key'ler)

### Out of Scope

- [Mobil uygulama] — Web-first, mobil responsive yeterli
- [OAuth/Sosyal giriş] — Email/şifre yeterli v1 için
- [Video işleme] — Belge odaklı platform, video dışarıda
- [Gerçek zamanlı sohbet] — WebSocket agent yeterli

## Context

**Mevcut mimari:** Monorepo — FastAPI JSON/WebSocket backend + React Vite SPA frontend. PostgreSQL, Redis (Celery), MinIO (S3-compatible storage). AI sağlayıcılar pluggable (Claude, OpenAI, Gemini, Qwen, Ollama). Celery worker'larla arka plan belge işleme.

**Bilinen sorunlar:** CONCERNS.md'de detaylı listelenmiş — IDOR açıkları, kullanılmayan API anahtarları, stub extraction işlevleri, sessiz hata yolları, JWT query param güvenlik riski, localStorage token riski.

**Test durumu:** Hiç test yok — ne unit ne integration ne E2E.

**CI/CD durumu:** Pipeline yok, deploy manuel.

**Docker:** docker-compose.yml var (Postgres, Redis, MinIO) ama Dockerfile yok.

## Constraints

- **Tech stack**: Python/FastAPI backend + TypeScript/React frontend değiştirilmez
- **Database**: PostgreSQL, async SQLAlchemy
- **AI sağlayıcılar**: Mevcut provider_manager.py yapısı korunur
- **Celery**: Arka plan işleri için Redis-backed Celery devam eder

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Güvenlik önce test | Güvenlik düzeltmeleri testsiz yapılmamalı | — Pending |
| IDOR düzeltmeleri önce | En kritik açık, veri sızıntısı riski | — Pending |
| Test altyapısı güvenlik ile paralel | Güvenli değişiklik için test şart | — Pending |
| CI/CD test sonrası | Testler CI'da çalışmalı | — Pending |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-11 after initialization — brownfield development roadmap*
