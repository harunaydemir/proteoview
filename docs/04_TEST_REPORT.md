# Test ve Kalite Güvencesi Raporu

Son güncelleme: 26 Aralık 2026 · Sonuçlar `feature/kisa-ad` dalının yerel çalıştırmasından alınmıştır.

## Test Stratejisi

Amaç, biyoinformatik hesaplarının doğruluğunu ve API'nin hata davranışlarını YZ tarafından üretilen kod değişikliklerine karşı sürekli korumaktır. Testler iki katmandır:

**Birim testleri (`tests/unit/`, 83 test)**: Servis katmanı HTTP ve veritabanından bağımsız olduğu için doğrudan test edilir.

| Dosya | Ne doğrulanır |
|---|---|
| `test_pdb_parser.py` | Tek/çok zincirli ayrıştırma, eksik Cα'nın `skipped_residues` olarak sayılması, HETATM kalıntılarının dışlanması, boş ve anlamsız girdide `INVALID_PDB_FILE`, gerçek 1CRN (46 kalıntı, tek zincir) |
| `test_ramachandran.py` | Sentetik omurganın φ/ψ açılarının girilen değerlerle ±0,5° içinde eşleşmesi, bölge sınıflandırması (parametrik), glisinin aykırı sayılmaması, eksik atomun nokta sayısını azaltması, gerçek crambin |
| `test_contact_map.py` | Sarmal geometrisinden beklenen temas sayıları (8 Å → 17, 5,5 Å → 9), zincir filtresi ve zincirler arası temaslar, eşik aralığı dışında `INVALID_PARAMETER` |
| `test_superposition.py` | Dizi hizalama eşlemesi, katı dönüştürülmüş kopyada RMSD ≈ 0 ve dönüşümün geri kazanılması, nokta mutasyonunda özdeşlik 14/16, ilgisiz diziler ve çok kısa hizalamada `SEQUENCES_NOT_SIMILAR`, gerçek crambin kendisiyle |
| `test_sasa.py` | Tüm değerlerin ≥ 0 ve toplamın kalıntı toplamına eşit olması (1CRN, 46 kalıntı), tek atomun SASA'sının 4π(r+prob)² küre alanına eşit olması, izole kalıntıda büyük probun büyük toplam vermesi, komşuların yüzeyi örtmesi, zincir filtresinde diğer zincirin örtücü kalması, suyun dışlanması, prob aralığı dışında `INVALID_PARAMETER`, olmayan zincir |
| `test_rcsb_client.py` | PDB ID doğrulaması, doğru URL, 404/5xx/ağ hatalarının alan hatalarına çevrilmesi (`httpx.MockTransport`, ağa çıkılmaz) |
| `test_crud.py`, `test_crud_lookup.py` | Kayıt, hash tekrarı, oturum görünürlüğü, silmede zincirlerin temizlenmesi, benzersizlik kısıtı |
| `test_errors.py`, `test_config.py`, `test_seed.py` | Hata kodu/durum eşlemesi, ortam değişkeni ayarları, örnek tohumlamanın idempotent olması |

**Entegrasyon testleri (`tests/integration/`, 49 test)**: Uygulama `TestClient` ile bellek içi SQLite üzerinde, açılış olayları (tablo oluşturma, tohumlama) dahil çalıştırılır. RCSB çağrıları sahte fonksiyonla değiştirilir.

| Dosya | Ne doğrulanır |
|---|---|
| `test_structures_api.py` | Liste ve çerez, ayrıntı ve ham PDB, dosya yükleme (başarı, tekrar, bozuk, 413 limit), PDB ID ile yükleme ve tekrar çağrıda ağa çıkılmaması, gömülü örnek için ağa çıkılmaması, geçersiz ID, 404, doğrulama hatası, silme ve salt-okunur örneğin korunması, oturumlar arası yalıtım |
| `test_analysis_api.py` | Gerçek crambin üzerinde Ramachandran, temas haritası ve SASA, eşik parametresinin etkisi, geçersiz/sayısal olmayan parametre, olmayan zincir ve yapı |
| `test_comparisons_api.py` | Karşılaştırma ve tekrarda aynı kaydın dönmesi, hizalanmış yapı B'nin A üzerine oturması, ilgisiz yapılarda `SEQUENCES_NOT_SIMILAR`, olmayan zincir, başka oturumun yapısına erişimin engellenmesi, yapı silinince karşılaştırmanın silinmesi |
| `test_health.py`, `test_startup.py`, `test_error_handling.py`, `test_frontend.py` | `/health` (DB ulaşılamazsa 503), tohumlama hatasında servisin ayakta kalması, hata gövdesi biçimi, arayüz dosyalarının sunulması |

**Test verisi**: (1) gerçek crambin (`1CRN`, RCSB'den alınmış, repoda gömülü); (2) `tests/helpers.py` içindeki sentetik üreticiler: yalnızca Cα'lı sarmal ve bilinen φ/ψ açılarına sahip gerçekçi N-Cα-C omurgası. Omurga üreticisinin doğruluğu, YZ tarafından bağımsız bir hesapla ayrıca kontrol edilmiştir (açı sapması 0,0°, bağ uzunlukları doğru, α-sarmal sağ-elli).

**Her uç nokta için en az bir başarı ve bir hata senaryosu** yazılmıştır. Hata senaryoları, ödevin istediği "hata durumu" demo bölümünün (örneğin 1UBQ ile 1CRN karşılaştırması) otomatik karşılığıdır.

**Otomatik kapı**: Her PR'da GitHub Actions `ruff check`, `ruff format --check`, `pytest --cov` ve Docker derlemesini çalıştırır; ek olarak `docker-smoke` işi `docker compose up` ile uygulamanın ayağa kalkıp `/health` isteğine yanıt verdiğini doğrular; `main` dalı bu iki kontrol yeşil olmadan birleştirmeyi reddeder.

## Çalıştırma Komutları

```bash
# Kurulum
python -m venv .venv
.venv\Scripts\activate            # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt

# Kalite kapısı (CI ile aynı)
ruff check .
ruff format --check .
pytest -q --cov=src --cov-report=term-missing

# Tek komutla uygulama
docker compose up --build         # http://localhost:8000
```

## Test Sonuçları

| Ölçüt | Sonuç |
|---|---|
| Toplam test | **132 geçti**, 0 başarısız (83 birim + 49 entegrasyon) |
| Çalışma süresi | yaklaşık 4–7 saniye (yerel) |
| Satır kapsaması (`src/`) | **%99** (875 satırın 867'si) |
| `ruff check` / `ruff format --check` | Temiz / 49 dosya biçimli |
| Uyarı | 1 (Starlette `TestClient` içindeki `httpx` kullanımdan kaldırma bildirimi; işlevi etkilemiyor) |

Dosya bazında kapsama:

| Dosya | Kapsama | Kapsanmayan satırlar ve nedeni |
|---|---|---|
| `config`, `deps`, `errors`, `main`, `models`, `schemas`, `seed`, `routers/analysis`, `routers/samples`, `services/sasa` | %100 | — |
| `crud.py` | %98 | 21: oturumsuz kullanıcı için görünürlük filtresi (uygulamada her istekte oturum vardır) |
| `db.py` | %97 | 48: SQLite dosya klasörünün oluşturulması (testler bellek içi DB kullanır) |
| `routers/comparisons.py` | %98 | 80: yapı B silinmişken karşılaştırma okunması (koruyucu dal; silmede karşılaştırma da silindiği için erişilemez) |
| `routers/structures.py` | %100 | — |
| `services/contact_map.py` | %100 | — |
| `services/pdb_parser.py` | %96 | 75–76: Biopython'un ayrıştırma sırasında istisna fırlatması |
| `services/ramachandran.py` | %100 | — |
| `services/rcsb_client.py` | %92 | 38–39: gerçek ağ çağrısı yolu (testlerde bilerek ağa çıkılmaz) |
| `services/superposition.py` | %99 | 68: hiç amino asit zinciri olmayan yapı |

Kalan 8 satır koruyucu dallardır: oturumsuz kullanıcı filtresi (`crud.py:21`), SQLite klasörünün oluşturulması (`db.py:48`), silinmiş yapıya bağlı karşılaştırma (`comparisons.py:80`), Biopython ayrıştırma istisnası (`pdb_parser.py:75–76`), gerçek RCSB ağ çağrısı (`rcsb_client.py:38–39`) ve amino asit zinciri olmayan yapı (`superposition.py:68`). Önceki sürümde kapsanmayan dallar (`pdb_parser.py:106`, RCSB içeriğinin boyut/tekrar kontrolleri, `contact_map` ve `ramachandran` dalları) yeni testlerle kapatılmıştır.

## Bilinen Kısıtlar

- **Biyoinformatik kapsamı**: Karşılaştırma dizi tabanlıdır; dizisi çok farklı ama yapısal olarak benzer (uzak homolog) proteinler `SEQUENCES_NOT_SIMILAR` hatası verir. Ramachandran bölgeleri MolProbity eşdeğeri değil, basitleştirilmiş dikdörtgenlerdir. Yalnızca PDB biçimi, ilk model ve standart amino asit kalıntıları desteklenir. SASA renklendirmesi tarayıcıda elle denenir (otomatik arayüz testi yoktur); CSV indirme Ramachandran ve temas listesi için vardır, SASA için yoktur.
- **Test kapsamı**: Arayüz JavaScript'i için otomatik tarayıcı testi yoktur; yalnızca dosyaların sunulduğu test edilir. Arayüz davranışı elle (canlı ortamda) doğrulanmıştır. Gerçek RCSB ağ çağrısı testlerde sahte istemciyle değiştirildiği için RCSB'ye bağımlılık yalnızca canlıda elle denenmiştir.
- **Performans**: Sistematik yük/performans ölçümü yapılmamıştır; tüm test paketi (132 test) yaklaşık 4–7 saniyede çalışır. Sonuçlar önbelleğe alınmaz, her istekte yeniden hesaplanır.
- **Ortam farkı**: Yerel testler, CI ve Docker ile aynı Python 3.12 sürümüyle çalıştırılmıştır (Python 3.12.10, Windows).
- **Dağıtım**: Ücretsiz bulut katmanında servis boşta uykuya geçer ve disk kalıcı değildir; yeniden başlatmada yüklenen yapılar silinir (gömülü örnek otomatik yeniden eklenir).
- **Yerel Docker doğrulaması**: Bu makinede Docker CLI kurulu olmadığı için `docker compose up --build` çalıştırılamadı. Python ile yerel çalıştırma doğrulandı; `/health` ve `/docs` HTTP 200 döndürdü.
