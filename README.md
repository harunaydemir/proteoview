# ProteoView

[![CI](https://github.com/harunaydemir/proteoview/actions/workflows/ci.yml/badge.svg)](https://github.com/harunaydemir/proteoview/actions/workflows/ci.yml)

Protein 3B yapılarını tarayıcıda görüntüleyen ve analiz eden bir Hesaplamalı Biyoloji web uygulaması. PDB ID veya `.pdb` dosyası ile yapı yüklenir; Ramachandran grafiği, Cα temas haritası ve iki yapı arasında dizi hizalamasına dayalı süperpozisyon (RMSD) üretilir.

## Canlı Erişim

- **Canlı uygulama:** https://proteoview.onrender.com
- **Sağlık kontrolü:** https://proteoview.onrender.com/health
- **API belgesi (Swagger):** https://proteoview.onrender.com/docs

> Ücretsiz sunucu boşta uykuya geçer; ilk istek 30–60 saniye sürebilir. Disk kalıcı değildir: yeniden başlatmada yüklenen yapılar silinir, gömülü örnek (1CRN) otomatik yeniden eklenir.

## Özellikler

- **Yapı yükleme:** PDB ID ile RCSB PDB'den, `.pdb` dosyası yükleyerek (≤ 5 MB) veya hazır örneklerden.
- **3B görüntüleme (3Dmol.js):** cartoon/çubuk/küre/çizgi stilleri; gökkuşağı, zincir, ikincil yapı, B-faktörü ve SASA renklendirmesi.
- **SASA görünümü:** "SASA'ya göre" renk seçilince kalıntı bazlı yüzey alanı grafiği de gösterilir; çubuğa tıklayınca kalıntı 3B'de vurgulanır.
- **CSV indirme:** Ramachandran noktaları ve temas listesi CSV olarak indirilebilir.
- **Ramachandran analizi:** φ/ψ açıları ve favori/izinli/aykırı sınıflandırması (basitleştirilmiş bölgeler). Noktaya tıklayınca kalıntı 3B'de vurgulanır.
- **Cα temas haritası:** ayarlanabilir eşik (4–15 Å); tıklayınca temastaki iki kalıntı vurgulanır.
- **Yapı karşılaştırma:** global dizi hizalama (BLOSUM62) + Kabsch süperpozisyonu ile RMSD; iki yapı üst üste 3B gösterilir. İlgisiz yapılarda `SEQUENCES_NOT_SIMILAR` hatası döner.
- **Anonim oturum:** her kullanıcı yalnızca kendi yüklemelerini görür; hesap gerekmez.

## Ekran Görüntüleri

![3B görünüm](docs/images/3b.png)
![Ramachandran grafiği](docs/images/ramachandran.png)
![Yapı karşılaştırma](docs/images/karsilastirma.png)

## Teknoloji

Python 3.12 · FastAPI · Biopython · NumPy · SQLAlchemy (SQLite) · Pydantic · 3Dmol.js · Plotly.js · Docker · GitHub Actions (ruff + pytest + docker build) · Render

## Çalıştırma

**Docker ile (tek komut):**

```bash
cp .env.example .env
docker compose up --build
```

Uygulama http://localhost:8000 adresinde açılır.

**Yerel geliştirme:**

```bash
cp .env.example .env
python -m venv .venv
.venv\Scripts\activate          # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn src.main:app --reload
```

## Testler

```bash
ruff check .
ruff format --check .
pytest -q --cov=src --cov-report=term-missing
```

Testler ağa çıkmaz (RCSB çağrıları sahte istemciyle test edilir). Ayrıntılar: [docs/04_TEST_REPORT.md](docs/04_TEST_REPORT.md).

## API Özeti

| Metot | Yol | Açıklama |
|---|---|---|
| GET | `/health` | Sistem ve veritabanı durumu |
| GET | `/api/samples` | Hazır örnek listesi |
| POST | `/api/structures` | PDB ID ile yapı yükle (`{"pdb_id": "1UBQ"}`) |
| POST | `/api/structures/upload` | `.pdb` dosyası yükle |
| GET | `/api/structures`, `/api/structures/{id}`, `/api/structures/{id}/pdb` | Liste, ayrıntı, ham PDB metni |
| DELETE | `/api/structures/{id}` | Yapıyı sil |
| GET | `/api/structures/{id}/ramachandran` | φ/ψ açıları ve bölge sınıfları |
| GET | `/api/structures/{id}/contact-map` | Cα temas listesi (`cutoff`, `chain`) |
| GET | `/api/structures/{id}/sasa` | Kalıntı bazlı SASA (`probe`, `chain`) |
| POST | `/api/comparisons` | İki yapıyı karşılaştır (RMSD) |
| GET | `/api/comparisons`, `/api/comparisons/{id}`, `/api/comparisons/{id}/pdb` | Sonuçlar ve hizalanmış yapı |

Hatalar `{"detail": {"code": "...", "message": "..."}}` biçimindedir. Tüm ayrıntılar: [docs/02_ARCHITECTURE.md](docs/02_ARCHITECTURE.md).

## Bilinen Kısıtlar

- Karşılaştırma **dizi tabanlıdır**; dizisi çok farklı ama yapısal olarak benzer proteinler desteklenmez.
- Ramachandran bölgeleri basitleştirilmiş dikdörtgenlerdir (MolProbity eşdeğeri değildir).
- Yalnızca PDB biçimi, ilk model ve standart amino asit kalıntıları desteklenir.
- SASA 3B'de renk seçeneği ve kalıntı grafiği olarak gösterilir; CSV indirme Ramachandran ve temas listesi için vardır, SASA için yoktur.

## Dokümanlar

[PRD](docs/01_PRD.md) · [Mimari](docs/02_ARCHITECTURE.md) · [YZ iş akışı](docs/03_AI_WORKFLOW.md) · [Test raporu](docs/04_TEST_REPORT.md) · YZ asistanı kuralları: [CLAUDE.md](CLAUDE.md) / [AGENTS.md](AGENTS.md)

## Ekip

| Ad | GitHub | Katkı |
|---|---|---|
| Harun Aydemir | [@harunaydemir](https://github.com/harunaydemir) | Backend ve biyoinformatik servisleri, veritabanı, CI/CD, canlı dağıtım, arayüzün ilk sürümü, koordinasyon ve dokümantasyon |
| Çağan Enes Şimşek | [@CEGGANASLATZOLATLAN](https://github.com/CEGGANASLATZOLATLAN) | Backend: kalıntı bazlı SASA hesabı (servis, API, testler) |
| Çınar Can Mızrak | [@cinarcan](https://github.com/cinarcan) | Arayüz: CSV indirme, yükleniyor/boş durum mesajları, mobil düzen, SASA renklendirme; dokümantasyon |
| İbrahim Ethem Erarslan | [@Ibrahim-Ethem-ym](https://github.com/Ibrahim-Ethem-ym) | Test ve CI: test boşluklarının kapatılması, Docker Compose smoke testi, `/health` OpenAPI örnekleri; dokümantasyon: YZ kullanım vakası ve ekip bilgisi |
