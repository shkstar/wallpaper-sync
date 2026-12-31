# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [**Türkçe**](README.tr.md) · [Español](README.es.md)

Wallpaper Sync, galeri kaynaklarından yerel bir duvar kâğıdı kitaplığı oluşturur ve GNOME masaüstünde görselleri döndürür. Uygulama; monitör bazlı önizleme, ortak veya ayrı duvar kâğıtları, favoriler, tema filtreleri ve İngilizce, Geleneksel Çince ile Basitleştirilmiş Çince isteğe bağlı açıklamalarını destekler.

![Claude Monet galerisi ile yatay ve dikey ekran önizlemelerini gösteren Wallpaper Sync](docs/wallpaper-sync-monet.jpg)

Tanıtım görüntülerinde yatay ekranda *Sazlar (Agapanthus)*, dikey ekranda *Şemsiyeli Kadın* gösterilir. [Cleveland Sanat Müzesi](https://www.clevelandart.org/art/1960.81) · [Ulusal Sanat Galerisi](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[Sanat kataloğu](docs/artworks.tr.md) · [Kurulum](#gnome-üzerinde-kurulum) · [Medya ekleme](#medya-ekleme) · [Ayarlar](#ayarlar-ve-monitörler)

## GNOME üzerinde kurulum

GNOME ve systemd kullanıcı hizmetleri kullanan bir Linux masaüstü kullanın. Kurulum Python 3.10 veya yenisini Requests, lxml, Pillow ve PyGObject ile çalıştırır. Ubuntu’da `python3-requests`, `python3-lxml`, `python3-pil` ve `python3-gi` paketlerini kullanın. Masaüstü açıklamaları için isteğe bağlı olarak `python3-gi-cairo`, GTK/Pango ve uygun yazı tipleri gerekir.

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

Kurulum yerel hizmetleri ve zamanlayıcıları ayarlar. Bittiğinde GNOME oturumundaki tarayıcıda gösterilen adresi açın. Yeni kurulum boş bir kitaplıkla başlar; mevcut kurulumlar katalog ve kitaplığı korur.

Güncellemek için `git pull --ff-only` ve ardından `./install.sh` komutlarını kullanın. Güncellemeden önce katalog ile kitaplığı yedekleyin.

### İsteğe bağlı JavaScript galeri oluşturma

Statik galeriler Node gerektirmez. JavaScript kullanan galeriler için `node` komutunu systemd kullanıcı hizmetinin `PATH` ayarına ekleyin, resmi dağıtımından Chrome Stable ve uygulama klasörüne Playwright kurun; ardından **Render JavaScript** seçeneğini etkinleştirin.

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## Medya ekleme

1. **Sources & rotation settings** bölümünü açın ve **Open artwork** altında bir eser seçin.
2. Kaydı inceleyip **Add artwork** seçeneğini kullanın.
3. **Download new images** ile tüm yapılandırılmış kaynakları kontrol edin.
4. **Art** veya **Photography** içinden **Use** veya **Use…** seçeneğiyle bir duvar kâğıdı belirleyin.

Kendi galeriniz için herkese açık bir URL yapıştırabilir, tema ve sanatçı veya kaynak bilgisi ekleyebilirsiniz. **Blacklist** görseli döndürmeden çıkarır; **Remove** kaynağın kontrolünü durdurur ama önceden indirilen dosyaları korur.

## Sanatçı kataloğu ve depolama

Katalog, `library/` içindeki doğrulanmış dosyaları ve `originals/` içindeki korunmuş kopyaları sayar. Sanatçıları seçip günlük, haftalık veya aylık plan belirleyebilirsiniz. **Rolling collection** çevrimdışı seti 7, 14 veya 30 günle sınırlar. **Download all** uygun indirmeleri depolama sınırına kadar kalıcı tutar.

Döndürme 1 ile 10.080 arası dakika, saat, gün, hafta veya ay seçeneğiyle ayarlanabilir. Kalıcı görseller, favoriler, düzenlenen dosyalar, aktif duvar kâğıtları ve kara listedekiler korunur.

## Ayarlar ve monitörler

- **Çözünürlük**: 4K için 3840 × 2160 kullanın.
- **Zamanlama**: **Rotate every** içinde aralığı ayarlayın.
- **Ekranlar**: aynı duvar kâğıdı için **Same wallpaper**, ayrı duvar kâğıdı için **Separate wallpapers** seçin.
- **Döndürme**: bir tema veya sanatçıya sabitleyin.
- **Dil**: arayüz ve açıklama dillerini ayrı ayarlayın.

Ekran düzeni değişince **Rescan** seçin. **One theme across monitors** tüm monitörlerde aynı sanatçı temasını korur.

## Haklar ve kaynaklar

Uygulama görselleri yalnızca yapılandırılmış kaynaklardan aldığı zaman depolar. Galerinin kullanım koşullarını ve özgün kayıtla ilgili hakları paylaşmadan önce kontrol edin.

### Kendi galerini ekleme

**Gallery URL** alanına herkese açık bir galeri sayfası yapıştırın. Tema ile sanatçı veya kaynak bilgisini ekleyin. Fotoğraflar için **Photography** ve fotoğrafçı bilgisini kullanın. **Render JavaScript** seçeneğini yalnızca gerektiğinde ve izinliyken etkinleştirin.

### Kademeli koleksiyon ve önizlemeler

Zamanlayıcı Wikimedia kuyruğunu küçük adımlarla işler. Bekleyen işler, bekleme süreleri, küçük resimler ve orijinaller katalogda görünür. Yalnızca önizleme kontrolü yeni orijinaller indirmez ve kuyruğu iptal etmez.

**Artist Catalogue** bölümünü açın, sanatçıları seçin ve orijinaller indirmeden planı kaydetmek için **Save & fetch thumbnails only** seçeneğini kullanın. **Artwork previews** ile filtreleyebilir, başlık arayabilir ve **Preview only** veya **On this computer** seçebilirsiniz.

### Monitörü yeniden bağlama

**Separate wallpapers** ve **One theme across monitors** seçeneklerini kullanın. GNOME ekranı tekrar algıladığında düzen oturduktan sonra aynı sanatçı temasında ayrı görselleri geri yükler. Uygulama her ekranın yönüne uygun görseli tercih eder.

## Yerel veriler ve bakım

Veriler `~/.local/share/wallpaper-sync/` altında tutulur. **Back up configuration** katalogu ve GNOME ayarlarını yedekler. `library/` klasörünü katalogla birlikte ayrı yedekleyin.

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## Testler

Çevrimdışı testleri kurulumcu ile kullanılan Python yorumlayıcısıyla çalıştırın.

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

İsteğe bağlı `test_render.py` sentetik HTML ile JavaScript galeri okuyucusunu Playwright ve Chrome kullanarak sınar. Playwright’i çalıştırma dizinine kurun veya `NODE_PATH` ile uygulama kurulumu içindeki modülleri belirtin.

### Ayrıntılı kontroller

- Wikimedia zamanlayıcısı yaklaşık 15 dakikada bir kontrol eder ve her çalıştırmada en fazla bir sayfa, küçük resim veya özgün dosya işler.
- HTTP 429 veya 503 yanıtlarından sonra en az bir saat bekler, `Retry-After` bilgisine uyar ve gecikmeyi 24 saate kadar ikiye katlayabilir.
- Kademeli koleksiyon yenileme sırasında uygun dosyaları çıkarır; kalıcı dosyaları, favorileri, düzenlenmiş dosyaları, aktif duvar kâğıtlarını ve kara listedekileri korur.
- Küçük resimler duvar kâğıdı kotasından ayrı en fazla 64 MB JPEG verisi kullanır.
- Aylık döndürme kayıt edilen günü veya daha kısa ayın son gününü kullanır. Kaçırılan takvim aralıkları en fazla bir telafi değişikliği yapar.

## Lisans

Wallpaper Sync [GNU General Public License v3](LICENSE) ile dağıtılır. Eserler ve üçüncü taraf materyaller, kaynaklarının hak koşullarına tabidir.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
