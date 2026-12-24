# Yapay Zeka Kullanım ve Hata Günlüğü

## Kullanılan YZ Araçları

| Araç | Ne için kullanıldı |
|---|---|
| **Claude** (sohbet arayüzü) | Proje fikri seçimi, `CLAUDE.md`/`AGENTS.md`, PRD ve mimari dokümanları (Mermaid + ADR), servis/API/arayüz kodu, testler, Git/PowerShell yönlendirmesi, doküman düzeltmeleri; SASA servisi, API'si ve testleri (Çağan) |
| **Gemini** | Claude'un günlük kullanım sınırı dolduğunda kısa süreli denendi: PDB ayrıştırıcı, RCSB istemcisi ve veritabanı katmanı (PR #5–#7). Sonuç beğenilmediği için geri alındı (aşağıda, vaka 1) |
| **Claude** (sohbet arayüzü) | Kurulum ve Git/PR yönlendirmesi; CSV indirme, arayüz cilası ve SASA renklendirme kodu (Çınar) |
| **Codex** (sohbet arayüzü) | Ethem’in dokümantasyon görevi kapsamında depo kurulumu ve bu YZ kullanım vakasının kaydı |
| **GitHub Actions + ruff + pytest** | YZ çıktısının otomatik "hakemi": her PR'da lint, biçim, test ve Docker derlemesi |

### Hız kazanılan yerler

- İskelet, CI/CD ve Docker kurulumu birkaç saatte tamamlandı; `/health` ilk gün canlıya alındı.
- Doküman taslakları (PRD, mimari, ADR'ler) ve test yardımcıları (gerçekçi omurga üreten sentetik PDB) YZ ile hızlı üretildi.
- Biyoinformatik hesapları (Ramachandran, temas haritası, süperpozisyon) Biopython/NumPy üzerine küçük, test edilebilir servisler olarak yazıldı.

## Başarılı Prompt Örnekleri

1. **Rol + kısıt + onay kapısı.** İlk istem: kıdemli yazılım mimarı ve hesaplamalı biyoloji uzmanı rolü, ödevin otomatik değerlendirme kriterleri (dizin yapısı, zorunlu başlıklar, `/health`), ve "önce 3 fikir öner, ben seçince dosyaları üret" talimatı. Sonuç: 3 gerekçeli fikir; seçilen ProteoView için zorunlu başlıklara birebir uyan `CLAUDE.md`, PRD ve mimari dokümanı. İşe yaramasının sebebi, kısıtların açık yazılması ve YZ'nin onaysız ilerlememesiydi.
2. **Küçük, doğrulanabilir adımlar.** Her özellik ayrı bir istemle ve ayrı PR olarak istendi (hata sınıfları → veritabanı → yapı API'si → analizler → karşılaştırma → arayüz). Her adımın sonunda `ruff` + `pytest` çıktısı YZ'ye gösterilip bir sonraki adım ancak yeşil sonuçla alındı.
3. **Gerçek veriyle doğrulama.** Canlı sitede 1CRN (crambin) için Ramachandran sonucu YZ'ye gösterildi: 44 noktadan 35 favori, 9 izinli, 0 aykırı. YZ bunu, ilk iki kalıntının β-yaprak bölgesinde çıkmasıyla birlikte değerlendirip bölge tanımlarının değiştirilmesine gerek olmadığına, ancak "basitleştirilmiş bölgeler" kısıtının raporlanması gerektiğine karar verdi.

## YZ Hataları ve İnsan Müdahalesi

### Vaka 1: Gemini ile yazılan katmanın geri alınması (PR #5–#7 → PR #8)
- **Tarih / Araç:** İşlemler 14 Aralık 2026 tarihinde yapılıp merge edildi, 16 Aralık 2026'da 646238d durumuna geri alındı. / Gemini
- **Ne oldu:** Claude'un günlük kullanım limiti dolduğunda sürece ara vermemek için Gemini ile devam edip PDB ayrıştırma servisi (src/services/pdb_parser.py), RCSB istemcisi (src/services/rcsb_client.py) + gömülü 1CRN.pdb örneği ve SQLAlchemy veritabanı katmanı (src/models.py, src/db.py, src/crud.py) geliştirildi, main dalına merge edildi. Bu süreçte requirements.txt içinde biopython/numpy eksikliğinden kaynaklanan CI hataları ve yerel Python 3.15 ortamıyla sqlalchemy==2.0.37 arasındaki uyumsuzluklar da giderildi. Ancak Claude limiti yeniden açıldığında projede tek bir yapay zekâ akışıyla ve tutarlı bir kod tarzıyla ilerlemek istediğim için yapılan bu üç PR, revert/to-status-page dalı üzerinden PR #4 (646238d) durumuna geri alındı.
- **Nasıl tespit edildi:** İnsan incelemesi ve commit geçmişindeki tekrarlanan düzeltmeler.
- **Nasıl düzeltildi:** PR #8 ile depo, PR #4 (status-page) durumuna geri alındı. `git diff --stat 646238d HEAD` boş çıkarak içeriğin birebir eski hâle döndüğü doğrulandı. Aynı işler sonra Claude ile daha küçük adımlarla yeniden yapıldı (PR #9–#12). Ders: YZ çıktısını büyük paketler hâlinde birleştirmek yerine küçük PR'larla, CI yeşil olmadan almamak.

### Vaka 2: Yanlış kabuk sözdizimi (PowerShell ve cmd karışıklığı)
- **Tarih / Araç:** 13–16 Aralık 2026 / Claude
- **Ne oldu:** YZ, PowerShell kullanan bir ortama `cd %USERPROFILE%\...` ve `dir /a` gibi `cmd` sözdizimli komutlar verdi; ayrıca proje klasörünün yerini (Documents/Desktop) varsaydı.
- **Nasıl tespit edildi:** Terminalde `Cannot find path ...` ve `Cannot find path 'C:\a'` hataları.
- **Nasıl düzeltildi:** Komutlar PowerShell karşılıklarıyla (`$env:USERPROFILE`, `dir -Force`) değiştirildi; sonraki yönlendirmelerde kullanıcının gerçek klasörü ekran görüntüsünden okundu.

### Vaka 3: Dokümanda verilen sözlerin koda yansımaması
- **Tarih / Araç:** 17 Aralık 2026 / Claude
- **Ne oldu:** YZ'nin ilk yazdığı mimari/PRD dokümanları; `analyses` önbellek tablosu, SASA uç noktası, SRI hash'li CDN yüklemesi, Jinja2 şablonu, istek bazlı yapılandırılmış log ve `500 INTERNAL_ERROR` JSON yanıtı gibi şeyleri tarif ediyordu. Uygulama sırasında bunların bir kısmı yapılmadı veya farklı yapıldı.
- **Nasıl tespit edildi:** Teslim öncesi doküman–kod karşılaştırması (`grep` ile belgelerde geçen ifadelerin kodda aranması).
- **Nasıl düzeltildi:** PRD, mimari ve `CLAUDE.md` gerçek duruma göre güncellendi; uygulanmayan özellikler "bu sürümde uygulanmadı" diye işaretlendi.

### Vaka 4: YZ'nin kod üretirken kendi hatalarını yakalaması
- **Tarih / Araç:** 16–17 Aralık 2026 / Claude
- **Ne oldu:** YZ kodu çalıştırabileceği bir ortamda değildi (paketler kurulu değildi). Bu yüzden teslimden önce bağımsız doğrulamalar yazdı ve iki hata buldu: (a) `.gitignore`'a eklenmek istenen `data/` kuralı, gömülü örnek klasörünü (`src/data/samples`) de yok sayacaktı, kural `/data/` olarak düzeltildi; (b) "eksik Cα" birim testi yanlış satırı siliyordu, test mantığı yeniden yazıldı.
- **Nasıl tespit edildi:** Kodun yazıldığı sırada yapılan mantık incelemesi ve bağımsız doğrulama betikleri (φ/ψ açılarının sentetik geometriyle birebir uyuşması, Kabsch hizalamasının kendi hesabımızla çapraz kontrolü).
- **Nasıl düzeltildi:** Teslimden önce düzeltildi; gerçek testler kullanıcının makinesinde ve CI'da çalıştırıldı.

### Vaka 5: Biçim kuralına uymayan üretim
- **Tarih / Araç:** 17 Aralık 2026 / Claude
- **Ne oldu:** YZ'nin yazdığı iki dosya `ruff format` kurallarına uymuyordu (satır sığdırma farkları).
- **Nasıl tespit edildi:** `ruff format --check` komutu yerelde iki dosyayı raporladı.
- **Nasıl düzeltildi:** `ruff format .` ile düzeltildi; CI'daki aynı kontrol bu sınıf hataların birleşmesini engelliyor.

### Vaka 6: Hiç çalışmayan "güvenlik" kodu (SASA servisi)
- **Tarih / Araç:** 22 Aralık 2026 / Claude
- **Ne oldu:** YZ, `src/services/sasa.py` içine atom yarıçapı bilinmeyen bir element gelirse `INVALID_PDB_FILE` döndüren bir `try/except KeyError` dalı yazdı.
- **Nasıl tespit edildi:** Kapsama raporunda bu iki satır hiç çalışmadı (dosya %96). Element alanına `XX`, `Q` ve boşluk verilerek denendi; Biopython her seferinde elementi kendisi tahmin etti ve hata hiç oluşmadı. Hatayı YZ kendi kontrolüyle yakaladı.
- **Nasıl düzeltildi:** Ölü dal ve kullanılmayan import silindi; `sasa.py` %100 kapsamaya çıktı. Ders: YZ'nin "ne olur ne olmaz" diye eklediği kod gerçekte hiç çalışmayabilir; kapsama raporu bunu gösterir.

### Vaka 7: Claude'un kurulum adımlarını proje kurallarını görmeden vermesi
- **Tarih / Araç:** 22 Aralık 2026 / Claude
- **Ne oldu:** Kurulum için komut istediğimde Claude, verdiği listede `.env.example` dosyasını `.env` olarak kopyalama adımını ve projenin Python 3.12 istediğini belirtmedi. Bilgisayarımda Python 3.15.2 vardı.
- **Nasıl tespit edildi:** `CLAUDE.md` dosyasını Claude'a verip adımların kurallara uyup uymadığını sordum.
- **Nasıl düzeltildi:** Claude listeyi güncelledi: Python 3.12 ile sanal ortam (`py -3.12 -m venv .venv`) ve `.env` kopyalama adımı eklendi. Ders: YZ'ye komut sormadan önce projenin kural dosyasını vermek. 

### Vaka 8: Boş olmayan klasöre depo klonlama denemesi
- **Tarih / Araç:** 23 Aralık 2026 / Codex
- **Ne oldu:** Codex, çalışma klasöründe yalnızca geçici `outputs` ve `work` dizinleri bulunmasına rağmen depoyu doğrudan `.` içine klonlamayı denedi. Git, hedef klasör boş olmadığı için `fatal: destination path '.' already exists and is not an empty directory` hatası verdi.
- **Nasıl tespit edildi:** Klonlama komutunun gerçek terminal çıktısı hatayı açıkça raporladı; klasör içeriği yeniden kontrol edildi.
- **Nasıl düzeltildi:** Depo, geçici çalışma alanındaki açıkça belirlenmiş `work/proteoview` alt klasörüne klonlandı ve sonraki işlemler bu depo kökünde yürütüldü. Ders: Klonlamadan önce hedef dizinin gerçekten boş olduğunu varsaymak yerine içeriğini kontrol etmek.
