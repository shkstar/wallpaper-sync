# Wallpaper Sync

Wallpaper Sync builds a local wallpaper library from galleries and rotates images on the GNOME desktop. The web app supports per-monitor previews, shared or separate wallpapers, favourites, theme filters and optional captions in English, Traditional Chinese and Simplified Chinese.

![Wallpaper Sync showing the Claude Monet gallery and wallpaper previews for landscape and portrait displays](docs/wallpaper-sync-monet.jpg)

The demo shows *Water Lilies (Agapanthus)* on the landscape display and *Woman with a Parasol* on the portrait display. [Cleveland Museum of Art](https://www.clevelandart.org/art/1960.81) · [National Gallery of Art](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

## Install on GNOME

Use a GNOME Linux desktop with systemd user services. The installer uses the system Python 3.10 or newer with Requests, lxml, Pillow and PyGObject. On Ubuntu, the corresponding distribution packages are `python3-requests`, `python3-lxml`, `python3-pil` and `python3-gi`. The optional desktop captions use `python3-gi-cairo`, GTK/Pango and suitable fonts. The optional top-bar menu requires GTK 3, Ayatana AppIndicator and GNOME AppIndicator support.

Download or clone this repository, open its folder and run the installer as your desktop user.

```sh
./install.sh
```

The installer sets up the local service and user timers. Once it finishes, type `http://127.0.0.1:8743/` into your browser's address bar on the computer where you installed Wallpaper Sync. A fresh installation starts with an empty library. Existing installations keep their catalogue and library when you rerun the installer.

### Optional JavaScript gallery rendering

Static galleries work without Node. For galleries that require JavaScript, make `node` available on the systemd user service's PATH, install Google Chrome stable from its official distribution, and install Playwright in the application folder. Then enable **Render JavaScript** on the gallery source. See the [Playwright browser documentation](https://playwright.dev/docs/browsers).

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## Add sources and choose wallpapers

1. Open **Sources & rotation settings** and add a permitted public gallery URL. Fill in the theme and artist to group related sources. Select **Add open-access Monet collection** to use the optional museum catalogue.
2. Choose **Download new images**. Eligible downloads appear in the library. The default rotation interval is 30 minutes and the sources refresh daily.
3. Choose **Same wallpaper** to share one image across all monitors, or **Separate wallpapers** to match images to each screen's orientation. GNOME detects active monitors automatically. **Rescan** refreshes the numbered layout immediately.
4. Choose **Use…** on an image to preview each monitor's crop. Apply it to one screen, use it across all screens for one rotation, or choose **Auto match**. The **One theme across monitors** option keeps separate images within the same artist and theme.
5. Use **Details** to see source credits and edit a local title, description or details link. The language settings control the interface and description languages independently.

The optional Monet catalogue contains links and metadata for works designated [Open Access by the National Gallery of Art](https://www.nga.gov/artworks/free-images-and-open-access) or [CC0 by the Cleveland Museum of Art](https://openaccess-api.clevelandart.org/). The application stores images only when it retrieves them from configured sources. Consult the original source record before sharing artwork. Only add gallery sources whose terms permit your intended use. The collector respects robots.txt, imposes download limits and works with public galleries. It cannot retrieve every gallery or every original.

## Local data and maintenance

The web server listens on `127.0.0.1:8743`. Other applications and user accounts that can reach that port on the same machine may be able to operate it. Keep it on loopback and avoid exposing it through a proxy.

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
for test in test_sync.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

The optional `test_render.py` exercises the JavaScript gallery reader using synthetic HTML. It requires the Playwright and Chrome setup described above. Install Playwright in the checkout or set `NODE_PATH` to the installed application's `node_modules` for that test.

## License

Wallpaper Sync software is licensed under the [GNU General Public License, version 3](LICENSE), the same open-source license used by [Read Frog](https://github.com/mengxi-ream/read-frog). Artwork and other third-party material are subject to their source terms.
