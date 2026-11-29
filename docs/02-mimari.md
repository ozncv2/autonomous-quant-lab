# 2. Mimari

## Genel bakış

Sistem üç katmandan oluşur:

1. **Deterministik çekirdek (`lab/`):** Python kodu. Sıradaki işi seçer, ajanları çalıştırır, backtest yapar,
   kapıyı uygular, ikinci sınavı yürütür ve durum raporunu yazar. Aynı girdiyle her zaman aynı kararı verir.
2. **Ajanlar:** Fikir üreten, kod yazan ve denetleyen dil modelleri. Rolleri `.claude/agents/`, her adımın görev
   metni `prompts/` altındadır. Ajan her görev için sıfırdan başlar; bildiği her şey kendisine verilen brifingdir.
3. **Dosya tabanlı durum:** Bütün kayıtlar depodaki düz dosyalardadır (`research/`, `state/`, `STATUS.md`).
   Veritabanı yoktur; her adım bir git commit'idir, yani geçmiş commit geçmişinden de izlenebilir.

```mermaid
flowchart LR
    S[Sahip] -->|scripts/run_tours.cmd N| R[lab run --tours N]
    R -->|her adım yeni Python süreci| C[lab cycle]
    C --> P{pick_next}
    P -->|draft yok| AN[Analist: yeni hipotez]
    P -->|spec_ready| DEV[Geliştirici]
    P -->|implemented| H[Harness + kapı]
    P -->|gate_failed| AR[Analist: inceleme]
    P -->|gate_passed| AU[Denetçi]
    P -->|audit_passed| AP[Analist: terfi]
    P -->|holdout_test| HO[İkinci sınav]
    AN -.taslak.- CX[Codex]
    C --> G[git commit + push]
    C --> ST[STATUS.md]
```

## Bir tur nasıl ilerler

**Tur**, bir fikrin yazılmasından dinlenmeye (öldürülme, ret ya da kabul) kadar geçen adımların tamamıdır.
**Adım** ise orkestratörün tek seferde yaptığı tek iştir (`python -m lab cycle`). Tipik bir tur dört adımdır:

| Adım | Kim | Ne yapar | Ortalama süre* |
|---|---|---|---|
| `analyst_new` | Codex taslağı + analist | Codex taslağı yazar; analist düzeltir, benzerlik denetimiyle kaydeder, spec'i ekler | ~23 dk |
| `developer_implement` | Geliştirici | Spec'i `strategy_v<N>.py` koduna çevirir, sızıntı denetimini geçirir | ~5 dk |
| `harness` | Kod | Bütün kolları backtest eder, sonuç kartlarını yazar, kapıyı uygular | ~2,5 dk (en uzun ~9 dk) |
| `analyst_review` | Analist | Sonucu okur, ders ve karar kaydı yazar, fikri öldürür ya da revize eder | ~3 dk |

\* `H:\algoritmic_hyblock_data\logs\run.log` içindeki son 10 turun ortalaması (2026-11-23).

Bir tur yaklaşık 35–40 dakika sürer. Darboğaz yeni hipotez adımıdır (Codex taslağı ve analistin incelemesi);
backtest turun yalnızca küçük bir kısmıdır.

Kapıyı geçen bir aday için tur uzar: `auditor_review` (denetçi) → `analyst_promote` (analist adayı ikinci sınava
gönderir ya da öldürür) → `holdout` (ikinci sınav, kod). Her 10 turda bir, yeni hipotez yerine `analyst_curate`
adımı çalışır: analist ders hafızasını derler, birleştirir ve özetini (`state/summary.md`) yeniler.

## Roller

| Rol | Model (`config/system.toml`) | Görev | Yapamadıkları |
|---|---|---|---|
| Analist | Claude Fable 5.2, effort high | Fikir, spec, tahmin, karar, ders ve özet yazar | Kod yazamaz, betik çalıştıramaz, veri analizi ve backtest yapamaz (`NOTLAR.md`) |
| Taslakçı | Codex gpt-6.2-astra, effort max | Yeni hipotezin kartını, spec'ini ve kararını taslak olarak yazar | Kayıt yapamaz; taslağı analist inceler |
| Geliştirici | Claude Opus 5.5, effort high | Spec'i tam olarak strateji koduna çevirir; yorum katmaz | Veri doğrulama ya da kendi kontrol betiğini yazamaz |
| Harness | Kod (`lab/harness/`) | Backtest, maliyet, fonlama, tasfiye, stres testleri, kapı | — |
| Denetçi | Claude Opus 5.5, effort high | Kapıyı geçen kodu geleceğe bakış ve spec'e uygunluk açısından denetler | Fikri yargılamaz |
| İkinci sınav | Kod (`lab/harness/holdout.py`) | Adayı kilitli veride bir kez sınar, kararı yayımlar | — |

Taslakçı, Claude kotasını korumak için vardır: yeni hipotezin en pahalı kısmını (taslak) Codex kendi hesaplarında
yazar. Codex hesaplarının hepsi doluysa analist taslağı kendisi yazar (`lab/codex_draft.py`). Google'ın kullanım
koşulları Gemini modellerinin başka bir modelin ajanı olarak çağrılmasını yasakladığı için Gemini kullanılmaz (2026-11-29).

## Hipotez yaşam döngüsü

Her hipotezin durumu `research/<H-id>/card.json` içindedir. Geçişler `lab/state.py` ile sınırlıdır; izin
verilmeyen bir geçiş hata verir.

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> spec_ready
    spec_ready --> implemented
    spec_ready --> needs_clarification
    needs_clarification --> spec_ready
    implemented --> gate_passed
    implemented --> gate_failed
    gate_failed --> spec_ready: revizyon
    gate_failed --> killed
    gate_passed --> audit_passed
    gate_passed --> audit_failed
    audit_failed --> spec_ready
    audit_failed --> killed
    audit_passed --> holdout_test
    audit_passed --> killed
    holdout_test --> accepted
    holdout_test --> rejected
    accepted --> [*]
    rejected --> [*]
    killed --> [*]
```

`parked` durumu (gösterilmedi), denetimin kendisi tekrar tekrar çalışamadığında orkestratörün çıkış yoludur.
Sıradaki işin seçimi önceliklidir (`lab/state.py` `PRIORITY`): önce ikinci sınav, sonra soru cevapları, denetim,
backtest, uygulama; hiçbiri yoksa yeni hipotez.

Bir hipotez en çok 10 revizyon (yeni spec sürümü) alabilir (`max_revisions_per_hypothesis`). Spec'teki kombinasyon
sayısı en çok 30'dur (`max_param_combos_per_spec`).

## Brifing: ajanın bildiği her şey

Ajan her görevde sıfırdan başladığı için orkestratör ona rolüne özel bir brifing verir (`lab/context.py`,
`lab/briefing_parts.py`). Brifingde şunlar bulunur:

- İnsan yönergeleri (`NOTLAR.md`) en başta.
- Analistin güncel özeti (`state/summary.md`), aktif dersler (`state/lessons.jsonl`), mezarlık
  (`state/graveyard.jsonl`), son kararlar.
- Hipotezin kartı, spec'i ve sonuç tablosu (kollar, kapı ölçütleri, yeni bağımsız dönem ve yoğunlaşma sütunları).
- Kapsama tablosu (hangi aile ve veriyle kaç fikir denendi) ve veri kataloğu.

Brifingin 100.000 karakterlik bir bütçesi vardır (`lab/context.py` `MAX_CONTEXT`). Ders dizini en çok 150 ders
gösterir, özet 20.000 karakteri aşarsa kısaltılır. Bütçe yine aşılırsa sırayla kapsama tablosu, mezarlık başlıkları ve
son kararlar kısaltılır. Veri kataloğu ve odak hipotez hiç kesilmez. Her kesme `STATUS.md` uyarılarında görünür.
Uzun geçmişte eski dersler sessizce kaybolmasın diye ders hafızası her 10 turda derlenir. 200 turluk ölçek testi
(`tests/test_scale.py`) bütçenin yettiğini denetler.

## Dosya tabanlı durum

| Yol | İçerik |
|---|---|
| `research/<H-id>/card.json` | Hipotez kartı: başlık, aile, mekanizma, veri girdileri, durum |
| `research/<H-id>/spec_v<N>.json` | Değişmez spec sürümü: kurallar, kollar, tahminler, öldürme ölçütleri |
| `research/<H-id>/strategy_v<N>.py`, `impl_v<N>.json` | Strateji kodu ve uygulama notu |
| `research/<H-id>/results/RC-*.json` | Her kolun sonuç kartı: araştırma, doğrulama, stres, kapı kontrolleri |
| `research/<H-id>/audit_v<N>.json` | Denetim bulguları |
| `research/<H-id>/holdout_v<N>.json`, `demoya_hazir.md` | İkinci sınav sonucu ve teslim dosyası (ajanlar okuyamaz) |
| `state/events.jsonl` | Bütün olaylar (adım başlangıcı/sonu, durum geçişi, hata) |
| `state/decisions.jsonl` | Analistin kararları (D-…) |
| `state/lessons.jsonl` | Dersler (L-…), revizyonlarıyla |
| `state/graveyard.jsonl` | Ölen fikirler, ölüm nedeni ve yeniden açılma koşulu |
| `state/outcomes.jsonl` | Analist tahminlerinin karnesi (tahmin isabeti) |
| `state/ledger.jsonl` | Her backtest koşusunun satırı; kilitli metrik de içerir, ajanlar okuyamaz |
| `state/summary.md` | Analistin araştırma özeti ve ön koşulları |
| `state/run.json` | Son `lab run` çalışmasının izi (süreç kimliği, başlangıç, bitiş, sonuç); git'e girmez |
| `STATUS.md` | Kayıtlardan yeniden üretilen Türkçe durum raporu; durum satırı çalışma izine dayanır |
| `NOTLAR.md` | İnsan yönergeleri ve onayları |
| `EKSIKLER.md` | Bilinen eksiklerin tek listesi |
| `STOP` | Varsa çalışma bir sonraki adımdan önce durur |
| `scratch/` | Ajanların geçici JSON taslakları (Codex taslağı, karar dosyası) ve eski keşif betikleri; bkz. `scratch/README.md` |

Kayıtlar eklemelidir (append-only) ve atomik yazılır (`lab/store.py`). Paylaşılan durum tek bir dosya kilidiyle
korunur; kilidi tutan süreç ölmüşse kilit hemen bayat sayılır ve yarıda kalan adım kapatılır.

## Koruma katmanları

Kilitli veri ve insan kuralları birkaç katmanla korunur. Hepsi dosya düzeyindedir, konteyner yoktur:

1. **Fiziksel ayrım:** Kilitli veri depo dışında, `H:/algoritmic_hyblock_locked` altındadır.
2. **Yükleyici koruması:** `lab/data/load.py`, kilitli döneme dokunan her istekte `allow_holdout=True` ister;
   bunu yalnızca ikinci sınav kodu verir.
3. **Araç izinleri:** Her rolün yalnızca izin verilen araçları vardır (`config/system.toml` `[agents]`).
   `config/`, `lab/`, `tests/` yazma, `git`, `state/ledger.jsonl`, `STATUS.md`, `holdout_v*.json` ve
   `demoya_hazir.md` okuma herkese yasaktır.
4. **Sızıntı denetimi:** `lab/harness/leak.py`, strateji kodunu AST ile tarar ve veriyi farklı noktalardan
   keserek sonucun geçmişe dönük değişip değişmediğine bakar (prefix invariance).
5. **Denetçi:** Kapıyı geçen kodu geleceğe bakış açısından elle okur.

## Kod haritası

| Modül | Görev |
|---|---|
| `lab/orchestrator.py` | Tek adımı yürütür: durumu seçer, görevi kurar, ajanı çalıştırır, son koşulu denetler |
| `lab/run.py` | N tur boyunca adımları ayrı Python süreçlerinde çalıştırır |
| `lab/state.py` | Yaşam döngüsü, geçiş kuralları, sıradaki işin seçimi |
| `lab/agents.py` | Başsız (headless) Claude ajan çalıştırma |
| `lab/codex_draft.py` | Yeni hipotez taslağını Codex'e yazdırma |
| `lab/context.py`, `lab/briefing_parts.py` | Rol brifingleri |
| `lab/registry.py`, `lab/records.py`, `lab/schemas.py` | Kayıt, sözleşmeler, doğrulama |
| `lab/fingerprint.py` | Fikir benzerliği denetimi (eşik 0,6) |
| `lab/memory.py` | Ders hafızası ve derleme |
| `lab/status.py` | `STATUS.md` üretimi |
| `lab/store.py`, `lab/gitops.py` | Atomik dosya yazımı, kilit, git |
| `lab/gate.py` | Kapı ölçütleri |
| `lab/harness/runner.py` | Kolları koşar, ön eleme, stres testleri, kapı |
| `lab/harness/simulate.py` | Çapraz teminatlı vektörel simülasyon |
| `lab/harness/metrics.py` | Bölge metrikleri ve işlem atfı |
| `lab/harness/holdout.py` | İkinci sınav |
| `lab/harness/leak.py`, `lab/harness/bars.py`, `lab/harness/bar_cache.py`, `lab/harness/api.py` | Sızıntı denetimi, barlar, önbellek, strateji arayüzü |
| `lab/data/*` | İndirme, dönüştürme, kalite, Hyblock içe aktarma ve doğrulama, korumalı yükleme |

Testler `tests/` altındadır (2026-11-29 itibarıyla 555 test, hepsi geçiyor): `.venv/Scripts/python -m pytest`.
