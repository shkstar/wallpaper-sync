# Wallpaper Sync

Readme : [**English**](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync builds a local wallpaper library from galleries and rotates images on the GNOME desktop. The web app supports per-monitor previews, shared or separate wallpapers, favourites, theme filters and optional captions in English, Traditional Chinese and Simplified Chinese.

![Wallpaper Sync showing the Claude Monet gallery and wallpaper previews for landscape and portrait displays](docs/wallpaper-sync-monet.jpg)

The demo shows *Water Lilies (Agapanthus)* on the landscape display and *Woman with a Parasol* on the portrait display. [Cleveland Museum of Art](https://www.clevelandart.org/art/1960.81) · [National Gallery of Art](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[Browse the artwork catalogue](docs/artworks.md) · [Install](#install-on-gnome) · [Add media](#add-media) · [Settings](#settings-and-monitors)

## Install on GNOME

Use a GNOME Linux desktop with systemd user services. The installer uses the system Python 3.10 or newer with Requests, lxml, Pillow and PyGObject. On Ubuntu, the corresponding distribution packages are `python3-requests`, `python3-lxml`, `python3-pil` and `python3-gi`. The optional desktop captions use `python3-gi-cairo`, GTK/Pango and suitable fonts. The optional top-bar menu requires GTK 3, Ayatana AppIndicator and GNOME AppIndicator support.

Run these commands in a terminal from your GNOME session. If you downloaded the ZIP, extract it, open a terminal in the extracted folder and run only the last command. Run the installer as your desktop user. It writes user services and saves your current GNOME wallpaper settings for uninstall.

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

The installer sets up the local service and user timers. When it finishes, open the address printed by the installer in a browser on the same computer. A fresh installation starts with an empty library. Existing installations keep their catalogue and library when you rerun the installer.

Bookmark the address in your browser. If you lose it, run `tail -n 1 install.sh` in the project folder to read the launch message. To update a clean clone, run `git pull --ff-only` followed by `./install.sh`. Back up your catalogue and library before updating.

### Optional JavaScript gallery rendering

Static galleries work without Node. For galleries that require JavaScript, make `node` available on the systemd user service's PATH, install Google Chrome stable from its official distribution, and install Playwright in the application folder. Then enable **Render JavaScript** on the gallery source. See the [Playwright browser documentation](https://playwright.dev/docs/browsers).

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## Add media

1. Expand **Sources & rotation settings**. In **Open artwork**, choose a work such as *Mount Starr King, Yosemite*. Each option shows its artist, dimensions and rights. **View source** opens the original record.
2. Choose **Add artwork**. This registers one work. To add the Monet museum sources together, use **Add open-access Monet collection**.
3. Choose **Download new images**. This checks all configured sources. Large museum TIFFs can take time. Look for the status beside each source. The gallery updates while the page stays open.
4. Open **Art** or **Photography**, or use the arrow beside a theme to choose an artist. Choose **Use** or **Use…** on a card to set your wallpaper.

Browse the [full list of works and source records](docs/artworks.md). Individual catalogue downloads are checked against the reviewed file’s SHA-256 checksum. If the provider changes the file, the app skips it. Check the record and look for a catalogue update.

### Add your own gallery

Paste a public gallery page into **Gallery URL**. For example, enter **Art** as the theme and the painter’s name as **Artist / credit**. Choose **Add source**, then **Download new images**. For photographs, use **Photography** and credit the photographer. Only enable **Render JavaScript** when needed and permitted. The app imports from web sources. It has no local file upload control.

Use **Remove** to stop checking a source. Previously downloaded works stay in the library. Mark favourites with ☆ and find them under **Favourites**. **Blacklist** excludes an image from rotation. Select **Blacklist** in the filter and choose **Restore** to bring it back. Open **Details** to review credits or save your own title, description and link.

## Artist Catalogue and artwork storage

Open **Artist Catalogue** below the current wallpapers. The meter counts downloaded media in `library/` and preserved copies in `originals/`, including favourites. It excludes the database, desktop composites and backups. GB uses decimal units. Leave room on disk for temporary downloads and desktop rendering.

1. Select artists. The counts beside each name show locally verified 4K landscape and portrait files. A green count means both orientations are available. Use **Add artist** for an exact English museum credit. A new name searches the Cleveland Museum of Art's CC0 catalogue. Some artists have no qualifying open works.
2. Choose **Daily**, **Weekly** or **Monthly**. A user timer checks at 05:10 local time and skips network requests until the next due date. **Download new images** requests an immediate check of configured sources and artists. **Save & expand collection** checks only selected artists. **Save plan** updates preferences without starting a download.
3. Choose **Rolling collection** for a limited offline supply. Pick 7, 14 or 30 days and how many sets to allow per day. Two separate screens, one set per day and 14 days allow up to 28 rolling files. Shared mode uses one file per set. Active displays determine the target at sync time. The limit applies across all sources, separately from permanent files.
4. Choose **Download all** to keep eligible downloads permanently, including any already cached at the time of saving. Per-source scan limits, file size, museum availability, throttling and the storage cap still apply. Set **Storage limit (GB)** from 1 to 1000. Lowering it never removes permanent images.

Wallpaper rotation runs independently. Under **Sources & rotation settings**, choose **Rotate every**, a whole number from 1 to 10,080 and a unit. Day, week and month intervals use a persistent daily check at the local time of saving. Monthly rotation uses the original day or the last day of a shorter month. Missed calendar intervals produce at most one catch-up change. A 30-minute timer can repeat images within the offline supply. A new set for every half-hour of a full day would require 48 sets per day. A full supply skips new originals until slots are available. Shorter supplies may repeat before the next check. Use **Rotate this theme** to focus rotation on one artist.

Rolling files become eligible for replacement at the selected age. During a refresh the app retires eligible files as new ones arrive. Existing permanent images, current wallpapers, favourites, manually edited files and blacklisted entries are protected. A protected file may keep the cache above target. Mark a favourite before it expires to keep it. Removing a source or deselecting an artist prevents future discovery through it. There is no guarantee an online original will remain available.

The catalogue prioritises missing orientations using the [National Gallery of Art open data](https://github.com/NationalGalleryOfArt/opendata), reviewed artwork records and live [Cleveland Museum of Art open access](https://openaccess-api.clevelandart.org/) results. Artist expansion requires at least 3840 × 2160 pixels in either orientation, verified after download. Gallery URLs retain your own resolution settings. For automatic pairs, select **Separate wallpapers** and **One theme across monitors**.

### Wikimedia pacing

The user timer `wallpaper-sync-wiki.timer` checks the persistent queue about every 15 minutes. Each run handles at most one page, thumbnail or original, with previews first. A robots.txt check or redirect can require extra requests. The daily, weekly or monthly plan controls discovery. The timer finishes queued work in small steps even when the browser is closed. Repeating a manual refresh does not override a pause.

After HTTP 429 or 503, the worker waits at least an hour and honours longer Retry-After instructions. Repeated failures double the local delay up to 24 hours. Other museums can continue syncing. The Artist Catalogue displays pending work and cooldowns. Originals wait for available storage and rolling slots. A preview-only check does not request new originals or cancel previously queued work.

### Browse thumbnails before downloading originals

Open **Artist Catalogue**, choose artists, then select **Save & fetch thumbnails only**. This saves your plan and runs a preview-only check now. The next scheduled download still follows your plan. **Artwork previews** lets you filter by artist, search titles, and switch between **Preview only** and **On this computer**. Select a title to open the source record.

Regular sync checks for small previews first, even when the rolling supply is full. Existing local files supply their own previews. Museum records can supply a small NGA or Cleveland rendition. Static galleries may provide smaller image variants. When no small version is available, a remote preview may be missing until you download the work. A preview does not establish that the original meets the resolution threshold.

The local catalogue stores up to 64 MB of JPEG thumbnail data separately from the wallpaper allowance. Thumbnails survive rolling-file replacement and cannot be selected for desktop rotation. The meter counts JPEG payloads, excluding database overhead. The first sync can take time because each provider's rate limits still apply. Leave the browser closed if you like. The service continues independently.

## Settings and monitors

- **Resolution** — Set **Long edge** to 3840 and **Short edge** to 2160 for 4K in either orientation. Clear **Allow 2560 × 1440 landscape fallback** for strict filtering. Choose **Save**. If a gallery is empty, check its status and dimensions before lowering these limits.
- **Timing** — Under **Rotate every**, enter a number, select minutes, hours, days, weeks or months and choose **Save**. The default is 30 minutes. The download schedule is checked at 05:10 local time. Both timers work with the browser closed. The initial storage limit is 5 GB.
- **Displays** — GNOME detects monitors. Choose **Rescan** after changing the layout. **Same wallpaper** mirrors one image. **Separate wallpapers** lets you preview each crop and target numbered screens. **Auto match** chooses by orientation. **One theme across monitors** keeps separate images within one artist and theme.
- **Rotation** — Open a theme or artist and select **Rotate this theme**. Return to **All themes** and choose **Rotate all themes** to clear the restriction.
- **Language** — Set interface and description languages independently. Enable **Wallpaper descriptions** for desktop captions. Works without a translation retain their original title.

### Reconnecting a monitor

Select **Separate wallpapers** and turn on **One theme across monitors**. For example, if you disable a Gigabyte M32U and keep a portrait monitor active, Wallpaper Sync refits the remaining screen. When GNOME detects the M32U again in extended desktop mode, the service restores two distinct images by one artist after the layout settles. You can leave the browser closed. This also works with other monitor models.

The app favours artists with a matching orientation for each screen. It can switch artists within your rotation filter if needed. If you restrict rotation to an artist with only one eligible file, broaden the filter or add another work to allow pairing. **Same wallpaper** still mirrors one image. GNOME must report a layout change for automatic detection.

## Rights and sources

The optional Monet catalogue contains links and metadata for works designated [Open Access by the National Gallery of Art](https://www.nga.gov/artworks/free-images-and-open-access) or [CC0 by the Cleveland Museum of Art](https://openaccess-api.clevelandart.org/). The application stores images only when it retrieves them from configured sources. Consult the original source record before sharing artwork. Only add gallery sources whose terms permit your intended use. The collector respects robots.txt, imposes download limits and works with public galleries. It cannot retrieve every gallery or every original.

## Local data and maintenance

The web interface is available on the computer running Wallpaper Sync. Other applications and user accounts on that computer may also be able to use it. Keep the service on loopback and avoid exposing it through a proxy.

Wallpaper Sync stores the SQLite catalogue, gallery URLs, downloads, wallpaper backups and preferences in `~/.local/share/wallpaper-sync/`. Keep that folder private. **Back up configuration** copies the catalogue and original GNOME wallpaper settings to `backup/`. Back up `library/` separately with the catalogue for a full restore. On a fresh installation, `./install.sh /path/to/private-backup` imports a folder containing `catalog.db` and `library/`.

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

Logs may include gallery URLs. To remove the service, run `./uninstall.sh`. It removes the timers and restores the GNOME wallpaper saved at installation. The catalogue and original images stay in the application directory.

## Tests

Run the offline tests with the same Python interpreter the installer uses.

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

The optional `test_render.py` exercises the JavaScript gallery reader using synthetic HTML. It requires the Playwright and Chrome setup described above. Install Playwright in the checkout or set `NODE_PATH` to the installed application's `node_modules` for that test.

## License

Wallpaper Sync software is licensed under the [GNU General Public License, version 3](LICENSE), the same open-source license used by [Read Frog](https://github.com/mengxi-ream/read-frog). Artwork and other third-party material are subject to their source terms.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
