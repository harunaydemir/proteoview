# Ürün Gereksinim Dokümanı (PRD) — ProteoView

**Sürüm:** 0.1 (Taslak) · **Alan:** Hesaplamalı Biyoloji / Yapısal Biyoinformatik · **Ekip:** 4 kişi · **Süre:** yaklaşık 3 hafta (teslim: 31 Aralık 2026)

## Problem

Bir proteinin 3B yapısını incelemek isteyen bir öğrenci veya araştırmacı genellikle birkaç ayrı araç arasında gidip gelmek zorunda kalır: yapıyı görmek için masaüstü bir görüntüleyici (kurulum gerektirir), Ramachandran grafiği için ayrı bir doğrulama aracı, temas haritası ve yüzey erişilebilirliği (SASA) için betikler, iki yapıyı karşılaştırmak için ise bir süperpozisyon aracı. Bu parçalı akış, özellikle biyoinformatiğe yeni başlayanlar için öğrenme eşiğini yükseltir; küçük bir ön inceleme bile kurulum, dosya dönüştürme ve betik yazma gerektirir.

Ders ortamında ek bir sorun daha vardır: sonuçların kolayca paylaşılıp tarayıcıda hızlıca gösterilebilmesi gerekir; masaüstü yazılımlar bunu zorlaştırır.

### Çözüm Özeti

**ProteoView**, kurulum gerektirmeyen tek bir web arayüzünde şunları sunar:

1. PDB ID ile (RCSB PDB'den) veya dosya yükleyerek yapı yükleme,
2. Etkileşimli 3B görüntüleme (stil ve renk şemaları),
3. Ramachandran grafiği ve Cα temas haritası,
4. İki yapıyı dizi hizalamasına dayalı süperpozisyonla karşılaştırıp RMSD hesaplama ve üst üste bindirilmiş 3B gösterim.

## Hedef Kitle

| Persona | Tanım | İhtiyacı |
|---|---|---|
| **Birincil — Lisans öğrencisi** | Biyomühendislik, moleküler biyoloji veya biyoinformatik dersi alan öğrenci | Kurulumsuz, görsel ve anlaşılır bir yapı inceleme aracı; ödev/laboratuvar için hızlı sonuç |
| **İkincil — Eğitmen / asistan** | Yapısal biyoloji konusunu ders sırasında gösteren kişi | Tek bağlantıyla açılan, sınıfta canlı gösterilebilir demo |
| **Üçüncül — Laboratuvar araştırmacısı** | Bir mutantın veya ilgili iki yapının ön karşılaştırmasını yapmak isteyen kişi | Hızlı RMSD ve temel yapısal kalite göstergeleri |

Kullanıcıların biyoloji temel bilgisi vardır; programlama bilgisi **gerekmez**.

## Kullanıcı Hikayeleri

Öncelik: **M** = Must (MVP'de zorunlu), **S** = Should, **C** = Could.

**US-01 (M)** — Bir öğrenci olarak, PDB ID girerek (ör. `1UBQ`) yapıyı RCSB PDB'den yüklemek istiyorum; böylece dosya indirmeden analize başlayabilirim.
- *Kabul:* Geçerli ve mevcut ID → yapı listede görünür. Biçimi hatalı ID → `422 INVALID_PDB_ID`. RCSB'de olmayan ID → `404 PDB_NOT_FOUND`. RCSB'ye ulaşılamazsa → `502 UPSTREAM_UNAVAILABLE`, anlaşılır mesajla.

**US-02 (M)** — Bir araştırmacı olarak, kendi `.pdb` dosyamı yüklemek istiyorum; böylece yayımlanmamış yapılarımı da inceleyebilirim.
- *Kabul:* `.pdb` ≤ 5 MB kabul edilir. Boyut aşımı → `413 FILE_TOO_LARGE`. Bozuk veya amino asit içermeyen dosya → `422 INVALID_PDB_FILE`.

**US-03 (M)** — Bir öğrenci olarak, tek tıkla yüklenen hazır örnek yapılar (1CRN gömülü; 1UBQ, 1LYZ, 2LZM, 1L63, 4HHB kısayol) görmek istiyorum; böylece uygulamayı hemen deneyebilirim.
- *Kabul:* Örnek listesi açılışta görünür; 1CRN dış ağ olmadan yüklenir.

**US-04 (M)** — Bir kullanıcı olarak, yapıyı 3B'de döndürüp yakınlaştırmak, gösterim stilini (cartoon / çubuk / küre) ve renk şemasını (zincir / ikincil yapı / B-faktörü) değiştirmek istiyorum; böylece yapıyı farklı açılardan yorumlayabilirim.
- *Kabul:* Stil ve renk değişikliği sayfa yenilenmeden uygulanır.

**US-05 (M)** — Bir öğrenci olarak, yapının Ramachandran (φ/ψ) grafiğini görmek istiyorum; böylece olağandışı omurga açılarını tespit edebilirim.
- *Kabul:* Grafik bölgeleri ve kalıntı sayıları (favori / izinli / aykırı) gösterilir; bir noktaya tıklamak kalıntıyı 3B'de vurgular.

**US-06 (M)** — Bir kullanıcı olarak, Cα temas haritasını (eşik 4–15 Å, varsayılan 8 Å) görmek istiyorum; böylece üçüncül yapıdaki etkileşen bölgeleri anlayabilirim.
- *Kabul:* Eşik değiştirilince harita güncellenir; bir hücre seçilince iki kalıntı 3B'de vurgulanır.

**US-07 (S)** — Bir kullanıcı olarak, kalıntı bazlı çözücüye açık yüzey alanını (SASA) görmek ve yapıyı buna göre renklendirmek istiyorum; böylece yüzeydeki ve gömülü kalıntıları ayırt edebilirim.
- *Kabul:* Kalıntı başına SASA değeri (Å²) ve toplam SASA döner; renklendirme 3B'ye uygulanır.

**US-08 (M)** — Bir araştırmacı olarak, iki yapıyı seçip karşılaştırmak ve RMSD değerini görmek istiyorum; böylece iki yapı arasındaki konformasyon farkını sayısal ve görsel olarak değerlendirebilirim.
- *Kabul:* Sonuç RMSD (Å), eşleşen kalıntı sayısı ve dizi özdeşliğini içerir; iki yapı farklı renklerle üst üste 3B'de gösterilir.

**US-09 (M)** — Bir kullanıcı olarak, birbiriyle ilgisiz iki yapıyı karşılaştırmaya çalıştığımda açıklayıcı bir hata görmek istiyorum; böylece anlamsız bir RMSD'ye güvenmem.
- *Kabul:* Eşleşen kalıntı < 10 veya dizi özdeşliği < %30 ise `422 SEQUENCES_NOT_SIMILAR` ve nedenini açıklayan mesaj döner (ör. 1UBQ ile 4HHB zincir A).

**US-10 (S)** — Bir kullanıcı olarak, yüklediğim yapıları ve yaptığım karşılaştırmaları oturumum boyunca listede görmek istiyorum; böylece işime kaldığım yerden devam edebilirim.
- *Kabul:* Anonim oturum çerezi ile yalnızca kendi yapıların listelenir; yapı silinebilir.

**US-11 (C)** — Bir araştırmacı olarak, Ramachandran ve SASA sonuçlarını CSV olarak indirmek istiyorum; böylece verileri başka araçlarda kullanabilirim.

**US-12 (M)** — Bir işletmeci/değerlendirici olarak, uygulamanın ayakta olduğunu `GET /health` ile doğrulamak istiyorum; böylece dağıtımın sağlıklı olduğunu görebilirim.
- *Kabul:* Sağlıklıysa `200 {"status":"ok"}`; veritabanına ulaşılamıyorsa `503`.

## MVP Kapsamı

Canlıya alınacak çekirdek ürün. Kapsam, US-01…US-10 ve US-12'yi içerir. US-07'nin SASA hesabı ve API'si uygulandı; 3B'de SASA'ya göre renklendirme ve kalıntı grafiği de uygulandı. US-11'de Ramachandran ve temas listesi CSV olarak indirilebilir; SASA için CSV yoktur.

### Özellik Listesi

| ID | Özellik | Öncelik | Ana sorumlu |
|---|---|---|---|
| F-01 | PDB ID ile RCSB'den yükleme + doğrulama | M | Harun |
| F-02 | `.pdb` dosyası yükleme (≤ 5 MB) + ayrıştırma/doğrulama | M | Harun |
| F-03 | Gömülü örnek (1CRN) ve örnek kısayolları | M | Harun |
| F-04 | 3B görüntüleyici (stil + renk şemaları) | M | Harun + Çınar |
| F-05 | Ramachandran hesabı + grafik | M | Harun + Çınar |
| F-06 | Cα temas haritası + grafik | M | Harun + Çınar |
| F-07 | SASA (Shrake-Rupley) + renklendirme | S | Çağan + Çınar |
| F-08 | Yapı karşılaştırma (dizi hizalama + Kabsch + RMSD) + üst üste 3B | M | Harun |
| F-09 | Anonim oturum, geçmiş listesi, silme | S | Harun |
| F-10 | `GET /health`, hata kodları, yapılandırılmış loglama | M | Harun + Ethem |
| F-11 | Docker, CI (lint + test), Render'a canlı dağıtım | M | Harun + Ethem |

### Başarı Ölçütleri

- Canlı URL dışarıdan erişilebilir; `GET /health` → `200`.
- Demo akışı canlıda baştan sona çalışır: yapı yükle → 3B incele → Ramachandran/temas haritası → karşılaştır → hata senaryosu.
- Hedef (ölçülmedi): ≤ 1000 kalıntılık bir yapıda her analiz isteği ortalama **< 3 sn**. Sistematik performans ölçümü yapılmamıştır (bkz. `docs/04_TEST_REPORT.md`, Bilinen Kısıtlar).
- Hedef: servis katmanında anlamlı kapsama (**≥ %80** satır kapsaması) ve en az 25 otomatik test.
- Son CI koşusu yeşil; zorunlu doküman başlıkları eksiksiz; repoda `.env` yok.

### Haftalık Plan

> Not: Plan, teslim tarihine (31 Aralık 2026) göre sıkıştırılmıştır; geliştirme fiilen yaklaşık üç haftada, PR tabanlı küçük adımlarla yürütülmüştür.

| Hafta | Hedefler | Çıktı |
|---|---|---|
| 1 | Repo iskeleti, `CLAUDE.md`/`AGENTS.md`, PRD + mimari; `/health`, Docker, CI (boş testle yeşil), **ilk Render dağıtımı**; DB modelleri; PDB ayrıştırıcı | Canlı URL'de `/health` çalışıyor |
| 2 | Ramachandran ve temas haritası servisleri + endpoint + testler; 3B görüntüleyici ve yapı yükleme arayüzü | Tek yapı analizi uçtan uca |
| 3 | RCSB istemcisi ve dosya yükleme; süperpozisyon/RMSD servisi + API; karşılaştırma arayüzü; anonim oturum | Karşılaştırma + hata senaryosu |
| 4 | Hata yönetimi cilası, performans ölçümü, `03_AI_WORKFLOW.md` ve `04_TEST_REPORT.md`, README, demo videosu, `SUBMISSION.json` | Teslime hazır sürüm |
| 5 (tampon) | Eksik/kalan işler, canlıda son kontrol, yeşil CI linki | Teslim |

### Ekip ve Rol Dağılımı

| Kişi | Rol | Sorumluluk |
|---|---|---|
| Harun Aydemir | Koordinasyon, çekirdek backend ve altyapı | Servis katmanı (parser, Ramachandran, temas, süperpozisyon), API uç noktaları, RCSB istemcisi, veritabanı, arayüzün ilk sürümü, Docker, GitHub Actions, Render dağıtımı, dokümanlar |
| Cagan Enes Simsek | Backend (biyoinformatik) | SASA servisi ve API'si (`sasa.py`, `GET /api/structures/{id}/sasa`) ve testleri |
| Çınar Can Mızrak | Frontend ve görselleştirme | Arayüz cilası (yükleniyor göstergesi, boş durum mesajları, mobil düzen), CSV indirme, SASA'ya göre 3B renklendirme ve kalıntı grafiği, README ekran görüntüleri |
| İbrahim Ethem Erarslan | Test, CI ve dokümantasyon | Test boşluklarının kapatılması, Docker Compose smoke testi (CI), `/health` için OpenAPI örnekleri, test raporu güncellemeleri |

### Varsayımlar ve Kısıtlar

- Ücretsiz bulut katmanında servis boşta uykuya geçebilir (ilk istek 30–60 sn sürebilir); veritabanı diski **kalıcı varsayılmaz**.
- Yalnızca legacy **PDB** biçimi desteklenir; yalnızca mmCIF olarak sunulan çok büyük yapılar kapsam dışıdır.
- Her yapıda yalnızca ilk model ve standart amino asit kalıntıları analiz edilir.
- Karşılaştırma **dizi tabanlıdır**: dizisi birbirinden çok farklı ama yapısal olarak benzer proteinler (uzak homologlar) desteklenmez.

### Riskler ve Önlemler

| Risk | Etki | Önlem |
|---|---|---|
| RCSB'ye erişilemez (demo anında) | Yapı yüklenemez | Gömülü 1CRN örneği; zaman aşımı + anlaşılır `502` hatası; demo öncesi yapıları önceden yükleme |
| Ücretsiz sunucu uykuda / yavaş | Demo gecikir | Demo öncesi `/health` ile ısıtma; videoda bekleme kırpılır |
| CDN (3Dmol/Plotly) erişilemez | Arayüz bozulur | Sabit sürüm + yedek CDN adresi; demo öncesi kontrol |
| Büyük yapıda yavaş analiz | Zaman aşımı | Yükleme limiti, temas haritasında seyrek (sparse) çıktı |
| Son haftaya yığılma | Eksik teslim | Hafta 1'de canlı dağıtım, PR tabanlı sürekli entegrasyon, tampon hafta |

## Kapsam Dışı

Bu sürümde **bilinçli olarak yapılmayacaklar**:

- Kullanıcı hesabı, giriş/kayıt ve parola yönetimi (yerine anonim oturum çerezi)
- Protein yapı **tahmini** (AlphaFold/ESMFold entegrasyonu) ve moleküler dinamik simülasyonu
- Moleküler yerleştirme (docking), ligand/bağlanma cebi analizi
- mmCIF/BinaryCIF biçimi ve çok büyük kompleksler (ör. ribozom)
- Dizi benzerliği düşük (uzak homolog) proteinler için yapı tabanlı hizalama (TM-align, DALI vb.)
- Çok modelli NMR topluluklarının tüm modellerinin analizi (yalnızca model 0)
- Tam kapsamlı yapı doğrulama (MolProbity eşdeğeri; rotamer, clash skoru)
- Ödeme, e-posta/SMS bildirimi, yönetici paneli, mobil uygulama
- Çok dilli arayüz (yalnızca Türkçe)
