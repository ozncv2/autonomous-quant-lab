# Bilinen eksikler

Sistemin bilinen eksiklerinin tek listesi. Her durum raporu bu listeyi esas alır: yeni bir eksik
bulunursa buraya eklenir, kapanan madde işaretlenir. Hedef: demo sistemine hazır strateji bulmak.
Eksiklerin arka planı ve riskler `docs/06-sorunlar-ve-riskler.md`, öneriler `docs/07-iyilestirmeler-ve-yol-haritasi.md`
içindedir.

Son güncelleme: 2026-11-29

## Altyapı

- [x] Brifing bütçesi: 60 turdan sonra dersler, ölü fikirler ve analistin özeti sessizce kesiliyordu.
- [x] Brifingden düşen eski derslerin kuralı özette yoksa kayboluyordu (sahipsiz dersler).
- [x] 60, 100 ve 200 tur için ölçek testi yoktu.
- [x] Turları kullanıcının başlatabileceği bir komut yoktu.
- [x] Kilitli veri yalnızca talimatla korunuyor: ajan izinlerinde ve strateji kodu denetiminde yasak yok.
- [x] Denetimden geçen adayın gideceği adım boştu. İkinci sınav `holdout_test` durumunu işliyor.
- [x] Uçtan uca prova testi yok (sahte bir aday, fikirden demoya hazır dosyasına kadar).
- [x] Bar açılışına denk gelen fonlama ödemesi o anda açılan yeni pozisyona yazılıyordu (2026-11-26).
- [x] Sonuç kartında bağımsız dönem, giriş barı, fiyat kazancı ve kârın en iyi ay/sembol payı yoktu (2026-11-26).
- [x] JSON şemaları sonuç kartının yeni alanlarını içermiyordu (2026-11-29, `lab export-schemas`).
- [x] `STATUS.md` tur çalışmıyorken de "ÇALIŞIYOR" yazıyordu; çalışma bitince rapor yenilenmiyordu (2026-11-29).
- [x] Analist brifingindeki kapsama tablosu kartın yalnızca ilk veri girdisini sayıyordu (2026-11-29).
- [x] 20 Hyblock veri setiyle büyüyen veri kataloğu (10.376 → 16.028 karakter) analist brifingini 200 tur ölçeğinde bütçenin üstüne çıkarıyordu; iki ölçek testi 2026-11-26'dan beri kalıyordu. Bütçe 90.000'den 100.000 karaktere çıkarıldı (2026-11-29, `lab/context.py`).
- [x] Projenin amacını, mimarisini, geçmişini ve risklerini anlatan belge yoktu (`docs/`, 2026-11-29).
- [ ] Yeni hipotez adımı her turda yeni kart kaydını zorunlu kılıyor (`lab/orchestrator.py` `_postcondition`); analist zayıf bir taslağı reddedip yeni taslak isteyemiyor.
- [ ] Spec'te fiyat kazancı, fonlama, maliyet ve bağımsız dönem tahmininin standart hatasıyla birlikte yazılması zorunlu değil.
- [ ] Kontrol kolunun adayla aynı saat, oynaklık ve devirle eşleştiği ve adaydan farklı işlem açtığı denetlenmiyor (H-0019'da dört kol aynı işlemleri yaptı).

## Strateji bulma

- [x] İkinci sınav (kilitli veri, aday başına tek bakış) kodda yok; geçme ölçütü belirlenmedi.
- [x] "Demoya hazır" teslim dosyası tanımlı değil.
- [x] Ucuz ön eleme yok: araştırma döneminde kârsız aday da sınav dönemine bakıyor.
- [x] Fikirler son başarının ailesine yöneliyor; çeşitlilik kuralı yok.
- [x] Hyblock verisi katalogda değil. Arşivin 20 veri setinin tamamı (tasfiye, seviye ve harita, açık pozisyon, hacim ve emir defteri, fonlama ve konumlanma) ham olarak içe aktarıldı ve katalogla doğrulandı (2026-11-23, 2026-11-26).
- [ ] Hyblock kullanan strateji yalnızca BTCUSDT ve ETHUSDT alıp satabiliyor (`config/data_catalog.md`). Hyblock sinyaliyle evrenin 20 sembolünde işlem açmak sahibin kararını bekliyor.
- [ ] Analist bir koşulun ne sıklıkta tetikleneceğini fikri yazarken ölçemiyor (H-0005, H-0016, H-0026 örneklem yetmediği için ölçülemedi). Gemini ile yalnızca araştırma döneminde sayım yapan keşif adımı 2026-11-26'da denendi ve Claude kotası harcamadan çalıştı; döngüye kurulması sahibin kararını bekliyor.
- [ ] Evren 2026-11-16'daki hacme ve listelenme süresine göre seçildi; geçmişin her tarihinde o gün bilinen bilgiyle kurulmuş değil. Trend ve momentum fikirlerinin sonucunu şişirebilir.
- [ ] Spot fiyat ve endeks fiyatı yok; gerçek spot–perp taşıması sınanamıyor. Hyblock'ta BTC/ETH için spot hacim ve derinlik var, spot fiyat yok.
- [ ] Hyblock'ta bazı borsalar dönem ortasında veriye katılıyor; spec'lerde borsa setini sabitleme kuralı yok, bu yüzden "tüm borsalar toplamı" üzerindeki sabit eşikler zamanla daha sık tetikleniyor.

## Bilerek kabul edilen sınırlar

- Sınav dönemi 10 ay: hiç kenarı olmayan bir sürüm de kapıyı %8'e kadar geçebilir (basit model, üst sınır).
- Birkaç sürümün en iyisi kapıyı geçebilir; raporda "önceden seçilen" ya da "en iyi çıkan" diye not düşülür. Kontrol kollarını aday saymama önerisi iki kez değerlendirildi ve alınmadı: kontrol kolu kapıyı hiç geçmedi ve analistin terfi adımı bunu yakalar.
- Kilitli veri 4,5 ay; her adayın bakışı onu biraz daha kullanılmış kılar. İkinci sınavın yalnızca sonucu (kabul ya da ret) analiste bildirilir, ayrıntısı gösterilmez.
- Kapı işlem sayısında sepetin her bacağını ayrı sayar. Bağımsız dönem sayısı sonuç kartında bilgi olarak gösterilir, kapı ölçütü değildir.
- Hyblock tasfiye seviyeleri ve ısı haritası, Hyblock'un geçmiş için sonradan hesapladığı model tahminleridir. Bunlara dayanan bir strateji bunu mekanizmasında söyler ve canlı veride yeniden sınanır.
- Simülasyon sadeleştirmeleri: kayan ağırlıkların yeniden dengeleme maliyeti yok, kayma sabit (2 bps), kaldıraç dilimi başlangıç sermayesiyle hesaplanır, yalnızca taker ücreti vardır (maker dolum modeli yok).
- 2026-11-26 fonlama düzeltmesinden önceki sonuçlar eski kuralla hesaplandı ve yeniden koşulmadı (eski hipotezler yeni kurallarla yeniden koşulmaz).
- `scratch/` içindeki eski keşif betikleri tarih olarak tutulur; sistem onları çalıştırmaz (`scratch/README.md`).
- İleri test ve canlı işlem bu sistemin kapsamı dışında.
- Otomatik başlatma yok; turları kullanıcı başlatır.
