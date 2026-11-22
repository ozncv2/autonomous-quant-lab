# Bilinen eksikler

Sistemin bilinen eksiklerinin tek listesi. Her durum raporu bu listeyi esas alır: yeni bir eksik
bulunursa buraya eklenir, kapanan madde işaretlenir. Hedef: demo sistemine hazır strateji bulmak.

Son güncelleme: 2026-11-23

## Altyapı

- [x] Brifing bütçesi: 60 turdan sonra dersler, ölü fikirler ve analistin özeti sessizce kesiliyordu.
- [x] Brifingden düşen eski derslerin kuralı özette yoksa kayboluyordu (sahipsiz dersler).
- [x] 60, 100 ve 200 tur için ölçek testi yoktu.
- [x] Turları kullanıcının başlatabileceği bir komut yoktu.
- [x] Kilitli veri yalnızca talimatla korunuyor: ajan izinlerinde ve strateji kodu denetiminde yasak yok.
- [x] Denetimden geçen adayın gideceği adım boştu. İkinci sınav `holdout_test` durumunu işliyor.
- [x] Uçtan uca prova testi yok (sahte bir aday, fikirden demoya hazır dosyasına kadar).

## Strateji bulma

- [x] İkinci sınav (kilitli veri, aday başına tek bakış) kodda yok; geçme ölçütü belirlenmedi.
- [x] "Demoya hazır" teslim dosyası tanımlı değil.
- [x] Ucuz ön eleme yok: araştırma döneminde kârsız aday da sınav dönemine bakıyor.
- [x] Fikirler son başarının ailesine yöneliyor; çeşitlilik kuralı yok.
- [x] Hyblock verisi katalogda değil (BTC ve ETH için eklendi: likidasyon, seviye ve harita).

## Bilerek kabul edilen sınırlar

- Sınav dönemi 10 ay: hiç kenarı olmayan bir sürüm de kapıyı %8'e kadar geçebilir (basit model, üst sınır).
- Birkaç sürümün en iyisi kapıyı geçebilir; raporda "önceden seçilen" ya da "en iyi çıkan" diye not düşülür.
- Kilitli veri 4,5 ay; her adayın bakışı onu biraz daha kullanılmış kılar.
- İleri test ve canlı işlem bu sistemin kapsamı dışında.
- Otomatik başlatma yok; turları kullanıcı başlatır.
