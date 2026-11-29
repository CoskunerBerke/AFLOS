# AFLOS — Sprint 3 (MVP & CI/CD) Ekip Görev Dağılımı ve Teknik Yol Haritası

**Ders:** BM321 / SENG 321 — Software Engineering  
**Proje:** AFLOS (Disaster Logistics & Aid Coordination System)  
**Takım:** Team 2  
**Sprint Dönemi:** Sprint 3 — MVP, CI/CD & Automated Unit Testing  
**Son Teslim Tarihi:** 14 Aralık 2026, 23:59  
**Not Ağırlığı:** %25  
**Hedef Sürüm Etiketi:** `v0.3.0-mvp`  
**GitHub Deposu:** [https://github.com/CoskunerBerke/AFLOS](https://github.com/CoskunerBerke/AFLOS)  

---

## 1. Sprint 3 Teslimat Kriterleri ve Değerlendirme Kapsamı

Ders yönergesi uyarınca Sprint 3 kapsamında eksiksiz teslim edilmesi gereken zorunlu bileşenler:

1. **Çalışan İlk MVP Sürümü (Working Minimum Viable Product):**  
   Sistemin çekirdek işlevlerini uçtan uca (End-to-End) canlı veya yerel ortamda (`docker compose up`) çalışır şekilde sergileyen ilk kararlı yazılım sürümü.
2. **Otomatik CI Pipeline (GitHub Actions CI):**  
   Her commit ve Pull Request'te tetiklenen; kod derleme (build), linting ve otomatik birim testlerini icra eden CI boru hattı.
3. **Otomatik Birim Testleri & Kod Kapsamı (Unit Tests $\ge 50\%$ Coverage):**  
   En az %50 (hedef: %75–%85) kod kapsama oranına ulaşan, `pytest` / `pytest-cov` ile raporlanan ve CI hattını kıran test paketi.
4. **Git ve Ekip Katkı Şeffaflığı:**  
   Her ekip üyesinin kendi sorumluluk alanında bağımsız branch açarak GitHub Issue, Pull Request (PR), test ve commit izi bırakması.
5. **Canlı/Yerel Dağıtım Bağlantısı ve `v0.3.0-mvp` Tag'i:**  
   Erişilebilir sunucu/canlı demo linki veya tek komutla ayağa kalkan Docker altyapısı.

---

## 2. Ekip Rol ve Görev Dağılımı (RACI Matrisi)

| Ekip Üyesi | GitHub Kullanıcısı | Sprint 3 Rolü | Birincil Sorumluluk Alanı |
| :--- | :--- | :--- | :--- |
| **Kaan Kılınç** | `@kaanklnc` | **Frontend & UI Lead** / Product Owner | Next.js/React Arayüzü, Harita (Leaflet), Formlar, Talep Takip Ekranları |
| **Ulaş Balcı** | `@ulasbalci0653` | **Backend Lead** | FastAPI API Rotaları, DTO/Şemalar, Triyaj Öncelik Algoritması |
| **Mustafa Çebin** | `@Noct-0` | **Backend Developer** | Görev Atama (Dispatch), Depo Giriş-Çıkış/Kapasite Motoru, RBAC Middleware |
| **Berke Coşkuner** | `@CoskunerBerke` | **DevOps & Sunucu** / Scrum Master | GitHub Actions CI/CD Pipeline, Dockerfile & Compose, Sunucu Dağıtımı |
| **Hüseyin Zor** | `@kurdoglu25` | **Database & Data Lead** | PostgreSQL + PostGIS Şeması, SQLAlchemy ORM Modelleri, Alembic |
| **Mirza Akgöz** | `@akgozmirza` | **Database & Integrity** | DB Seed Verileri, Kapasite Kilitleme (Concurrency), İlişkisel Kısıtlar |
| **Onur Şahin** | `@clickOMorphism` | **QA & Test Lead** | Pytest Test Paketi, Coverage $\ge 50\%$, CI Test Entegrasyonu, Mocking |

---

## 3. Kişi Bazlı Detaylı Görev Dağılımı

### 🎨 1. Frontend & UI: Kaan Kılınç (`@kaanklnc`)
* **Depo Dizini:** `frontend/` (Next.js / TypeScript veya React + Tailwind CSS)
* **Yapılacaklar:**
  1. **Vatandaş Yardım Talep Formu (US-01):** Afetzedenin kategori, aciliyet, kişi sayısı, adres ve koordinat girebileceği mobil uyumlu web formu.
  2. **Operasyon Merkezi Haritası (US-03):** Açık kaynaklı Leaflet.js / OpenStreetMap entegrasyonu ile taleplerin (kırmızı: kritik, turuncu: acil) ve depoların filtrelenebilir harita katmanı.
  3. **Koordinatör Triyaj & Atama Paneli (US-02, US-04):** Triyaj skoru hesaplanmış taleplerin listelenmesi, onaylanması ve tek tıkla sevk emrine (Dispatch Order) dönüştürülmesi.
  4. **Saha Ekibi Görev Paneli (US-05):** Sürücünün üzerine atanan görevi, rota özetini ve teslim durumunu güncelleyebileceği (`EN_ROUTE`, `DELIVERED`) sade arayüz.
  5. **Depo Özet Görünümü (US-10):** Depo doluluk oranını (% bar) ve stok seviyelerini gösteren salt-okunur özet kartlar.

---

### ⚙️ 2. Backend Mühendisliği: Ulaş Balcı (`@ulasbalci0653`) & Mustafa Çebin (`@Noct-0`)
* **Depo Dizini:** `backend/app/` (FastAPI / Python 3.11+)
* **Ulaş Balcı Görevleri:**
  1. **Talep Girişi API'si (`POST /api/v1/requests`):** Pydantic doğrulama şemaları, gelen yardım taleplerinin DB'ye kaydı.
  2. **Otomatik Triyaj Algoritması (US-02):** Kategori (`MEDICAL`, `SEARCH_AND_RESCUE`, `SHELTER`, `WATER`), etkilenen kişi sayısı ve kırılgan grup varlığına göre $0–100$ arası öncelik skoru hesaplayan deterministik servis (`TriageService`).
  3. **Harita Verisi API'si (`GET /api/v1/map/layers`):** PostGIS koordinatları üzerinden haritaya GeoJSON veya filtrelenmiş nokta sağlayan hafif endpoint.
* **Mustafa Çebin Görevleri:**
  1. **Sevk Emri ve Görev Yönetimi (`/api/v1/dispatch`):** Talep ile uygun araç/sürücünün eşleştirilmesi ve görev durum geçişleri (`ASSIGNED` $\rightarrow$ `IN_TRANSIT` $\rightarrow$ `DELIVERED`).
  2. **Depo Slot & Kapasite Kontrolü (US-10):** Yeni gelen veya çıkan malzemenin depo $m^3$ hacmini aşıp aşmadığını denetleyen iş mantığı (`WarehouseCapacityService`).
  3. **Yetkilendirme Güvenliği (RBAC):** `Bearer` token / API anahtarı tabanlı rol kontrolü (Koordinatör, Sürücü, Saha Görevlisi).

---

### 🗄️ 3. Veritabanı Mimarisi: Hüseyin Zor (`@kurdoglu25`) & Mirza Akgöz (`@akgozmirza`)
* **Depo Dizini:** `backend/app/models/`, `backend/alembic/`
* **Hüseyin Zor Görevleri:**
  1. **SQLAlchemy Modelleri:** Sprint 2'de hazırlanan UML sınıf diyagramına birebir sadık kalarak `AidRequest`, `TriageScore`, `Warehouse`, `InventoryItem`, `DispatchOrder`, `Vehicle` ORM modellerinin yazılması.
  2. **Alembic Migrasyon Altyapısı:** Veritabanı tablolarının sıfırdan oluşturulması için `alembic revision --autogenerate` ve `alembic upgrade head` scriptlerinin hazırlanması.
* **Mirza Akgöz Görevleri:**
  1. **Test & Demo Seed Verileri (`seeds.py`):** MVP demosunda kullanılmak üzere örnek 5 depo, 20 yardım talebi, 5 araç ve 10 afetzede ihtiyacının otomatik yüklenmesi.
  2. **Veri Bütünlüğü ve Concurrency Koruması:** Depo kapasite güncellemelerinde race-condition oluşmaması için veritabanı seviyesinde `SELECT FOR UPDATE` veya atomic constraint uygulanması.

---

### 🧪 4. Test Mühendisliği & QA: Onur Şahin (`@clickOMorphism`)
* **Depo Dizini:** `backend/tests/` (Pytest, HTTPX, Coverage.py)
* **Onur Şahin Görevleri:**
  1. **Birim Testleri (Unit Tests):**
     - Triyaj algoritmasının sınır değer testleri (bebek/yaşlı varlığında puan artışı, tekil su talebinde düşük öncelik doğrulama).
     - Depo kapasite aşımı senaryoları ($100\,m^3$ depoya $120\,m^3$ yükleme reddi).
     - Görev durum makinesi geçiş doğrulamaları (`PENDING` öncesi `DELIVERED` olamaz).
  2. **API Entegrasyon Testleri:** Mock DB (`sqlite:///:memory:` veya test Postgres konteyneri) üzerinde `POST /requests`, `GET /dispatch` akış testleri.
  3. **Kod Kapsama Eşiği ($\ge 50\%$ Coverage Gate):** `pytest --cov=app --cov-fail-under=50` komutunun testleri %50 altında kalınca başarısız sayacak şekilde yapılandırılması.

---

### 🚀 5. Sunucu, DevOps & CI/CD: Berke Coşkuner (`@CoskunerBerke`)
* **Depo Dizini:** `.github/workflows/ci.yml`, `Dockerfile`, `docker-compose.yml`
* **Berke Coşkuner Görevleri:**
  1. **GitHub Actions CI Boru Hattı:**
     - Her PR ve `main`/`develop` push işleminde: Lint (`flake8`/`black`), Test icrası (`pytest`), Coverage raporu kontrolü.
     - Test başarısızsa PR merge'ünün engellenmesi.
  2. **Docker Altyapısı:**
     - `backend/Dockerfile` ve `frontend/Dockerfile` üretimi.
     - `docker-compose.yml` ile PostgreSQL + PostGIS, Backend (FastAPI) ve Frontend'in tek bir `docker compose up --build` komutuyla ayakta kalabilmesi.
  3. **Sürüm Yönetimi & Dağıtım:**
     - Kodun canlı bir ortama (Render / Railway / Fly.io / AWS EC2) dağıtımı veya net yerel çalışma yönergeleri.
     - Sprint bitiminde `v0.3.0-mvp` GitHub Release etiketinin basılması.

---

## 4. Sprint 3 İş Kapsamı (Backlog & Story Points)

MVP için Sprint 2'de tanımlanmış **Must-Have** niteliğindeki 6 kullanıcı hikayesi hedeflenmiştir:

| Story ID | Başlık | SP | Sorumlu | Teslimat Durumu |
| :---: | :--- | :---: | :--- | :---: |
| **US-01** | Vatandaş Yardım Talep Girişi | 5 | Kaan (FE) + Ulaş (BE) | MVP Hedefi |
| **US-02** | Algoritmik Triyaj ve Öncelik Skorlaması | 5 | Ulaş (BE) + Onur (Test) | MVP Hedefi |
| **US-03** | GIS Tabanlı Harita Arayüzü | 8 | Kaan (FE) + Ulaş (BE) | MVP Hedefi |
| **US-04** | Dijital Sevk Emri (Dispatch Order) Oluşturma | 5 | Mustafa (BE) + Kaan (FE) | MVP Hedefi |
| **US-05** | Gerçek Zamanlı Görev Durumu Güncelleme | 8 | Mustafa (BE) + Kaan (FE) | MVP Hedefi |
| **US-10** | Depo Slot Kapasitesi ve Hacim Denetimi | 5 | Mirza & Hüseyin (DB) + Mustafa (BE) | MVP Hedefi |
| **TOPLAM** | **6 Çekirdek Kullanıcı Hikayesi** | **36 SP** | **Tüm Ekip** | **Sprint 3 Kapsamı** |

---

## 5. Sprint 3 Zaman Planı (3 Haftalık Sprint Takvimi)

* **1. Hafta (17 – 23 Kasım): Mimari & Veritabanı Temeli**
  * Hüseyin & Mirza DB şemalarını ve ORM modellerini tamamlar.
  * Berke Dockerfile ve ilk GitHub Actions CI pipeline iskeletini kurar.
  * Kaan Next.js/React arayüz iskeletini ve sayfa yönlendirmelerini hazırlar.
* **2. Hafta (24 – 30 Kasım): İş Mantığı & Uç Noktalar**
  * Ulaş Triyaj servisini ve Talep API'lerini yazar.
  * Mustafa Sevk ve Depo Kapasite servislerini tamamlar.
  * Kaan Leaflet harita katmanını ve form entegrasyonlarını API'ye bağlar.
* **3. Hafta (1 – 7 Aralık): Test, QA & Birleştirme**
  * Onur tüm birim testlerini yazar, kapsama oranını en az %50'ye (%75 hedef) çıkarır.
  * Berke CI pipeline'ında coverage gate'i devreye sokar, `docker compose` stabilizasyonunu test eder.
* **Kapanış ve Teslimat (8 – 14 Aralık): Sunucu & Raporlama**
  * Sistemin son regresyon testleri icra edilir.
  * Canlı demo / sunucu ortamı ayağa kaldırılır.
  * `v0.3.0-mvp` GitHub Release etiketi basılır.
  * 14 Aralık 23:59 Teams teslim formu doldurulur.

---

## 6. Definition of Done (DoD) & Teslimat Kontrol Listesi

- [ ] Tüm kodlar GitHub'da `feature/...` branch'lerinden `develop` dalına PR ile geçmiştir.
- [ ] GitHub Actions CI pipeline yeşil (başarılı) durumdadır.
- [ ] Otomatik test kapsama oranı $\ge \%50$ seviyesindedir (`pytest-cov`).
- [ ] `docker compose up --build` komutu ile sistem sıfırdan sorunsuz ayağa kalkmaktadır.
- [ ] En az 1 tam döngü (Talep Açma $\rightarrow$ Triyaj $\rightarrow$ Depo Kontrolü $\rightarrow$ Sevk Emri $\rightarrow$ Teslimat) çalışmaktadır.
- [ ] `v0.3.0-mvp` Git Tag'i oluşturulmuş ve release notları eklenmiştir.
