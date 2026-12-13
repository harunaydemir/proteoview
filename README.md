# ProteoView

## Proje Özeti
ProteoView, protein 3B yapılarını tarayıcıda görüntüleyen ve analiz eden bir Hesaplamalı Biyoloji web uygulamasıdır. PDB ID veya `.pdb` dosyası ile yapı yüklenir; Ramachandran grafiği, Cα temas haritası ve iki yapı arasında RMSD karşılaştırması üretilir.

## Canlı Erişim
- **Canlı Uygulama:** https://SERVIS-ADI.onrender.com
- **Health Check:** https://SERVIS-ADI.onrender.com/health

> Ücretsiz sunucu boşta uykuya geçebilir; ilk istek 30–60 saniye sürebilir.

## Kurulum ve Çalıştırma
```bash
cp .env.example .env
docker compose up --build
```
Uygulama http://localhost:8000 adresinde açılır.

## Geliştirme
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt
ruff check . && ruff format --check . && pytest -q
```

## Dokümanlar
- [PRD](docs/01_PRD.md) · [Mimari](docs/02_ARCHITECTURE.md) · [YZ İş Akışı](docs/03_AI_WORKFLOW.md) · [Test Raporu](docs/04_TEST_REPORT.md)
- YZ asistanı kuralları: [CLAUDE.md](CLAUDE.md) / [AGENTS.md](AGENTS.md)
