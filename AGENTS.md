# CLAUDE.md — ProteoView Yapay Zeka Asistanı Kuralları

> `AGENTS.md` bu dosyanın **birebir kopyasıdır**. Birini değiştirirsen diğerini de güncelle: `cp CLAUDE.md AGENTS.md`.
> Bu dosyayı okuyan her YZ kodlama asistanı (Claude Code, Cursor, Copilot, Codex CLI vb.) aşağıdaki kurallara uymak zorundadır.

## 1. Proje Özeti

**ProteoView**, protein 3B yapılarını tarayıcıda görüntüleyen ve analiz eden bir Hesaplamalı Biyoloji web uygulamasıdır.
Kullanıcı bir PDB ID girer (veya `.pdb` dosyası yükler); uygulama yapıyı 3B gösterir, Ramachandran grafiği, Cα temas haritası ve kalıntı bazlı SASA hesaplar, iki yapıyı sekans hizalamasına dayalı süperpozisyonla karşılaştırıp RMSD üretir.

- Canlı URL: `https://proteoview.onrender.com` (README.md ve SUBMISSION.json'da güncel tutulur)
- Sağlık ucu: `GET /health`
- Ürün gereksinimleri: `docs/01_PRD.md` — Mimari: `docs/02_ARCHITECTURE.md`

## 2. Teknoloji Yığını

| Katman | Teknoloji |
|---|---|
| Dil / Çalışma zamanı | Python 3.12 |
| Web çatısı | FastAPI + Uvicorn, Pydantic v2 |
| Biyoinformatik | Biopython (`Bio.PDB`, `Bio.Align.PairwiseAligner`), NumPy |
| Veritabanı | SQLite + SQLAlchemy 2.x (PostgreSQL'e `DATABASE_URL` ile geçilebilir) |
| HTTP istemci | httpx (RCSB PDB'den dosya indirme) |
| Arayüz | Statik HTML + Vanilla JS, 3Dmol.js, Plotly.js (CDN, sabit sürüm) |
| Test / Kalite | pytest, pytest-cov, Ruff (lint + format) |
| Paketleme / Dağıtım | Docker, GitHub Actions, Render (Docker web service) |

## 3. Komutlar

```bash
# Yerel geliştirme
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn src.main:app --reload --port 8000

# Kalite kapısı (her commit öncesi çalıştır; CI de aynısını çalıştırır)
ruff check .
ruff format --check .
pytest -q --cov=src --cov-report=term-missing

# Tek komutla çalıştırma
docker compose up --build        # http://localhost:8000
```

## 4. Dizin Yapısı

Kök dizin yapısı ödev gereği **birebir** korunur. Köke yalnızca şu yardımcı dosyalar eklenebilir:
`.gitignore`, `.dockerignore`, `docker-compose.yml`, `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`.

```text
repo-root/
├── SUBMISSION.json
├── README.md
├── CLAUDE.md / AGENTS.md
├── Dockerfile / docker-compose.yml
├── .env.example                 # .env ASLA repoda olmaz
├── .github/workflows/ci.yml
├── docs/ (01_PRD.md, 02_ARCHITECTURE.md, 03_AI_WORKFLOW.md, 04_TEST_REPORT.md)
├── src/
│   ├── main.py                  # create_app(), router kayıtları, hata yakalayıcılar
│   ├── config.py                # pydantic-settings; tüm ayarlar ortam değişkeninden
│   ├── db.py                    # Database sınıfı: engine, oturum fabrikası, tablo oluşturma
│   ├── models.py                # SQLAlchemy modelleri (structures, chains, comparisons)
│   ├── schemas.py               # Pydantic istek/yanıt şemaları
│   ├── errors.py                # Alan istisnaları + hata kodları
│   ├── crud.py                  # Veritabanı erişim fonksiyonları
│   ├── deps.py                  # DB oturumu + anonim oturum çerezi bağımlılıkları
│   ├── seed.py                  # Gömülü örneklerin tohumlanması
│   ├── routers/                 # structures.py, analysis.py, comparisons.py, samples.py
│   ├── services/                # SAF biyoinformatik mantığı (FastAPI'ye bağımlı DEĞİL)
│   │   ├── pdb_parser.py        # parse + doğrulama + metadata çıkarma
│   │   ├── rcsb_client.py       # RCSB'den indirme (timeout, ID doğrulama)
│   │   ├── ramachandran.py
│   │   ├── contact_map.py
│   │   └── superposition.py     # dizi hizalama + Kabsch süperpozisyon + RMSD
│   ├── templates/index.html
│   ├── static/ (js/app.js, css/app.css)
│   └── data/samples/1CRN.pdb    # gömülü örnek (çevrimdışı garanti)
└── tests/
    ├── unit/                    # services/* için
    ├── integration/             # TestClient ile API testleri
    └── helpers.py               # sentetik PDB üretici, ortak fixture'lar
```

## 5. Mimari Kurallar

1. **Katmanlar:** `routers` (ince; yalnızca HTTP) → `services` (saf iş mantığı) → `crud` (DB). Servis katmanı FastAPI, SQLAlchemy veya `Request` import etmez; girdi/çıktısı Bio.PDB nesneleri veya düz Python veri yapılarıdır.
2. Senkron `def` endpoint'leri kullan (FastAPI bunları thread havuzunda çalıştırır); CPU-yoğun Biopython kodunu `async def` içinde çağırma.
3. Analizler şimdilik her istekte yeniden hesaplanır (önbellek yoktur); ağır iş yükü gerekirse önbellek eklenir.
4. Tüm hatalar `src/errors.py` içindeki alan istisnalarıyla fırlatılır ve `main.py` içinde şu biçime çevrilir:
   `{"detail": {"code": "INVALID_PDB_ID", "message": "..."}}`. Çıplak `HTTPException(detail="metin")` kullanma.
5. Ayarlar yalnızca `config.py` üzerinden okunur; kodda `os.environ` dağınık kullanılmaz.

## 6. Kodlama Standartları

- Kod (değişken, fonksiyon, sınıf) **İngilizce**; docstring, yorum, UI metinleri ve dokümanlar **Türkçe**.
- Tüm fonksiyonlarda tip ipuçları zorunlu. Ruff: satır uzunluğu 100, kurallar `E,F,I,B,UP,SIM`.
- Fonksiyonlar kısa ve tek sorumlu olmalı; sihirli sayı yok (eşikler `config.py` veya modül sabiti).
- Yeni bağımlılık eklenirse `requirements*.txt` ve (gerekiyorsa) `Dockerfile` aynı PR'da güncellenir. Sürümleri sabitle.

## 7. Biyoinformatik Alan Kuralları

- Birimler: mesafe **Å**, açılar **derece** (−180…180). Yanıt alanlarında birimi adlandırmada belirt (`rmsd_angstrom`, `phi_deg`).
- Yalnızca **ilk model** (NMR'de model 0) analiz edilir.
- Analizlerde yalnızca standart amino asit kalıntıları kullanılır (su, ligand, iyon = heteroatom hariç). Kalıntı kimliği: `chain_id` + `res_seq` + `icode`.
- Eksik Cα içeren kalıntılar sessizce atlanmaz; atlanan sayısı yanıtta `skipped_residues` olarak döner.
- Ramachandran sınıflandırması **basitleştirilmiş bölge sabitleridir** (MolProbity eşdeğeri değildir); bu sınırlama dokümanda belirtilir. Glisin için "outlier" üretme.
- RMSD yalnızca dizi hizalamasıyla eşleşen Cα çiftleri üzerinden hesaplanır. Eşleşen kalıntı sayısı `< MIN_ALIGNED_RESIDUES (10)` veya dizi özdeşliği `< MIN_SEQUENCE_IDENTITY (0.30)` ise `SEQUENCES_NOT_SIMILAR` (422) döndür; sonuç uydurma.
- Bilimsel değer **uydurma**: testlerde yalnızca doğrulanabilir referans değerleri kullan (ör. 1CRN: 46 kalıntı, tek zincir; bir yapının kendisiyle süperpozisyonu RMSD ≈ 0).

## 8. Test Kuralları

- Her yeni endpoint için `tests/integration/` altında **en az bir başarılı + bir hata senaryosu** testi yaz.
- Her `services/*` fonksiyonu için `tests/unit/` altında en az bir test yaz.
- **Testler ağa çıkmaz.** RCSB çağrıları mock'lanır (`monkeypatch`/`httpx.MockTransport`). Fixture olarak `src/data/samples/1CRN.pdb` ve `tests/helpers.py` içindeki sentetik PDB üretici kullanılır.
- Süperpozisyon testi: bilinen bir döndürme+öteleme uygulanmış kopya ile RMSD ≈ 0 olmalı.
- Kod değişikliğinden sonra §3'teki kalite kapısını çalıştır; kırmızıyken "bitti" deme.

## 9. Güvenlik Kuralları

- Sır, anahtar, parola **asla** koda veya repoya girmez. `.env` commitlenmez; yalnızca `.env.example` vardır.
- PDB ID `^[0-9][A-Za-z0-9]{3}$` ile doğrulanmadan RCSB URL'sine eklenmez (SSRF/enjeksiyon önlemi).
- Yükleme limiti `MAX_UPLOAD_MB` (varsayılan 5); aşılırsa `413 FILE_TOO_LARGE`.
- Dış HTTP çağrılarında zaman aşımı zorunlu (`RCSB_TIMEOUT_SECONDS`).
- Dockerfile'da root olmayan kullanıcı kullanılır. Kullanıcı girdisi ile `eval`/`exec`/shell çağrısı yapılmaz.
- Oturum çerezi: `HttpOnly`, `SameSite=Lax`, üretimde `Secure`.

## 10. Git ve Süreç Kuralları

- `main` korumalıdır: doğrudan push yok. Dallar: `feature/<kısa-ad>`, `fix/<kısa-ad>`, `docs/<kısa-ad>`.
- Her değişiklik Pull Request ile gelir; **CI yeşil** olmadan merge edilmez (`main` dalı korumalıdır). Ekip arkadaşı incelemesi önerilir ancak zorunlu kılınmamıştır.
- Commit mesajları Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `refactor:`.
- Küçük ve sık commit at; çalışma 4–5 haftaya yayılmalıdır (Git geçmişi değerlendirilir).
- Görevler GitHub Issues/Projects üzerinden yürütülür; PR açıklaması ilgili issue'ya bağlanır (`Closes #12`).

## 11. Doküman Kuralları (Otomatik Değerlendirme İçin KRİTİK)

Aşağıdaki `##` başlıkları **harfiyen** korunmalıdır. Silme, çevirme, yeniden adlandırma veya sıra/biçim değiştirme.

- `docs/01_PRD.md`: `## Problem`, `## Hedef Kitle`, `## Kullanıcı Hikayeleri`, `## MVP Kapsamı`, `## Kapsam Dışı`
- `docs/02_ARCHITECTURE.md`: `## Sistem Mimarisi`, `## Veritabanı Şeması (ERD)`, `## API Özeti`, `## Mimari Kararlar (ADR)` (en az 2 ADR; diyagramlar Mermaid)
- `docs/03_AI_WORKFLOW.md`: `## Kullanılan YZ Araçları`, `## Başarılı Prompt Örnekleri`, `## YZ Hataları ve İnsan Müdahalesi`
- `docs/04_TEST_REPORT.md`: `## Test Stratejisi`, `## Çalıştırma Komutları`, `## Test Sonuçları`, `## Bilinen Kısıtlar`

Ek alt başlık (`###`) serbesttir. Mimari, API veya şema değiştiğinde ilgili doküman **aynı PR'da** güncellenir.

## 12. YZ Kullanım Günlüğü

Yapay zekâ asistanı hatalı, uydurma (halüsinasyon) veya yanlış mimari kod ürettiğinde ve bu fark edilip düzeltildiğinde, ekibe `docs/03_AI_WORKFLOW.md` → `## YZ Hataları ve İnsan Müdahalesi` altına eklenmek üzere kısa bir girdi önermelidir: tarih, araç, ne oldu, nasıl tespit edildi, nasıl düzeltildi.

## 13. Yapılmaması Gerekenler

- `.env`, anahtar veya gerçek parola commitlemek.
- Zorunlu dizin yapısını / dosya adlarını / doküman başlıklarını değiştirmek.
- Testsiz endpoint eklemek, testleri silip/atlayıp CI'yı yeşile çevirmek.
- Servis katmanına HTTP/DB bağımlılığı sokmak.
- Doğrulanmamış bilimsel iddia, eşik değeri veya referans sayı yazmak.
- İstenmeyen büyük refaktör veya ek özellik (MVP dışı iş `docs/01_PRD.md` → `## Kapsam Dışı` listesindedir).

## 14. İş Bölümü (Sahiplik)

| Kişi | Alan | Ağırlıklı klasörler |
|---|---|---|
| Harun Aydemir | Koordinasyon, çekirdek backend, altyapı | `src/services/`, `src/routers/`, `src/db.py`, `src/models.py`, `src/crud.py`, `Dockerfile`, `.github/`, dokümanlar |
| Cagan Enes Simsek | Backend (SASA) | `src/services/sasa.py`, `src/routers/analysis.py` |
| Çınar Can Mızrak | Frontend ve görselleştirme | `src/templates/`, `src/static/` |
| İbrahim Ethem Erarslan | Test, CI, dokümantasyon | `tests/`, `.github/workflows/ci.yml`, `docs/04_TEST_REPORT.md` |

Sahiplik, kodu *ilk inceleyecek kişiyi* belirler; herkes her yere PR açabilir.

## 15. Bitti Tanımı (Definition of Done)

1. Kalite kapısı (§3) yerelde yeşil, CI yeşil.
2. Yeni davranış için test var (başarı + hata).
3. İlgili doküman güncel; zorunlu başlıklar bozulmamış.
4. Sır yok; `.env` commitlenmemiş.
5. PR açıldı ve CI yeşil; mümkünse bir ekip arkadaşı tarafından incelendi.
