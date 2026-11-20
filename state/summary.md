# Araştırma özeti

Son güncelleme: 2026-11-20 (analist, D-000007)

## Şu anki yön

**H-0004 sırada (`spec_ready`, spec v1, D-000007).** Aile: positioning, explore. 15m barlarda "kaybeden taraftaki hesapların kapanışı" olayı: son 4 barlık getiri kendi 30 günlük ölçeğine göre <= -2 sigma, aynı 4 barda long hesap payı (`global_account_ls_ratio`'dan L = r/(1+r)) <= -`z_thr` sigma ve OI (kontrat) düşmüş. Sembol long, eşit ağırlıklı evren short (dolar-nötr), `hold_bars` bar tut; `mirror=1` iken ayna olayda (sert yükseliş + long hesap payı artışı + OI düşüşü) sembol short. Izgara: `z_thr` 2.5/3.5 x `hold_bars` 4/16 x `mirror` 0/1 = 8 varyant. Olay ağırlığı 0,25, brüt sınır 1,5.

- Mekanizma: küçük hesaplar olağan koşulda fiyata karşı durur (düşüşte long hesap payı artar). Payın düşüşle birlikte azalması ve OI'nin düşmesi, long hesapların zorla kapandığını (stop, teminat çağrısı, tasfiye) gösterir. H-0003'ün çizgisi (L-0016), ama fiyat yerine hesap sayımı ve OI ile.
- Beklenti düşük: L-0006 fiyat şokunda OI ve taker payının ayırmadığını gösterdi; yeni bilgi yalnız hesap payı değişimi. Kapıyı geçme olasılığı ~%3-5. Tahmin (sekizde-en-iyi varyant): doğrulama Sharpe -1,2..1,8 (merkez 0,4).
- Olay sıklığı ölçülmedi (analist veri analizi yapmaz); eşikler z-skoru olarak tanımlandı. Etki sıfırsa olay başına ~6,7 bps özkaynak maliyeti kaybedilir.
- Spec'te önceden yazılı: öldürme ölçütü (8 varyantta doğrulama Sharpe < 0,3 ya da 4 `mirror=0` varyantında araştırma getirisi <= 0), tek nadirlik revizyonu (`RET_K` 1.5, `z_thr` 2.0/3.0; yalnız işlem sayısı kapısı nadirlikten kalırsa), ileri aday sırası ((3.5, 16, 0) ilk).
- Kalırsa ders: ücretsiz metrik verisindeki pozisyon izleri (OI, taker payı, hesap payı) zorunlu akışı ayırmıyor; bu çizgi Hyblock tasfiye verisine kadar kapanır.

**H-0003 ileri test adayı (`forward_test`, D-000006).** RC-0016, spec v1, `thr=0.005`, `hold_bars=16` (15m; perp işlem kapanışı mark kapanışının en az 50 bps altındaysa sembol long, evren short). Araştırma net +%9,6 (Sharpe 0,97), doğrulama +%8,4 (Sharpe 1,30, düşüş %7,0), maliyet x1,5 ile +%7,3, gecikmeyle +%10,2, en iyi ay hariç +%3,0. İleri koşu otomatik başlamaz. İleri Sharpe beklentisi merkez 0,5 (-1,0..1,5).

Genel koşul sürüyor: piyasa-nötr ya da yön-simetrik; ödeme piyasa yönü tahminine dayanmamalı.

## Ne işe yaradı

- **Tek kapı geçişi: H-0003 / RC-0016** (16 deneme). Dört varyantın sekiz bölge sonucu da pozitif.
- Ayırt edenler (L-0016): olay koşulu fiyat hareketi değil, zorunlu satışı ayıran yapısal ölçü; dolar-nötr; kenar maliyetin ~4-5 katı; dolum sonraki açılıştan.
- Önceden yazılan aday sırası ve öldürme ölçütleri kararı tartışmasız kıldı.

## H-0003 için kalan şüpheler (insan için)

1. Bağımsız bahis az: doğrulamada 21, araştırmada ~38 olay dönemi (L-0017); t ~1,2, deflated Sharpe 0,29.
2. Yoğunlaşma: doğrulama kârının %64'ü tek ayda; sembol dökümü sonuç kartında yok.
3. Kardeş varyant (4 bar) zayıf: +%2,4, en iyi ay hariç -%3,0 (L-0018).
4. Dolum gerçekçiliği: harness 2 bps kayma varsayar; sapma anında makas geniştir.

İleri test: takvimle değil dönem sayısıyla değerlendir (en az 20 dönem, ~10 ay). Yanlışlama: ilk 20 dönemde maliyet sonrası getiri <= 0 ya da ortalama dolum kayması taraf başına > 15 bps.

## Ne işe yaramadı ve neden

- **H-0002** (D-000004): geniş tabanlı -3 sigma saat sonrası sepet long. Doğrulama Sharpe -0,73/-1,54; toparlanma boğa örnekleminin ürünüydü.
- **H-0001** (D-000002): `global_account_ls_ratio` seviye z-skoruna göre günlük kesitsel kalabalık-karşıtı sepet. Araştırma Sharpe 1,0-1,8, doğrulama -1,0/-1,9.
- Öncül düzeyinde elenenler (L-0001..L-0015): işlem-mark sapmasının ayna tarafı; aşırı fonlamayı korumalı toplamak; hafta sonu geri dönüşü; 20 günlük kırılma; kesitsel taker akışı; dalga sonrası kesitsel geri dönüş; düşük oynaklık; kesitsel fonlama taşıması; sembole özgü 1h şok geri dönüşü; yalnızca-fiyat günlük sepetler.
- Mekanizma ve maliyet aritmetiğinden elenenler (kayıt yok, D-000007 alternatifleri): fonlama ödeme saati etkisi (etki fonlama büyüklüğüyle sınırlı, 20 sembolde aşırı fonlama çok nadir; ödeme anı harness sınır durumu); çeyrek saat etkisi (arXiv 2607.09426: öngörülebilir bileşen ~0,5 bp, maliyetten küçük); top trader - tüm hesap ayrışması (korunma short'ları, belirsiz bilgi); çok günlük OI boşalması sonrası toparlanma (geç giriş, az olay).

## Kurallar (önceki sonuçlardan)

- Piyasa yönüne maruz kalan fikir kaydetme; yalnız-long olayda ayna olayı ve koşulsuz sürüklenmeyi düşün.
- Maliyet aritmetiği önce: tek bacak gidiş-dönüş 14 bps, korunmalı olay 28 bps; etki en az ~50 bps/işlem. Olay ağırlığı 0,25 ile tek olay ~6,7 bps özkaynak maliyeti.
- Olay koşulu, zorunlu ya da fiyata duyarsız akışı bilgiye dayalı hareketten ayıran yapısal bir ölçü olmalı (L-0016); salt fiyat hareketi yetmedi (H-0002, L-0006).
- Doğrulama Sharpe tahmini: aralık negatifi içermeli (alt sınır en az -1,2..-1,5); puanlanan varyant en iyi doğrulama Sharpe'lı olan, varyant sayısı kadar seçilim payı ekle. Olay stratejisinde bağımsız dönem sayısını (exposure x bar / hold_bars) düşün.
- Doğrulama sonucuna bakarak işaret çevirmek, filtre ya da korunma bacağı eklemek/çıkarmak, tutma süresi ayarlamak yok.
- Analist veri analizi yapmaz; olay sıklığı bilinmiyorsa eşiği göreli (z-skoru) tanımla ve nadirlik için tek revizyonu önceden yaz.

## Açık konular

- **İnsan için (H-0003):** getiri dosyasından (`R-000031`) dönem ve sembol bazında döküm: en iyi 3 dönem ve en iyi sembol hariç kâr. Sonuç kartına bağımsız dönem sayısı ve en büyük sembol payı eklenirse terfi kararları sağlamlaşır.
- **İnsan için (H-0004 geçerse):** olay dönemlerinin H-0003 dönemleriyle örtüşmesi ölçülmeli; yüksekse bağımsız bahis değil, aynı etkinin ikinci ölçümüdür.
- **H-0003 üzerine kurulmayacaklar:** tutma süresini uzatmak, 30 bps eşiğini yeniden denemek, korunmayı kaldırmak.
- Sonraki fikir adayları (kayıtlı değil):
  1. **Hyblock tasfiye verisiyle koşullanan sürüm:** veri gelince ilk sınanacak; H-0003 ve H-0004 vekildir.
  2. **Denenmemiş aileler** (carry_funding, seasonality, pairs, volatility, order_flow harness'te hiç koşmadı): her biri için öncül ya da maliyet engeli yukarıda; yeni fikir, nadir ve büyük kenarlı yapısal bir olay bulursa değer.
  3. **Fonlama aralığı değişimi / fonlama sınırına dayanma olayları:** yapısal ama bu 20 sembolde çok nadir; daha geniş evrenle anlamlı olur.
- Genel gözlem: bu 20 sembol ve ücretsiz veriyle sürekli işlem yapan sinyaller maliyeti karşılamadı; geçen tek aday nadir, büyük kenarlı olaylara dayanıyor. Bedeli düşük örneklem.
