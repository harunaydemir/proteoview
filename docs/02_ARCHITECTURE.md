# Sistem Mimarisi ve Tasarım — ProteoView

## Sistem Mimarisi

ProteoView, tek bir Docker konteynerinde çalışan monolitik bir FastAPI uygulamasıdır. Aynı süreç hem JSON API'yi hem de arayüz dosyalarını (statik HTML sayfası, JS ve CSS) sunar. Biyoinformatik hesapları, HTTP ve veritabanından bağımsız saf Python servisleri olarak yazılır; böylece bağımsız olarak birim testi yapılabilir.

### Bileşen Diyagramı

```mermaid
flowchart LR
    subgraph Client["Tarayıcı"]
        UI["HTML + Vanilla JS"]
        V3D["3Dmol.js<br/>3B görüntüleyici"]
        PLT["Plotly.js<br/>Ramachandran / temas haritası"]
    end

    subgraph Server["Docker Konteyneri (Render)"]
        API["FastAPI Routers<br/>health, structures, analysis, comparisons"]
        SVC["Servis Katmanı<br/>Biopython + NumPy"]
        RC["RCSB İstemcisi<br/>httpx"]
        CRUD["crud.py<br/>SQLAlchemy"]
        DB[("SQLite")]
    end

    RCSB["RCSB PDB<br/>files.rcsb.org"]

    UI --> API
    UI --- V3D
    UI --- PLT
    API --> SVC
    API --> RC
    API --> CRUD
    CRUD --> DB
    RC -->|"HTTPS, 10 sn zaman aşımı"| RCSB
```

### Katmanlar ve Sorumluluklar

| Katman | Dosyalar | Sorumluluk | Bağımlılık kuralı |
|---|---|---|---|
| Sunum (HTTP) | `src/routers/*` | İstek doğrulama, oturum çerezi, servis/CRUD çağrılarını koordine etme, yanıt şemaları | Servis ve CRUD'u çağırır |
| İş mantığı | `src/services/*` | PDB ayrıştırma, Ramachandran, temas haritası, SASA, dizi hizalama, süperpozisyon/RMSD | FastAPI ve SQLAlchemy'yi **import etmez** |
| Dış servis | `src/services/rcsb_client.py` | RCSB'den PDB metni indirme, ID doğrulama, zaman aşımı | Yalnızca httpx |
| Veri erişimi | `src/models.py`, `src/crud.py`, `src/db.py` | Kalıcılık ve oturum filtresi | Servisleri import etmez |
| Arayüz | `src/templates/`, `src/static/` | 3B görüntüleme, grafikler, form akışları | Yalnızca `/api/*` uçlarını çağırır |

Biyoinformatik hesapları CPU-yoğun ve kısa sürelidir (tipik yapılarda saniyenin altı–birkaç saniye). Bu nedenle ayrı bir iş kuyruğu yerine senkron `def` endpoint'leri kullanılır; FastAPI bunları thread havuzunda çalıştırır. Sonuçlar şimdilik her istekte yeniden hesaplanır (önbellek yok); MVP boyutundaki yapılarda bu saniyenin altında sürer.

### Dağıtım ve CI/CD

```mermaid
flowchart LR
    DEV["Geliştirici<br/>feature/* dalı"] -->|"Pull Request"| GH["GitHub<br/>public repo"]
    GH --> CI["GitHub Actions<br/>ruff + pytest + docker build"]
    CI -->|"yeşil + onay"| MAIN["main dalı"]
    MAIN -->|"otomatik dağıtım"| RND["Render Web Service<br/>Docker"]
    RND --> LIVE["Canlı URL<br/>proteoview.onrender.com/health"]
```

- Konteyner, `PORT` ortam değişkenini dinler (`uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}`).
- Yerelde tek komut: `docker compose up --build`.
- Yapılandırma yalnızca ortam değişkenleriyle yapılır (`.env.example` şablonudur): `APP_ENV`, `DATABASE_URL`, `MAX_UPLOAD_MB`, `RCSB_BASE_URL`, `RCSB_TIMEOUT_SECONDS`, `LOG_LEVEL`, `SESSION_COOKIE_NAME`.

### Örnek Akış: Yapı Karşılaştırma

```mermaid
sequenceDiagram
    actor U as Kullanıcı
    participant UI as Tarayıcı JS
    participant API as FastAPI comparisons
    participant SVC as superposition.py
    participant DB as SQLite

    U->>UI: A ve B yapılarını seçer, Karşılaştır
    UI->>API: POST /api/comparisons (structure_a_id, structure_b_id)
    API->>DB: Yapıları getir (oturum filtresi)
    DB-->>API: PDB metinleri
    API->>SVC: superimpose(a, b, chain_a, chain_b)
    SVC->>SVC: Zincir dizilerini hizala (PairwiseAligner)
    SVC->>SVC: Eşleşen Cα çiftlerini seç
    alt eşleşen kalıntı < 10 veya özdeşlik < 0.30
        SVC-->>API: SequencesNotSimilarError
        API-->>UI: 422 SEQUENCES_NOT_SIMILAR
    else başarılı
        SVC->>SVC: Superimposer (Kabsch) ile RMSD
        SVC-->>API: rmsd, rotasyon, öteleme, özdeşlik
        API->>DB: comparisons kaydı
        API-->>UI: 201 (id, rmsd_angstrom, aligned_residues)
        UI->>API: GET /api/comparisons/id/pdb
        API-->>UI: Hizalanmış B yapısı (PDB metni)
        UI-->>U: 3B üst üste bindirme + RMSD
    end
```

**Hesaplama ayrıntıları**

- **Ramachandran:** `Bio.PDB.PPBuilder` ile peptit zincirleri, φ/ψ açıları derece cinsinden. Sınıflandırma, `ramachandran.py` içindeki sabitlerde tanımlı **basitleştirilmiş bölgelerle** (β, α-sağ, α-sol) yapılır; MolProbity eşdeğeri değildir. Glisin "aykırı" sayılmaz.
- **Temas haritası:** Cα–Cα mesafeleri NumPy ile hesaplanır; eşik altındaki çiftler **seyrek liste** olarak döner (`i`, `j`, `distance_angstrom`).
- **SASA:** `Bio.PDB.SASA.ShrakeRupley` (küre başına 100 nokta, varsayılan prob 1,4 Å) ile kalıntı düzeyinde hesaplanır. Hesaba ilk modelin yalnızca standart amino asit kalıntıları girer (su, ligand, iyon hariç). Zincir seçilince diğer zincirler yüzeyi örtmeye devam eder, yalnızca seçilen zincirin kalıntıları döner. Toplam, yuvarlanmış kalıntı değerlerinin toplamıdır. Prob büyüdükçe toplam her zaman artmaz: küçük prob girintilere girebildiği için proteinde toplam alan bir noktaya kadar azalabilir (1CRN'de 0,5 Å → 3545 Å², 1,4 Å → 2976 Å², 3,0 Å → 3442 Å²).
- **Karşılaştırma:** İki zincirin dizisi `PairwiseAligner` (global, BLOSUM62) ile hizalanır; her iki tarafta da Cα bulunan eşleşmiş çiftler seçilir; `Bio.PDB.Superimposer` (Kabsch) ile RMSD hesaplanır. Dizi özdeşliği = özdeş eşleşme sayısı / kısa dizinin uzunluğu.

### Hata Yönetimi ve Gözlemlenebilirlik

- Servisler alan istisnaları (`src/errors.py`) fırlatır; `main.py` bunları `{"detail": {"code": "...", "message": "..."}}` biçimine çevirir. FastAPI doğrulama hataları da aynı biçimde `VALIDATION_ERROR` koduyla döner. Beklenmeyen hatalar FastAPI'nin varsayılan `500` yanıtını verir; ayrıntı yalnızca sunucu günlüğüne yazılır.
- Alan ve doğrulama hataları `WARNING`, açılış ve tohumlama bilgileri `INFO` düzeyinde stdout'a yazılır; istek bazlı erişim kayıtlarını Uvicorn üretir (Render panelinden izlenir).
- `GET /health`: süreç ve veritabanı erişimini kontrol eder; sağlıklıysa `200`, DB'ye ulaşılamıyorsa `503`. Yanıt gövdesi `status`, `service`, `version` ve `database` alanlarını içerir.

### Güvenlik

- Sır yok: yapılandırma ortam değişkeninden okunur; `.env` repoda bulunmaz.
- PDB ID `^[0-9][A-Za-z0-9]{3}$` ile doğrulanır; RCSB'ye yalnızca sabit tabanlı URL ile gidilir.
- Yükleme boyutu sınırlıdır (`MAX_UPLOAD_MB`, varsayılan 5); dosya içeriği ayrıştırılıp doğrulanmadan kaydedilmez.
- Oturum çerezi `HttpOnly`, `SameSite=Lax`, üretimde `Secure`. Yapılar yalnızca sahibi oturuma görünür; gömülü örnekler herkese salt-okunurdur.
- Konteyner root olmayan kullanıcıyla çalışır.

### Dizin Yapısı (`src/`)

```text
src/
├── main.py            # create_app(), lifespan (tablo oluşturma + tohumlama), router kayıtları, hata yakalayıcılar
├── config.py          # pydantic-settings (ortam değişkenleri)
├── db.py              # Database sınıfı: engine, oturum fabrikası, tablo oluşturma
├── models.py          # structures, chains, comparisons
├── schemas.py         # Pydantic şemaları
├── errors.py          # alan istisnaları ve hata kodları
├── crud.py            # veri erişimi
├── deps.py            # DB oturumu ve anonim oturum çerezi bağımlılıkları
├── seed.py            # gömülü örneklerin (1CRN) tohumlanması
├── routers/           # structures.py, analysis.py, comparisons.py, samples.py
├── services/          # pdb_parser, rcsb_client, ramachandran, contact_map, superposition
├── templates/index.html
├── static/            # js/app.js, css/app.css
└── data/samples/1CRN.pdb
```

## Veritabanı Şeması (ERD)

```mermaid
erDiagram
    STRUCTURES ||--|{ CHAINS : "içerir"
    STRUCTURES ||--o{ COMPARISONS : "yapı A olarak"
    STRUCTURES ||--o{ COMPARISONS : "yapı B olarak"

    STRUCTURES {
        int id PK
        string session_id "NULL = gömülü örnek, herkese salt-okunur"
        string source "sample, rcsb veya upload"
        string pdb_id "upload için NULL olabilir"
        string name
        string title
        string method
        float resolution_angstrom
        text pdb_text
        string sha256
        int n_chains
        int n_residues
        int n_atoms
        datetime created_at
    }

    CHAINS {
        int id PK
        int structure_id FK
        string chain_id
        int n_residues
        text sequence
    }


    COMPARISONS {
        int id PK
        int structure_a_id FK
        int structure_b_id FK
        string chain_a
        string chain_b
        int aligned_residues
        float sequence_identity
        float rmsd_angstrom
        json rotation_json
        json translation_json
        datetime created_at
    }
```

**Kısıtlar ve notlar**

| Tablo | Kısıt / not |
|---|---|
| `structures` | `UNIQUE(session_id, sha256)` aynı oturumda aynı içeriğin tekrar kaydedilmesini önler. SQLite'ta `NULL` değerler birbirinden farklı sayıldığından gömülü örnek, açılışta `src/seed.py` ile `pdb_id` üzerinden **idempotent** tohumlanır. |
| `chains` | `UNIQUE(structure_id, chain_id)`; yapı silinince zincirler `ON DELETE CASCADE` ile silinir. |
| `comparisons` | `UNIQUE(structure_a_id, structure_b_id, chain_a, chain_b)` aynı çiftin tekrar kaydedilmesini önler. Bir karşılaştırma yalnızca her iki yapı da oturuma görünürse görünür; yapı silinince ilgili karşılaştırmalar `ON DELETE CASCADE` ile silinir. `rotation_json`/`translation_json` Kabsch dönüşümünü saklar. |

## API Özeti

Tüm uç noktalar JSON döner (aksi belirtilmedikçe). Etkileşimli belge: `/docs` (OpenAPI).

| Metot | Yol | Açıklama | Başarı | Başlıca hatalar |
|---|---|---|---|---|
| GET | `/health` | Sistem ve DB durumu | 200 `{"status":"ok","service":"ProteoView","version":"0.1.0","database":"ok"}` | 503 |
| GET | `/` | Web arayüzü (HTML) | 200 | — |
| GET | `/api/samples` | Hazır örnek listesi (1CRN gömülü; diğerleri RCSB kısayolu) | 200 | — |
| POST | `/api/structures` | PDB ID ile yapı yükle: `{"pdb_id":"1UBQ"}` | 201 (varsa 200) | 422 `INVALID_PDB_ID`, 404 `PDB_NOT_FOUND`, 502 `UPSTREAM_UNAVAILABLE`, 422 `INVALID_PDB_FILE` |
| POST | `/api/structures/upload` | `.pdb` dosyası yükle (multipart) | 201 | 413 `FILE_TOO_LARGE`, 422 `INVALID_PDB_FILE` |
| GET | `/api/structures` | Oturumun yapıları + gömülü örnekler | 200 | — |
| GET | `/api/structures/{id}` | Yapı özeti ve zincir listesi | 200 | 404 `STRUCTURE_NOT_FOUND` |
| GET | `/api/structures/{id}/pdb` | Ham PDB metni (`text/plain`), 3B görüntüleyici için | 200 | 404 |
| DELETE | `/api/structures/{id}` | Yapıyı sil | 204 | 404, 403 `READ_ONLY_STRUCTURE` (gömülü örnek) |
| GET | `/api/structures/{id}/ramachandran?chain=` | φ/ψ noktaları + bölge özeti | 200 | 404, 422 `CHAIN_NOT_FOUND` |
| GET | `/api/structures/{id}/contact-map?cutoff=8&chain=` | Seyrek Cα temas listesi (`cutoff` 4–15 Å) | 200 | 404, 422 `INVALID_PARAMETER` |
| GET | `/api/structures/{id}/sasa?probe=1.4&chain=` | Kalıntı bazlı SASA (Å²) ve toplam (`probe` 0,5–3 Å) | 200 | 404, 422 `INVALID_PARAMETER`, 422 `CHAIN_NOT_FOUND` |
| POST | `/api/comparisons` | Karşılaştır: `{"structure_a_id":1,"structure_b_id":2,"chain_a":"A","chain_b":"A"}` | 201 | 404, 422 `CHAIN_NOT_FOUND`, 422 `SEQUENCES_NOT_SIMILAR` |
| GET | `/api/comparisons` | Oturumun karşılaştırmaları | 200 | — |
| GET | `/api/comparisons/{id}` | RMSD, eşleşen kalıntı sayısı, özdeşlik | 200 | 404 `COMPARISON_NOT_FOUND` |
| GET | `/api/comparisons/{id}/pdb` | Yapı B'nin A'ya hizalanmış hâli (`text/plain`) | 200 | 404 |

**Hata gövdesi:** `{"detail": {"code": "SEQUENCES_NOT_SIMILAR", "message": "Zincirler arasında yeterli dizi benzerliği yok (özdeşlik %12, en az %30 gerekli)."}}`

İstek doğrulama hataları (eksik alan, sayı olmayan parametre vb.) aynı biçimde `422 VALIDATION_ERROR` koduyla döner.

**Örnek yanıt — `POST /api/comparisons` (201):**

```json
{
  "id": 7,
  "structure_a_id": 3,
  "structure_b_id": 5,
  "chain_a": "A",
  "chain_b": "A",
  "aligned_residues": 162,
  "sequence_identity": 0.98,
  "rmsd_angstrom": 0.4
}
```

*(Değerler yalnızca biçimi göstermek içindir; gerçek sonuçlar hesaplamadan gelir.)*

## Mimari Kararlar (ADR)

### ADR-01: Python (FastAPI) + Biopython arka ucu

- **Durum:** Kabul edildi
- **Bağlam:** Proje yapısal biyoinformatik hesapları (PDB ayrıştırma, hizalama, süperpozisyon, SASA) gerektiriyor. Ekip 3 kişi, süre 4–5 hafta; kod YZ araçlarıyla üretilecek ve test edilebilir olmalı.
- **Karar:** Arka uç Python 3.12 + FastAPI; biyoinformatik için Biopython ve NumPy.
- **Alternatifler:** Node.js/Express + JavaScript biyoinformatik kütüphaneleri; Django; Flask.
- **Gerekçe:** `Bio.PDB` (Superimposer, SASA, PPBuilder) ve `PairwiseAligner` olgun, belgelenmiş ve hazır sunuyor; algoritmaları sıfırdan yazma riskini ortadan kaldırır. FastAPI, Pydantic ile istek doğrulama, otomatik OpenAPI (`/docs`) ve `TestClient` ile kolay entegrasyon testi sağlar. Flask/Django'ya göre daha az kod ve tip güvenliği sunar.
- **Sonuçlar:** Biopython bağımlılığı Docker imajını büyütür (kabul edilebilir). CPU-yoğun işler senkron endpoint'lerle thread havuzunda çalışır; çok yüksek eşzamanlılık hedeflenmez.

### ADR-02: SQLite (SQLAlchemy ile) — PostgreSQL yerine

- **Durum:** Kabul edildi
- **Bağlam:** Veri yazma yükü düşük, okuma ağırlıklı: yapı metinleri, küçük meta veriler ve önbelleğe alınmış analiz sonuçları. Uygulama tek bir ücretsiz sunucu örneğinde çalışacak. Ücretsiz katmanlarda kalıcı disk garantisi olmadığı varsayılıyor.
- **Karar:** SQLite + SQLAlchemy 2.x kullanılır. Bağlantı `DATABASE_URL` ile yapılandırılır; kod SQLite'a özgü SQL içermez.
- **Alternatifler:** Yönetilen PostgreSQL; MongoDB.
- **Gerekçe:** Ek servis, bağlantı bilgisi ve maliyet gerektirmez; `docker compose up` ile tek komutta çalışır; testlerde bellek içi (`sqlite://`) veritabanı hızlı ve izole sonuç verir. Eşzamanlı yazma çakışması gibi PostgreSQL'i zorunlu kılan bir ihtiyaç yok (ör. rezervasyon sistemlerinin aksine).
- **Sonuçlar:** Disk kalıcı değilse yeniden dağıtımda kullanıcı yüklemeleri ve geçmiş silinebilir; bu durum README'de belirtilir. Gömülü 1CRN örneği her açılışta idempotent tohumlanır. İleride kalıcılık gerekirse yalnızca `DATABASE_URL` ve sürücü değişir.

### ADR-03: Sunucu tarafından sunulan hafif arayüz (Vanilla JS + 3Dmol.js + Plotly) — React SPA yerine

- **Durum:** Kabul edildi
- **Bağlam:** Arayüzün iki ağır bileşeni hazır kütüphanelerle çözülüyor (3B görüntüleme, grafikler). Tek konteyner, tek dağıtım ve sade CI isteniyor; derleme hattı riski azaltılmalı.
- **Karar:** FastAPI, statik bir HTML sayfasını ve JS/CSS dosyalarını sunar. 3Dmol.js ve Plotly.js çalışma anında CDN'den **sabit sürümle** yüklenir; birincil adres başarısız olursa yedek adres denenir (SRI hash kullanılmamıştır).
- **Alternatifler:** React/Vite SPA (ayrı derleme adımı, Node bağımlılığı); kütüphaneleri `static/vendor/` altına kopyalamak.
- **Gerekçe:** Node derleme adımı, ek Docker aşaması ve ek CI işi gerektirmez; ekip Python'a odaklanır. Kütüphaneleri repoya kopyalamak, büyük minify dosyalar nedeniyle repo boyutunu ve `repo_bundle.txt` çıktısını gereksiz şişirir.
- **Sonuçlar:** Çalışma zamanında CDN erişimi gerekir (kütüphaneler yüklenemezse arayüz bir uyarı bandıyla bildirir; demo öncesi kontrol edilir, risk PRD'de listelidir). Arayüz durumu elle yönetilir; karmaşıklık artarsa ES modülleri küçük bileşenlere bölünür.

### ADR-04: Anonim oturum çerezi — kullanıcı hesapları yerine

- **Durum:** Kabul edildi
- **Bağlam:** Kullanıcılar kendi `.pdb` dosyalarını yükleyebiliyor; uygulama herkese açık ve giriş zorunlu değil. Yüklenen yapıların başkalarına görünmemesi gerekir, ancak hesap/parola yönetimi 4–5 haftalık MVP kapsamını aşar.
- **Karar:** İlk istekte rastgele bir oturum kimliği üretilir ve `HttpOnly` çerezle saklanır. `structures.session_id` yapıları oturuma bağlar; liste ve erişim bu kimliğe göre filtrelenir. Gömülü örnekler (`session_id = NULL`) herkese salt-okunurdur.
- **Alternatifler:** E-posta/parola ile kayıt; OAuth (GitHub/Google); tüm yapıları herkese açık tutmak.
- **Gerekçe:** Parola saklama, kurtarma ve OAuth yapılandırması gibi güvenlik yüzeyini ve geliştirme süresini ortadan kaldırır; yine de kullanıcılar arasında veri ayrımı sağlar.
- **Sonuçlar:** Çerez silinirse veya başka cihaz kullanılırsa geçmişe erişilemez; bu kabul edilmiş bir sınırlamadır. Oturum kimliği bir yetkilendirme sırrı değil, ayırt edici bir anahtardır; hassas veri yüklenmemesi gerektiği arayüzde belirtilir.
