# Test ve Kalite Güvencesi Raporu

## Test Stratejisi
GUNCELLE: Hangi birim (`tests/unit/`) ve entegrasyon (`tests/integration/`) testlerini neden yazdığınızı açıklayın. Testler ağa çıkmaz; RCSB çağrıları mock'lanır.

## Çalıştırma Komutları
```bash
ruff check .
ruff format --check .
pytest -q --cov=src --cov-report=term-missing
```

## Test Sonuçları
GUNCELLE: Kaç test yazıldı, kaçı geçti, kapsama yüzdesi ve CI çıktısı özeti.

## Bilinen Kısıtlar
GUNCELLE: Mevcut sınırlamalar (ör. yalnızca PDB biçimi, dizi tabanlı karşılaştırma, basitleştirilmiş Ramachandran bölgeleri) ve eklenebilecek testler.
