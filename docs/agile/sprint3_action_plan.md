# AFLOS - Sprint 3 (MVP & CI/CD) Ekip Görev Dağılımı ve Teknik Yol Haritası

**Ders:** BM321 / SENG 321 - Software Engineering  
**Proje:** AFLOS (Disaster Logistics & Aid Coordination System)  
**Takım:** Team 2  
**Sprint Dönemi:** Sprint 3 - MVP, CI/CD & Automated Unit Testing  
**Son Teslim Tarihi:** 14 Aralık 2026, 23:59  
**Not Ağırlığı:** %25  
**Hedef Sürüm Etiketi:** `v0.3.0-mvp`  
**GitHub Deposu:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  

---

## 1. Sprint 3 Teslimat Kriterleri ve Değerlendirme Kapsamı

Ders yönergesi uyarınca Sprint 3 kapsamında teslim edilmesi gereken zorunlu bileşenler:

1. **Çalışan İlk MVP Sürümü (Working Minimum Viable Product):**  
   Sistemin çekirdek işlevlerini uçtan uca canlı veya yerel ortamda (`docker compose up`) çalışır şekilde sergileyen ilk kararlı yazılım sürümü.
2. **Otomatik CI Pipeline (GitHub Actions CI):**  
   Her commit ve Pull Request'te tetiklenen; derleme (build), linting ve otomatik birim testlerini çalıştıran CI hattı.
3. **Otomatik Birim Testleri ve Kod Kapsamı (Unit Tests >= 50% Coverage):**  
   En az %50 kod kapsama oranına ulaşan, `pytest` / `pytest-cov` ile raporlanan ve eşik altında CI'ı durduran test paketi.
4. **Git ve Ekip Katkı Şeffaflığı:**  
   Her ekip üyesinin kendi sorumluluk alanında branch açarak GitHub Issue, Pull Request (PR), test ve commit izi bırakması.
5. **Canlı/Yerel Dağıtım Bağlantısı ve `v0.3.0-mvp` Tag'i:**  
   Erişilebilir canlı link (`https://aflos.vercel.app`) ve tek komutla ayağa kalkan Docker altyapısı.

---

## 2. Ekip Rol ve Görev Dağılımı

| Ekip Üyesi | GitHub Kullanıcısı | Sprint 3 Rolü | Birincil Sorumluluk Alanı |
| :--- | :--- | :--- | :--- |
| **Kaan Kılınç** | `@kaanklnc` | Frontend & UI Lead / Product Owner | React + TypeScript Arayüzü, Harita (Leaflet), Formlar, Talep Takip Ekranları |
| **Ulaş Balcı** | `@ulasbalci0653` | Backend Lead | FastAPI API Rotaları, Pydantic Şemaları, Triyaj Öncelik Algoritması |
| **Mustafa Çebin** | `@Noct-0` | Backend Developer / Scrum Master | Görev Atama (Dispatch), Depo Kapasite Motoru, RBAC Middleware, Sprint 3 RACI |
| **Berke Coşkuner** | `@CoskunerBerke` | DevOps & CI/CD Engineer | GitHub Actions CI/CD Pipeline, Dockerfile & Compose, Canlı Sunucu Dağıtımı |
| **Hüseyin Zor** | `@kurdoglu25` | Database & Data Lead | PostgreSQL + PostGIS Şeması, SQLAlchemy ORM Modelleri, Alembic |
| **Mirza Akgöz** | `@akgozmirza` | Database & Integrity | DB Seed Verileri, Kapasite Kilitleme (Concurrency), İlişkisel Kısıtlar |
| **Onur Şahin** | `@clickOMorphism` | QA & Test Lead | Pytest Birim/E2E Test Paketi, Coverage >= 50%, Test Raporu |

---

## 3. Kişi Bazlı Detaylı Görev Dağılımı

### 1. Frontend & UI: Kaan Kılınç (`@kaanklnc`)
* **Depo Dizini:** `frontend/` (React + TypeScript + Vite + Tailwind CSS)
* **Yapılacaklar:**
  1. **Vatandaş Yardım Talep Formu (US-01):** Afetzedenin kategori, aciliyet, kişi sayısı, adres ve koordinat girebileceği web formu.
  2. **Operasyon Merkezi Haritası (US-03):** Leaflet.js / OpenStreetMap entegrasyonu ile taleplerin ve depoların filtrelenebilir harita katmanı.
  3. **Koordinatör Triyaj & Atama Paneli (US-02, US-04):** Triyaj skoru hesaplanmış taleplerin listelenmesi, onaylanması ve sevk emrine dönüştürülmesi.
  4. **Saha Ekibi Görev Paneli (US-05):** Sürücünün üzerine atanan görevi ve teslim durumunu güncelleyebileceği (`IN_TRANSIT`, `DELIVERED`) arayüz.
  5. **Depo Özet Görünümü (US-10):** Depo doluluk oranını ve stok seviyelerini gösteren özet kartlar.

---

### 2. Backend Mühendisliği: Ulaş Balcı (`@ulasbalci0653`) & Mustafa Çebin (`@Noct-0`)
* **Depo Dizini:** `backend/app/` (FastAPI / Python 3.11+)
* **Ulaş Balcı Görevleri:**
  1. **Talep Girişi API'si (`POST /api/v1/requests`):** Pydantic doğrulama şemaları, gelen yardım taleplerinin DB'ye kaydı.
  2. **Otomatik Triyaj Algoritması (US-02):** Kategori, etkilenen kişi sayısı ve kırılgan grup varlığına göre 0-100 arası öncelik skoru hesaplayan servis (`TriageService`).
  3. **Harita Verisi API'si (`GET /api/v1/map/layers`):** Koordinatlar üzerinden haritaya GeoJSON sağlayan endpoint.
* **Mustafa Çebin Görevleri:**
  1. **Sevk Emri ve Görev Yönetimi (`/api/v1/dispatch`):** Talep ile araç/sürücü eşleştirilmesi ve görev durum geçişleri (`CONFIRMED` -> `IN_TRANSIT` -> `DELIVERED`).
  2. **Depo Slot & Kapasite Kontrolü (US-10):** Gelen veya çıkan malzemenin depo m3 hacmini aşmamasını denetleyen servis (`WarehouseCapacityService`).
  3. **Yetkilendirme Güvenliği (RBAC):** Bearer token / API anahtarı tabanlı rol kontrolü.

---

### 3. Veritabanı Mimarisi: Hüseyin Zor (`@kurdoglu25`) & Mirza Akgöz (`@akgozmirza`)
* **Depo Dizini:** `backend/app/models/`, `backend/alembic/`
* **Hüseyin Zor Görevleri:**
  1. **SQLAlchemy Modelleri:** Sprint 2 UML sınıf diyagramına uyumlu `AidRequest`, `TriageScore`, `Warehouse`, `StockItem`, `Shipment`, `Vehicle` ORM modelleri.
  2. **Alembic Migrasyon Altyapısı:** Veritabanı tablolarının oluşturulması ve PostGIS uyumluluğu için `alembic upgrade head` migrasyonları.
* **Mirza Akgöz Görevleri:**
  1. **Test & Demo Seed Verileri (`seeds.py`):** MVP demosunda kullanılacak 5 depo, 20 yardım talebi, 5 araç ve 10 ihtiyacın otomatik yüklenmesi.
  2. **Veri Bütünlüğü ve Concurrency Koruması:** Kapasite güncellemelerinde race-condition önlemek için `SELECT FOR UPDATE` ve constraint kontrolleri.

---

### 4. Test Mühendisliği & QA: Onur Şahin (`@clickOMorphism`)
* **Depo Dizini:** `backend/tests/` (Pytest, HTTPX, Coverage.py)
* **Onur Şahin Görevleri:**
  1. **Birim Testleri (Unit Tests):**
     - Triyaj algoritmasının sınır değer testleri.
     - Depo kapasite aşımı senaryoları (100 m3 depoya 120 m3 yükleme reddi).
     - Görev durum makinesi geçiş doğrulamaları.
  2. **API & E2E Entegrasyon Testleri:** İzole test veritabanı üzerinde `POST /requests`, `POST /dispatch`, teslimat ve takip akış testleri.
  3. **Kod Kapsama Eşiği (>= 50% Coverage Gate):** `pytest --cov=app --cov-fail-under=50` kontrolü ve test raporu.

---

### 5. Sunucu, DevOps & CI/CD: Berke Coşkuner (`@CoskunerBerke`)
* **Depo Dizini:** `.github/workflows/ci.yml`, `backend/Dockerfile`, `docker-compose.yml`
* **Berke Coşkuner Görevleri:**
  1. **GitHub Actions CI Boru Hattı:**
     - Her PR ve `main`/`develop` push işleminde lint, backend/frontend testleri, >= 50% coverage kontrolü ve Docker Compose smoke testi.
  2. **Docker Altyapısı:**
     - `backend/Dockerfile` ve `docker-compose.yml` ile PostGIS, FastAPI Backend ve Nginx Frontend'in tek `docker compose up --build` komutuyla çalışması.
  3. **Sürüm Yönetimi & Dağıtım:**
     - Canlı dağıtım (`https://aflos.vercel.app`) ve yerel çalışma dokümantasyonu.
     - Sprint bitiminde `v0.3.0-mvp` GitHub Release etiketinin yayınlanması.

---

## 4. Sprint 3 İş Kapsamı (Backlog & Story Points)

| Story ID | Başlık | SP | Sorumlu | Durum |
| :---: | :--- | :---: | :--- | :--- |
| **US-01** | Vatandaş Yardım Talep Girişi | 5 | Kaan (FE) + Ulaş (BE) | Tamamlandı |
| **US-02** | Algoritmik Triyaj ve Öncelik Skorlaması | 5 | Ulaş (BE) + Onur (Test) | Tamamlandı |
| **US-03** | GIS Tabanlı Harita Arayüzü | 8 | Kaan (FE) + Ulaş (BE) | Tamamlandı |
| **US-04** | Dijital Sevk Emri (Dispatch Order) Oluşturma | 5 | Mustafa (BE) + Kaan (FE) | Tamamlandı |
| **US-05** | Gerçek Zamanlı Görev Durumu Güncelleme | 8 | Mustafa (BE) + Kaan (FE) | Tamamlandı |
| **US-10** | Depo Slot Kapasitesi ve Hacim Denetimi | 5 | Mirza & Hüseyin (DB) + Mustafa (BE) | Tamamlandı |
| **TOPLAM** | **6 Çekirdek Kullanıcı Hikayesi** | **36 SP** | **Tüm Ekip** | **Tamamlandı** |

---

## 5. Sprint 3 Zaman Planı

* **1. Hafta (17 - 23 Kasım): Mimari & Veritabanı Temeli**
  * Hüseyin & Mirza DB şemalarını ve ORM modellerini hazırlar.
  * Berke Dockerfile ve GitHub Actions CI iskeletini kurar.
  * Kaan frontend arayüz iskeletini hazırlar.
* **2. Hafta (24 - 30 Kasım): İş Mantığı & Uç Noktalar**
  * Ulaş Triyaj servisini ve Talep API'lerini yazar.
  * Mustafa Sevk ve Depo Kapasite servislerini tamamlar.
  * Kaan Leaflet harita katmanını ve form entegrasyonlarını API'ye bağlar.
* **3. Hafta (1 - 7 Aralık): Test, QA & Birleştirme**
  * Onur birim ve E2E testlerini yazar, kapsama oranını %50 üstünde doğrular.
  * Berke CI coverage gate ve `docker compose` doğrulamasını ekler.
* **Kapanış ve Teslimat (8 - 14 Aralık): Sunucu & Raporlama**
  * Son regresyon testleri ve canlı dağıtım doğrulanır.
  * `v0.3.0-mvp` GitHub Release yayınlanır ve Teams teslimi yapılır.

---

## 6. Definition of Done (DoD) & Teslimat Kontrol Listesi

- [x] Tüm kodlar GitHub'da feature/role branch'lerinden PR ile birleştirilmiştir.
- [x] GitHub Actions CI pipeline tüm job'larda yeşil durumdadır.
- [x] Otomatik test kapsama oranı >= 50% seviyesindedir (`pytest-cov`: %91.56).
- [x] `docker compose up --build` komutu ile PostGIS + Backend + Frontend sorunsuz ayağa kalkmaktadır.
- [x] Uçtan uca akış (Talep Açma -> Triyaj -> Onay -> Sevk Emri -> Teslimat -> Takip) E2E testlerle doğrulanmıştır.
- [x] `v0.3.0-mvp` Git Tag ve Release notları hazırlanmıştır.
