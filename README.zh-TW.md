# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [**繁體中文**](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync 可以從圖庫建立本機桌布庫，並在 GNOME 桌面輪播圖片。應用程式支援各螢幕預覽、共用或獨立桌布、最愛、主題篩選，以及英文、繁體中文與簡體中文的選用說明。

![Wallpaper Sync 顯示 Claude Monet 圖庫，以及橫向與縱向螢幕預覽](docs/wallpaper-sync-monet.jpg)

示例在橫向螢幕顯示《睡蓮（水龍骨）》，在縱向螢幕顯示《撐陽傘的女人》。[克利夫蘭藝術博物館](https://www.clevelandart.org/art/1960.81) · [美國國家藝廊](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[作品目錄](docs/artworks.zh-TW.md) · [安裝](#在-gnome-上安裝) · [新增媒體](#新增媒體) · [設定](#設定與螢幕)

## 在 GNOME 上安裝

使用具備 systemd 使用者服務的 GNOME Linux 桌面。安裝程式使用系統 Python 3.10 或更新版本，以及 Requests、lxml、Pillow 與 PyGObject。在 Ubuntu 上可安裝 `python3-requests`、`python3-lxml`、`python3-pil` 與 `python3-gi`。選用的桌面說明需要 `python3-gi-cairo`、GTK/Pango 和合適字型。

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

安裝程式會設定本機服務與定時器。完成後，在同一台電腦的瀏覽器中開啟顯示的位址。全新安裝會使用空的圖庫；既有安裝會保留目錄與圖庫。

更新乾淨的副本時，先執行 `git pull --ff-only`，再執行 `./install.sh`。更新前請備份目錄與圖庫。

### 選用的 JavaScript 圖庫渲染

靜態圖庫不需要 Node。對於需要 JavaScript 的圖庫，請讓 systemd 使用者服務的 `PATH` 能找到 `node`，安裝官方 Google Chrome Stable，並在應用程式資料夾安裝 Playwright，然後啟用 **Render JavaScript**。

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## 新增媒體

1. 展開 **Sources & rotation settings**，並在 **Open artwork** 中選擇作品。
2. 選擇 **Add artwork** 來加入作品。
3. 選擇 **Download new images** 檢查所有已設定來源。
4. 在 **Art** 或 **Photography** 中選擇 **Use** 或 **Use…** 設定桌布。

自訂圖庫只需貼上公開網址，再填寫主題、藝術家或署名。**Blacklist** 可將圖片排除於輪播之外；**Remove** 停止檢查來源，但保留已下載檔案。

## 藝術家目錄與儲存

目錄會統計 `library/` 中已驗證的媒體，以及 `originals/` 中保留的副本。選擇藝術家並設定每日、每週或每月計畫。**Rolling collection** 可將離線供應限制為 7、14 或 30 天。**Download all** 可在儲存上限內永久保留符合條件的下載。

輪播間隔可設為 1 到 10,080，單位包括分鐘、小時、天、週或月。永久圖片、最愛、手動修改的檔案、目前桌布與封鎖項目受到保護。

## 設定與螢幕

- **解析度**：4K 使用 3840 × 2160。
- **時間**：在 **Rotate every** 設定間隔。
- **螢幕**：**Same wallpaper** 使用相同桌布，**Separate wallpapers** 可逐屏預覽。
- **輪播**：可固定到某個主題或藝術家。
- **語言**：介面與說明語言可分別設定。

螢幕配置變更後請選擇 **Rescan**。啟用 **One theme across monitors** 可讓所有螢幕維持同一主題或藝術家。

## 權利與來源

應用程式只會保存從已設定來源取得的圖片。分享前請檢查圖庫使用條款，以及原始作品記錄。

### 新增自己的圖庫

將公開圖庫頁面的網址貼到 **Gallery URL**，並填寫主題、藝術家或署名。照片請使用 **Photography** 並註明攝影者。只有在需要且獲准時才啟用 **Render JavaScript**。應用程式只匯入網頁來源，不提供本機檔案上傳。

### 滾動收藏與縮圖預覽

定時器會分小批處理 Wikimedia 工作佇列。待處理作品、冷卻時間、縮圖與原始檔案會顯示在目錄中。僅預覽檢查不會要求新的原始檔，也不會取消已排入佇列的工作。

開啟 **Artist Catalogue**，選擇藝術家，再使用 **Save & fetch thumbnails only** 儲存計畫而不下載原始檔。**Artwork previews** 可篩選藝術家、搜尋標題，並在 **Preview only** 與 **On this computer** 間切換。

### 重新連接螢幕

選擇 **Separate wallpapers** 與 **One theme across monitors**。版面穩定後，GNOME 再次偵測到螢幕時會恢復同一主題中的獨立圖片。應用程式優先選擇符合每個螢幕方向的作品，必要時會擴大主題。

## 本機資料與維護

資料儲存在 `~/.local/share/wallpaper-sync/`。**Back up configuration** 會備份目錄與 GNOME 設定；請與目錄一起另外備份 `library/`。

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## 測試

使用安裝程式所用的 Python 解譯器執行離線測試。

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

選用的 `test_render.py` 使用 Playwright 與 Chrome，以合成 HTML 測試 JavaScript 圖庫讀取器。請在檔案庫安裝 Playwright，或將 `NODE_PATH` 指向應用程式目錄中的 node_modules。

### 詳細行為

- Wikimedia 定時器約每 15 分鐘檢查一次，每次最多處理一個頁面、縮圖或原始檔。
- 遇到 HTTP 429 或 503 時至少等待一小時，遵守 `Retry-After`，並可將延遲最多翻倍至 24 小時。
- 更新期間會淘汰符合條件的滾動檔案，同時保護永久檔案、最愛、編輯檔案、目前桌布與封鎖項目。
- 縮圖最多使用 64 MB JPEG 資料，獨立於桌布配額，並在滾動檔案替換後繼續保留。
- 月度輪播使用原始日期或較短月份的最後一天；錯過的日曆間隔最多只觸發一次追趕更新。

## 授權條款

Wallpaper Sync 使用 [GNU General Public License v3](LICENSE) 發布。作品及第三方資料仍受原始來源條款約束。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
