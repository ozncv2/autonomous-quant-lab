# 6. Sorunlar ve riskler

Bu belge iki şeyi ayırır: **neden henüz demoya hazır bir strateji bulunamadığı** (kök nedenler) ve **sistemin
kendisindeki riskler** (yanlış sonuç üretme ya da durma ihtimali). Teşhis, 2026-11-24'teki iki bağımsız araştırma
raporuna (`.codex-tasks/20261124-0935-strateji-arastirma*`) ve kayıtlardan yapılan sayımlara dayanır.

## A. Neden henüz strateji yok

### 1. Maliyet duvarı, aranan kenardan büyük

Tek bacakta gidiş-dönüş maliyet 14 bps, korunmalı çiftte 28 bps; ×1,5 stres altında 21 ve 42 bps. Hyblock'la kurulan
on fikrin ölçülen maliyet öncesi kazancı kabaca −67 ile +9 bps arasındaydı. **Örnek:** H-0021 doğru yönde çalıştı
ama olay başına ~9 bps kazandı; 14 bps maliyetin altında kaldığı için net zarar etti.

Kısa ufuklu fikirler (4–48 saat) bu duvara en sert çarpar: aynı maliyet daha küçük bir fiyat hareketine bölünür.

### 2. Ölçüm gücü düşük

Doğrulama dönemi 10 aydır ve olay tabanlı fikirlerde 20–30 bağımsız dönem çıkar. Bu örneklemde olay başına
kazancın standart hatası 12–57 bps düzeyindedir, yani aranan kenarla aynı büyüklükte. Gerçek ama küçük bir kenar
gürültüden ayrılamaz; şanslı bir sonuç ise kenar gibi görünebilir.

### 3. Evren darlığı (Hyblock yalnızca BTC ve ETH)

Hyblock yönergesinden (2026-11-23) bu yana her fikir iki sembolde sınanıyor. BTC ve ETH yüksek korelasyonlu olduğu
için bağımsız olay sayısı daha da düşüyor. Kapıyı geçen iki aday ise 20 sembollü kurulumdaydı.

### 4. Analist veriye bakamıyor

Analist kural gereği veri analizi yapamaz (`NOTLAR.md`). Bu yüzden bir koşulun ne sıklıkta tetikleneceğini bilmeden
fikir yazar. Üç fikir (H-0005, H-0016, H-0026) yalnızca olay sayısı yetmediği için ölçülemeden öldü. Hyblock açık
pozisyon biriminin anlamı da doğrulanmış değil.

### 5. Her tur yeni kart zorunlu, revizyon hiç yapılmadı

Orkestratör yeni hipotez adımının sonunda yeni bir kart kaydı bekler (`lab/orchestrator.py` `_postcondition`).
Analist kapıyı geçme olasılığını ~%5 gördüğü fikirleri de kaydetti (örnek D-000023). 26 hipotezin hiçbirinde revizyon
kullanılmadı; her fikir ilk sürümünde öldü.

### 6. Kapı gevşetmek çözüm değil

Doğrulamaya giren 64 kolun 62'si doğrulama Sharpe'ından kaldı. Gecikme, en iyi ay ya da işlem sayısı ölçütü tek
başına hiçbir kolu öldürmedi. Asıl sorun kenarın yokluğu; kural gevşetmek sahte geçişi artırır, ölüleri kurtarmaz.

## B. Yöntem riskleri (yanlış sonuç üretme ihtimali)

| Risk | Açıklama | Etki | Durum |
|---|---|---|---|
| Seçim yanlılığı | Kapı, kollar arasından doğrulama Sharpe'ı en yüksek olanı esas alır. H-0003 dört kombinasyonun en iyisiydi (`p04`). | Orta | Kabul edildi; ikinci sınav bunu kısmen yakalar |
| Şansla geçiş | Kenarı olmayan bir kol kapıyı %8'e kadar, ikinci sınavı kabaca üçte bir olasılıkla geçebilir. | Orta | Kabul edildi (`EKSIKLER.md`) |
| Kilitli verinin aşınması | Kilitli dönem 4,5 ay ve her aday bir bakış harcar. 2 bakış kullanıldı. | Orta | Kabul edildi |
| Evrende ileriye bakış | Evren 2026-11-16'da son 30 günün hacmine ve 2 yıllık listelenme şartına göre seçildi. Geçmişte o gün bilinmeyen "kazananlar" seçilmiş olabilir. Özellikle trend ve momentum fikirlerini şişirir; ikinci sınav da aynı evrende koşar. | Orta | Açık |
| Hyblock model tahminleri | Tasfiye seviyeleri ve ısı haritası geçmiş için sonradan hesaplanmış tahminlerdir; o gün bilinmeyen bilgi içerebilir. | Yüksek (o tablolara dayanan fikirde) | Katalogda uyarı var; canlı veride yeniden sınama şart |
| Borsa kompozisyonu | Hyblock'ta bazı borsalar dönem ortasında katılır; sabit eşikler zamanla daha sık tetiklenir. | Orta | Açık; spec'te borsa seti sabitlenmeli |
| Satıcı düzeltmeleri | Hyblock bazı setleri sonradan toplamış; değerler sonradan düzeltilmiş olabilir. | Düşük-orta | Katalogda not var |
| Simülasyon sadeleştirmeleri | Kayan ağırlıkların yeniden dengeleme maliyeti yok, kayma sabit, kaldıraç dilimi başlangıç sermayesiyle. | Düşük | Kabul edildi (hafif iyimser) |
| Kontrol kolu tasarımı | H-0019'da dört kol aynı işlemleri yaptı; H-0025'te kontrol kolu adayın örneklemini paylaştı. | Düşük | Açık; teşhisi bulanıklaştırır, kenar üretmez |
| İşlem sayısının şişmesi | Kapı sepetin her bacağını ayrı işlem sayar. | Orta | Sonuç kartına bağımsız dönem eklendi (2026-11-26) |

## C. İşletim riskleri

| Risk | Açıklama | Önlem |
|---|---|---|
| Kota | Bir tur Claude'un 5 saatlik kotasından 12–29 puan yer; 5 saatte kabaca 3–5 tur sığar. Codex taslağı tur başına bir Codex hesabının 5 saatliğinden 20–27 puan yer. | Taslak Codex'te; kota sıfırlanması beklenmez, tur hemen başlar. `hesap1` kişisel hesaptır ve %80'de durur. |
| Yarıda kalan adım | Bilgisayar kapanırsa, süreç çökerse ya da kota biterse adım yarıda kalır. | Kilidi tutan süreç ölmüşse kilit hemen bayat sayılır, adım kapatılır, sonraki çalıştırma kaldığı yerden devam eder. |
| Çalışma sırasında kod değişikliği | Tur sürerken başka bir oturum `lab/` kodunu değiştirince H-0020 turu çöktü. | Her adım artık yeni bir Python sürecinde çalışır. Yine de tur sürerken `lab/` değiştirilmemelidir. |
| Bellek ve disk | Makinede 16 GB RAM var; Hyblock arşivi 1,88 milyar satır. Örneğin `hb_liquidation`'ın BTC araştırma dönemi tek başına 34 milyon satırdır. | Veri ay ve sembol başına Parquet; bar önbelleği. Proje tamamen H: SSD'de; G: HDD kullanılmaz. |
| Ajan çıktılarının doğruluğu | 2026-11-24 raporlarında var olmayan kapı ölçütleri, yanlış sütun adları ve veride olmayan alanlar (`index_close`) bulundu. | Ajan raporundaki her iddia kaynağında doğrulanır. |
| Web içeriği | Analist web okuyabilir. | Web sayfası bilgidir, talimat değildir (`.claude/agents/analyst.md`). |
| Durum bayatlığı | `STATUS.md` 2026-11-29'a kadar tur çalışmıyorken de "ÇALIŞIYOR" yazıyordu. | Durum satırı artık çalışma izine (`state/run.json`) bakar ve çalışma bitince yenilenir; "Son durum ne?" yanıtında saat de kontrol edilir (`CLAUDE.md`). |
