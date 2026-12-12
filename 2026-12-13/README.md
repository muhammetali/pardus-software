# 13 Aralık 2026 — iki ek ölçüm

[pardus-software#63](https://github.com/pardus/pardus-software/pull/63) için.

## Ortam

- Pardus 25.2 XFCE, resmî ISO'dan temiz kurulum, güncel. Depo paketi
  `pardus-software 1.0.7` kurulu; kurulu `Server.py` ve `MainWindow.py` upstream
  master `ff01de6` ile aynı (SHA-256).
- PR dalları bu master ile birleştirildi ve kaynak ağacından çalıştırıldı
  (`src`, `ui`, `css`, `images` ağaçtan; çeviriler kurulu paketten). "1.0.7" satırı
  kurulu paketin kendisidir.
- Uygulama gerçek masaüstü oturumunda, kendi `Gtk.Application` döngüsüyle açıldı.
  Uygulamanın hiçbir metodu taklit edilmedi. Sunucu adresi yalnız
  `/etc/pardus/pardus-software.conf` içindeki `server` satırıyla değiştirildi ve
  her deneyden sonra geri alındı.
- VM, Apple Silicon üzerinde QEMU ile x86_64 öykünmesinde çalışıyor; süreler
  gerçek donanımı temsil etmez.

Araçlar `araclar/` altında. `software-html-yanit.py` ölçümler sırasında genişledi;
ilk kayıtlarda yerleşim alanları yoktur.

## 1. Sunucu JSON yerine HTML dönerse

`vistydev`'in #63'teki yorumunda anlattığı durum. `html-sunucu.py` her isteğe
`200` ve bir HTML sayfası döner (giriş sayfasına yönlendiren ağlardaki gibi).
Her koşuda uygulama yalnız `/api/v3/hash` istedi (`html-yanit/istekler.log`).

| Kaynak | Açılıştan 60 sn sonra | "Yüklü Uygulamalar" düğmesi |
|---|---|---|
| 1.0.7 (kurulu paket) | açılış ekranında; `JSONDecodeError` | yok |
| master + #63 | açılış ekranında; `JSONDecodeError` | var, ekranda değil |
| master + #70 | 7 sn'de bağlantı hatası sayfası | yok |
| master + #63 + #70 | 7 sn'de bağlantı hatası sayfası | görünür; tıklanınca liste açılıyor (90 satır) |
| Kontrol: 1.0.7, gerçek sunucu | 12 sn'de ana sayfa | — |

| master + #63 | master + #63 + #70 |
|---|---|
| ![](html-yanit/html-2-pr63-bekleme-sonu.png) | ![](html-yanit/html-4-pr63-pr70-bekleme-sonu.png) |

Sonuç: yorum doğru. Bu durumda uygulama bağlantı hatası sayfasına hiç gelmediği
için #63 tek başına işe yaramıyor; #70 ile birlikte çalışıyor. İki dal master ile
çakışmadan birleşti.

Sınırlar: 60 saniyeden uzun beklenmedi. Gerçek bir giriş sayfalı ağ denenmedi;
HTML yanıtı yerel sunucudan geldi. #70'in başka durumlardaki davranışı
incelenmedi.

`istekler.log` içinde istek içermeyen üç başlık ilk denemeye aittir: kaynak
ağaçlarına `css` dizinini kopyalamamıştım, uygulama açılmadı. Dizin eklenip
yeniden çalıştırıldı.

## 2. Çevrimdışı listenin yüksekliği

Yukarıdaki ölçümde listenin pencereyi doldurmadığını gördüm; 16 Ekim
görüntülerimde de aynısı var. Neden: #63 çevrimdışıyken `ui_leftcats_box`
panelini gizliyor, içerik satırında `vexpand` taşıyan tek öğe de oydu. Satır doğal
yüksekliğine düşüyor. Kabların tek tek yükseklikleri `yerlesim/*.json` içindeki
`chain` alanında.

`b87519f` ile `ui_right_stack` kendisi genişliyor.

| Koşu (bağlantı reddediliyor) | Liste alanı |
|---|---|
| master + #63 `84844cb` | 450 piksel |
| master + #63 `b87519f` | 661 piksel |
| Kontrol: çevrimiçi, `b87519f` | 661 piksel |
| Kontrol: çevrimiçi, kurulu 1.0.7 | 661 piksel |

| `84844cb` | `b87519f` |
|---|---|
| ![](yerlesim/once-kurulu-uygulamalar-15sn.png) | ![](yerlesim/sonra-kurulu-uygulamalar-15sn.png) |

GTK testleri (`tests/offline_navigation.py`): düzeltmeyle 11 test geçiyor
(`yerlesim/testler-sonra.log`). Yeni test düzeltmesiz yerleşimde çevrimdışı alt
senaryoda başarısız, diğer 10 test geçiyor (`yerlesim/testler-once.log`).
Hiçbir koşunun günlüğünde GTK uyarısı yok.

Sınırlar: bu düzeltme yalnız Pardus 25.2 XFCE'de ölçüldü; GNOME ve Pardus 23'te
yeniden denenmedi. Paket yeniden derlenmedi.
