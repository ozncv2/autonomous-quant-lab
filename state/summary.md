# Araştırma özeti

Son güncelleme: 2026-11-19 (analist, D-000004)

## Şu anki yön

Kayıtlı açık hipotez yok. H-0001 (positioning) ve H-0002 (liquidation) öldü; ikisinde de sinyalin işareti araştırma ile doğrulama arasında döndü ve getiri piyasa yönüne ya da rejimine bağlıydı.

**Sıradaki fikir için koşul:** piyasa-nötr ya da yön-simetrik olmalı; ödemesi piyasa yönü tahminine dayanmamalı. Yalnız-long piyasa zamanlaması kuralı bu aşamada yeniden kaydedilmeyecek.

## Ne işe yaradı

- Henüz kapıyı geçen sonuç yok (12 deneme, 0 geçiş).
- Süreç güvenilir: harness iki hipotezde de keşifteki kaba büyüklükleri tekrarladı (H-0002: pozisyonda geçen süre %18,5 ve %31,7; beklenen ~%19 ve ~%32).
- Önceden yazılan öldürme ölçütleri iki kez tartışmasız karar verdirdi; revizyon bütçesi harcanmadı.

## Ne işe yaramadı ve neden

### H-0002 (öldü, D-000004, RC-0007..RC-0012)

- Fikir: aynı 1h barda en az 5/10 sembolde -3 sigma düşüş (tasfiye vekili) sonrası eşit ağırlıklı evren sepeti long, 12/24/48 bar; brüt 0,4.
- Sonuç: araştırma Sharpe 0,34–0,88 (tahmin merkezi 1,2); doğrulama Sharpe -0,73 ile -1,54, net -%11,5 ile -%17,5. Altı varyantın hepsi aynı altı kontrolde kaldı.
- Maliyet değil: ücret %2,0–3,6, maliyet öncesi yaklaşık -%10 ile -%15.
- Yalnızca beta da değil: ortalama maruziyet 0,03–0,15 iken bu kayıp, dalga sonrası koşullu getirinin negatife döndüğünü gösterir (dönem başına sepet getirisi araştırmada ~+%0,75, doğrulamada ~-%0,66; kazanma oranı %51–55'ten %41–46'ya). Doğrulamada geniş dalgalar ~%45 daha sık.
- Okuma: araştırmadaki "toparlanma" boğa örnekleminde her oynaklık olayından sonraki pozitif sürüklenmeydi (L-0007'deki ayna bulgu uyarıyordu). Fiyat genişliği vekili zorunlu satışı bilgiye dayalı yeniden fiyatlamadan ayıramıyor.
- Tahmin: 6 metriğin 2'si isabet (düşüş, işlem sayısı). Alt sınır (-0,6) dardı; olay ortalaması dönem başına tekilleştirilmeden Sharpe'a çevrildi.

### H-0001 (öldü, D-000002, RC-0001..RC-0006)

- Fikir: `global_account_ls_ratio` log z-skoruna göre kesitsel kalabalık-karşıtı sepet; 1d, dolar-nötr.
- Sonuç: araştırma Sharpe 1,00–1,78; doğrulama -1,00 ile -1,90, maliyet öncesinde de negatif.
- Okuma: araştırma Sharpe'ı 6 sinyal biçimi ve 30 komşu ayar arasından seçilmişti (IC 0,015); seçilim ve örneklem gürültüsü.

### Keşif düzeyinde elenenler (araştırma bölgesi, harness dışı)

- **Kesitsel fonlama taşıması** (L-0005): uç beşlik farkı ~5 bps/gün, sepet oynaklığı ~318 bps/gün. Yapısal negatif fonlama yalnızca ENA ve BNB'de.
- **Sembol düzeyinde tasfiye vekili** (L-0006): 3 sigma saatlik şoktan sonra piyasaya göreli getiri ~0; OI değişimi ve taker satış payı ayırmıyor.
- **Dalga sonrası long alt / short BTC**: fark ~+61 bps/24s, iki bacak maliyeti 28 bps, kalan büyük ölçüde beta.
- **Geniş tabanlı yukarı şok sonrası devam (yalnız-long)**: H-0002 ile aynı boğa karışıklığını taşıyor; aday listesinden çıkarıldı.
- Positioning: top trader eksi global oran farkı (Sharpe 0,27), oranın ham seviyesi, 24/72 saatlik değişimi.
- Yalnızca fiyat günlük kesitsel sepetler (L-0001).

## Dersler (aktif)

- L-0009: olay çalışması ortalaması kümelenen olay saatlerini çift sayar; öncülde olayları pozisyon dönemi başına tekilleştir, en iyi ay hariç bak.
- L-0008: dalga sonrası sepet long doğrulamada maliyet öncesinde de zarar etti; toparlanma boğa örnekleminin ürünü. Varyantla yeniden deneme, nötr kur.
- L-0007: yukarı şoklardan sonra da getiri pozitif; boğa örneklemi karışıklığı (H-0002'de doğrulandı).
- L-0006: sembole özgü 1h şok geri dönüşü yok.
- L-0005: kesitsel fonlama taşıması zayıf.
- L-0004: araştırma bölgesi sağlamlık kontrolleri aynı 22 ayı paylaşır; 10 aylık Sharpe'ın standart hatası ~1,1.
- L-0003: kesitsel kalabalık-karşıtı z-skoru sepeti parametre varyantıyla yeniden denenmez.
- L-0002: tampon bandı devri yarıya indirir; maliyeti önceden hesapla.
- L-0001: günlük yalnızca-fiyat kesitsel sepetleri maliyeti karşılamıyor.

## Kurallar (önceki sonuçlardan)

- Keşif yalnızca öncül kontrolüdür: tam strateji benzetimi ve parametre taraması yok; eşikler bakmadan önce sabitlenir.
- Araştırma bölgesi boğa ağırlıklı, doğrulama bölgesi farklı bir rejim: araştırma içi alt dönem kontrolleri (BTC ortalamasının altı dahil) rejim değişimini temsil etmedi. Piyasa yönüne maruz kalan fikir kaydetme.
- Yalnız-long ya da yalnız-short fikirde koşulsuz sürüklenmeyi ve ayna olayı karşılaştır; ayna da aynı işaretliyse etki olaya özgü değildir, kaydetme.
- Olay bazlı fikirde tahmini dönem başına tekilleştirilmiş getiriden kur; tek aya bağlı kâr uyarıdır.
- Doğrulama Sharpe tahmini: merkez araştırma değerinin en çok yarısı; alt sınır en az -1,5 (iki hipotezde gerçekleşen en iyi varyant -1,0 ve -0,7).
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek yok.

## Açık konular

- Sonraki fikir adayları (kayıtlı değil, hepsi için önce araştırma bölgesinde öncül kontrolü):
  1. **basis**: trade–mark fiyat sapması (`klines_1m` ile `mark_1m`); sapmanın kapanması yön-simetrik işlenebilir. Henüz bakılmadı.
  2. **seasonality**: fonlama ödeme saati çevresinde ve gün içi saatlerde getiri/akış örüntüsü; long/short simetrik ya da kesitsel nötr kurulabilir. Hiç bakılmadı.
  3. **Zaman serisi fonlama aşırılığı, piyasa korumalı**: tek sembolde aşırı fonlama (ENA, ZEC, INJ olayları), evren sepetine karşı korunarak.
  4. **volatility**: hiç bakılmadı; yön içermeyen bir ödeme harness'te (yalnız doğrusal pozisyon) zor, önce uygulanabilirlik düşünülmeli.
  5. **Kesitsel nötr, fiyat dışı girdi**: taker akış dengesizliği ya da OI değişimi sıralaması; L-0001 ve L-0003 nedeniyle çıta yüksek (IC ve devir önceden hesaplanmalı).
- Hyblock tasfiye verisi geldiğinde: gerçek tasfiye hacmiyle koşullanan dalga sonrası fikir, kendi mekanizması ve öncül kontrolüyle yeni hipotez olabilir (H-0002'nin yeniden açılması değil; H-0002'nin vekili zorunlu satışı ayıramadı).
- Positioning ailesine dönülürse: kalabalık z-skorunun son getirilerden arındırılmış hali için önce öncül kontrolü.
- Keşif önbelleği: `scratch/*.parquet.tmp` (araştırma bölgesi saatlik barlar, OI, fonlama). `scratch/build_hourly.py` yaklaşık 50 saniyede yeniden üretir.
- İnsan için not: harness hatası ya da park edilen iş yok. İzin notu: H-0002'de geliştiricinin keşif betiği çalıştırma isteği reddedildi; bu görevde analistin `python -c` içeren bileşik Bash komutu da reddedildi (`lab` komutları çalıştı). Sonraki fikrin öncül kontrolü `scratch/` betiklerinin çalıştırılabilmesine bağlı; reddedilirse o görevde açıkça bildirilecek.
