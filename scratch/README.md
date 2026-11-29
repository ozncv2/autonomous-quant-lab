# scratch/

Ajanların geçici çalışma klasörü. Analist ve denetçi buraya yalnızca JSON yazabilir (`config/system.toml`
`analyst_tools`, `auditor_tools`). Orkestratör ve kapı bu klasördeki dosyaları sonuç olarak kullanmaz; kayıtların
asıl yeri `research/` ve `state/` klasörleridir.

| Dosya | Ne | Kim yazar |
|---|---|---|
| `codex_draft_card.json`, `codex_spec.json`, `codex_decision.json`, `codex_notes.md` | Yeni hipotez için Codex taslağı; analist inceleyip kaydeder. Yalnızca adım sürerken bulunur | `lab/codex_draft.py` |
| `used_<zaman>_codex_*` | Kullanılmış Codex taslaklarının arşivi (22 taslak × 4 dosya, 2026-11-20 – 2026-11-23) | Orkestratör, taslak kullanılınca yeniden adlandırır |
| `draft_card.json`, `spec.json`, `decision.json` | Analistin kayıt komutlarına (`lab register`, `lab add-spec`, `lab decide`) verdiği son girdiler | Analist |
| `audit_H-0003_v1.json`, `audit_H-0013_v1.json` | Denetçinin bulgu dosyaları; kesin kayıtları `research/<H-id>/audit_v1.json` içindedir | Denetçi |
| `explore_*.py`, `build_*.py`, `check_records.py` | Eski keşif betikleri (2026-11-19 – 2026-11-20) | Analist, kural değişmeden önce |

## Eski keşif betikleri hakkında

`explore_*.py`, `build_*.py` ve `check_records.py`, analistin veri analizi yapabildiği ilk günlerden kalmadır.
2026-11-19'dan beri `NOTLAR.md` yönergesiyle analist betik yazamaz ve çalıştıramaz. Bu dosyalar o dönemin izini
göstermek için tarih olarak tutulur. Sistem bunları çalıştırmaz. Veriyi ya doğrudan araştırma dönemi yüklemesiyle
(`zone_range(ROOT, "research")`) ya da `build_hourly.py` ve `build_minute_basis.py` betiklerinin araştırma dönemiyle
kurduğu geçici önbellek dosyalarından okurlar. Hiçbiri `allow_holdout` kullanmaz; yükleyici `lab/data/load.py` kilitli
döneme bu izin olmadan erişim vermez.
