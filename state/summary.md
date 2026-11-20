# Araştırma özeti

Son güncelleme: 2026-11-19 (analist, D-000005)

## Şu anki yön

**H-0003 (basis, spec v1, `spec_ready`):** 15m kapanışta perp işlem fiyatı mark fiyatının 30/50 bps altındaysa sembol long, eşit ağırlıklı evren short (dolar-nötr), 4/16 bar tut. Olay ağırlığı 0,25, brüt sınır 1,5. Dört varyant; ileri aday sırası (0.005, 4), (0.005, 16), (0.003, 4), (0.003, 16).

- Mekanizma: mark spot endeksine dayanır; perp'in mark'ın altında kapanması yalnız perp tarafındaki zorunlu satışı (tasfiye vekili) gösterir. Korunma bacağı, H-0002'yi öldüren "piyasa toparlanır" varsayımını devreden çıkarır.
- Öncül zayıf: 60 dk göreli getiri +88 bps (50 bps eşik, 69 olay, 31 gün, t 1,4) ve +41 bps (30 bps eşik, 214 olay, t 1,5); dört alt dönem pozitif, ayna olay ~0. İki bacak maliyeti ~28 bps. Etkinin yarısı ilk 15 dakikada.
- Tahmin: doğrulama Sharpe merkezi 0,3 (aralık -1,5..1,6), kapıyı geçme olasılığı ~%5; `delay_profit_retained` kontrolünün kalması bekleniyor.
- Önceden tanımlı tek revizyon: yalnız gecikme kontrolü kalırsa aynı kural 5m barlarda. Dört varyantta doğrulama Sharpe < 0,3 ise öldür.

**Fikir koşulu sürüyor:** piyasa-nötr ya da yön-simetrik; ödemesi piyasa yönü tahminine dayanmamalı. Yalnız-long piyasa zamanlaması kaydedilmez.

## Ne işe yaradı

- Henüz kapıyı geçen sonuç yok (12 deneme, 0 geçiş).
- Süreç güvenilir: harness iki hipotezde de keşifteki kaba büyüklükleri tekrarladı.
- Önceden yazılan öldürme ölçütleri iki kez tartışmasız karar verdirdi; revizyon bütçesi harcanmadı.
- Öncül taraması ucuz: bu görevde on öncül ~10 dakikalık betikle denendi, dokuzu harness'e gitmeden elendi.

## Ne işe yaramadı ve neden

### Harness'te ölenler

- **H-0002** (D-000004, RC-0007..RC-0012): geniş tabanlı -3 sigma saat sonrası sepet long. Araştırma Sharpe 0,34–0,88, doğrulama -0,73/-1,54, maliyet öncesinde de zarar. Toparlanma boğa örnekleminin ürünüydü; fiyat genişliği vekili zorunlu satışı ayıramadı.
- **H-0001** (D-000002, RC-0001..RC-0006): `global_account_ls_ratio` z-skoruna göre kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0–1,8, doğrulama -1,0/-1,9. Seçilim ve örneklem gürültüsü (IC 0,015).

### Keşif düzeyinde elenenler (araştırma bölgesi, harness dışı)

Bu görevde (D-000005, L-0010..L-0015):

- **İşlem-mark sapması, yön-simetrik:** ham getiri long tarafta boğa sürüklenmesi, short tarafta negatif; mark üstü sapmada göreli dönüş yok.
- **Tek sembolde aşırı fonlama, sepet korumalı:** fonlamayı toplamak zarar (göreli fiyat -56 bps/24s, fonlama +17 bps); ENA ve BNB'ye yığılı, eşiğe göre tekdüze değil.
- **Hafta sonu hareketinin geri dönüşü:** yok (piyasa ve kesitsel sürüm).
- **20 günlük kırılma devamı (4h):** short taraf -72/-254/-375 bps; OI birikimi koşulu 1000PEPE'ye bağlı.
- **Kesitsel taker akışı eksi getiri:** sıra IC'si +0,06/+0,09 (t 3–4,7) ama getiri uzayında fark maliyet kadar; IC çarpıklık farkını ölçüyor.
- **Dalga sonrası beta-nötr kesitsel geri dönüş:** +25 bps/24s, maliyet 28 bps.
- **Düşük eksi yüksek oynaklık, beta-nötr:** ~0.

Önceki görevlerde: kesitsel fonlama taşıması (L-0005), sembol düzeyinde tasfiye vekili (L-0006), dalga sonrası long alt / short BTC, top trader eksi global oran, yalnızca-fiyat günlük kesitsel sepetler (L-0001).

## Dersler (aktif)

- L-0015: dalga sonrası kesitsel geri dönüş ve düşük oynaklık primi yok.
- L-0014: kesitsel öncülde sıra IC'sine değil getiri uzayındaki farka ve maliyete bak.
- L-0013: hafta sonu geri dönüşü yok.
- L-0012: 20 günlük kırılma yön-simetrik değil; OI koşulu tek sembole bağlı.
- L-0011: aşırı negatif fonlamayı korumalı toplamak zarar.
- L-0010: işlem-mark sapmasında göreli dönüş yalnız perp mark'ın altındayken.
- L-0009: olay ortalaması kümelenen saatleri çift sayar; dönem başına tekilleştir, en iyi ay hariç bak.
- L-0008: dalga sonrası sepet long doğrulamada zarar; nötr kur.
- L-0007: yukarı şoklardan sonra da getiri pozitif (boğa karışıklığı).
- L-0006: sembole özgü 1h şok geri dönüşü yok.
- L-0005: kesitsel fonlama taşıması zayıf.
- L-0004: araştırma içi sağlamlık kontrolleri rejim değişimini öngörmez; 10 aylık Sharpe'ın standart hatası ~1,1.
- L-0003: kalabalık-karşıtı z-skoru sepeti varyantla yeniden denenmez.
- L-0002: tampon bandı devri yarıya indirir; maliyeti önceden hesapla.
- L-0001: günlük yalnızca-fiyat kesitsel sepetleri maliyeti karşılamıyor.

## Kurallar (önceki sonuçlardan)

- Keşif yalnızca öncül kontrolüdür: tam strateji benzetimi ve parametre taraması yok; eşikler bakmadan önce betik başlığına yazılır.
- Piyasa yönüne maruz kalan fikir kaydetme. Yalnız-long ya da yalnız-short olayda ayna olayı ve koşulsuz sürüklenmeyi karşılaştır.
- Olay bazlı fikirde tahmini tekilleştirilmiş getiriden kur; tek aya ya da tek sembole bağlı kâr uyarıdır (en iyi ay, en iyi 3 gün, en iyi sembol hariç bak).
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps. Gün içi etkiler (birkaç bps) ve günlük kesitsel farklar (10–25 bps) bu maliyeti karşılamıyor; etki en az ~50 bps/işlem olmalı.
- Doğrulama Sharpe tahmini: merkez araştırma değerinin en çok yarısı; alt sınır en az -1,5.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak yok. Keşifte işareti sonradan çevrilen ilişki de kaydedilmez.

## Açık konular

- **H-0003 sonucu bekleniyor.** Kontrol edilecekler: araştırmada olay sayısı (~256 ve ~87 sembol-bar), pozisyonda geçen süre (%0,2–4), gecikme kontrolü. Geçen bir sonuç da şüpheyle okunmalı: doğrulamada yalnız ~15–50 olay günü var ve harness sapma anındaki geniş makası modellemiyor (2 bps kayma).
- Sonraki fikir adayları (kayıtlı değil, hepsi öncül kontrolü ister):
  1. **Fonlama ödeme saati çevresi** (seasonality): ödeme öncesi/sonrası fiyat baskısı; etki fonlama büyüklüğüyle sınırlı, yalnız aşırı fonlamada maliyeti aşabilir. Bakılmadı.
  2. **Gerçek tasfiye verisiyle (Hyblock) koşullanan sürüm:** H-0003'ün vekili yerine tasfiye hacmi; H-0003 sonucu buna doğrudan bilgi verir.
  3. **Fonlama ödeyenleri izlemek** (aşırı negatif fonlamada sembol short / sepet long): keşifte işaret sonradan çevrildiği için kaydedilmedi; yeni veri (doğrulama sonrası dönem ya da daha geniş evren) olmadan denenmez.
  4. **Positioning ailesi:** kalabalık z-skorunun son getirilerden arındırılmış hali; önce öncül.
- Genel gözlem (insan için): bu 20 sembol ve ücretsiz veriyle, 14 bps gidiş-dönüş maliyetinde basit fiyat/akış/fonlama/OI sinyallerinin çoğu araştırma bölgesinde bile maliyeti karşılamıyor. Daha güçlü bilgi kaynağı (tasfiye, emir defteri) ya da daha düşük maliyet varsayımı (maker dolum) olmadan geçen aday beklentisi düşük.
- Keşif önbelleği: `scratch/h_*.parquet.tmp` (saatlik; `build_hourly.py`, ~50 sn) ve `scratch/m_*.parquet.tmp` (dakikalık açılış, kapanış, işlem-mark sapması; `build_minute_basis.py`, ~60 sn).
- İzin notu: `scratch/` betikleri ve `lab` komutları çalıştı; bileşik komut içinde `sed`/heredoc reddedildi (düzenleme için Edit aracı yeterli). Park edilen iş ya da harness hatası yok.
