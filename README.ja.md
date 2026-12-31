# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [**日本語**](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync はギャラリーからローカル壁紙ライブラリを作成し、GNOME デスクトップで画像を切り替えます。モニターごとのプレビュー、共有または個別の壁紙、お気に入り、テーマフィルター、英語・繁体字中国語・簡体字中国語の説明表示をサポートします。

![Claude Monet ギャラリーと横向き・縦向きディスプレイのプレビューを示す Wallpaper Sync](docs/wallpaper-sync-monet.jpg)

デモでは横向きディスプレイに「睡蓮（アガパンタス）」、縦向きディスプレイに「日傘の女」を表示します。[クリーブランド美術館](https://www.clevelandart.org/art/1960.81) · [ナショナル・ギャラリー・オブ・アート](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[作品カタログ](docs/artworks.ja.md) · [インストール](#gnomeへのインストール) · [メディアの追加](#メディアの追加) · [設定](#設定とモニター)

## GNOMEへのインストール

GNOME と systemd ユーザーサービスを使用する Linux デスクトップが必要です。インストーラーは Python 3.10以降と Requests、lxml、Pillow、PyGObject を使用します。Ubuntu では `python3-requests`、`python3-lxml`、`python3-pil`、`python3-gi` を使用します。任意のデスクトップ説明には `python3-gi-cairo`、GTK/Pango、適切なフォントが必要です。

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

インストーラーはローカルサービスとタイマーを設定します。完了後、同じコンピューターのブラウザーで表示されたアドレスを開いてください。新規インストールではライブラリは空です。既存インストールのカタログとライブラリは保持されます。

更新する場合は `git pull --ff-only` の後に `./install.sh` を実行します。更新前にカタログとライブラリをバックアップしてください。

### 任意の JavaScript ギャラリー表示

静的ギャラリーには Node は不要です。JavaScript を使用するギャラリーでは、systemd ユーザーサービスの `PATH` に `node` を追加し、Google Chrome Stable と Playwright をアプリケーションフォルダーにインストールして、**Render JavaScript** を有効にします。

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## メディアの追加

1. **Sources & rotation settings** を展開し、**Open artwork** から作品を選択します。
2. **Add artwork** を選択して作品を登録します。
3. **Download new images** を選択して設定済みソースを確認します。
4. **Art** または **Photography** を開き、**Use** または **Use…** を選択します。

独自のギャラリーでは公開ページの URL とテーマ、作者またはクレジットを追加できます。**Blacklist** は画像をローテーションから除外します。**Remove** はソースの確認を停止しますが、ダウンロード済みファイルは残ります。

## アーティストカタログと保存

カタログは `library/` の検証済みファイルと `originals/` の保存済みコピーを数えます。アーティストを選択し、毎日・毎週・毎月のスケジュールを設定できます。**Rolling collection** はオフライン供給を7日、14日、30日に制限します。**Download all** はストレージ上限まで対象のダウンロードを保持します。

ローテーションは1～10080単位の分、時間、日、週、月で設定できます。永久ファイル、お気に入り、編集済みファイル、現在の壁紙、ブラックリスト項目は保護されます。

## 設定とモニター

- **解像度**：4K では 3840 × 2160 を使用します。
- **タイミング**：**Rotate every** で間隔を設定します。
- **ディスプレイ**：全画面で同じ壁紙には **Same wallpaper**、個別には **Separate wallpapers** を使用します。
- **ローテーション**：テーマまたはアーティストに固定できます。
- **言語**：インターフェースと説明の言語を個別に設定できます。

レイアウト変更後は **Rescan** を選択します。**One theme across monitors** を有効にすると、すべてのモニターで同じテーマを使用します。

## 権利とソース

アプリは設定されたソースから取得した画像だけを保存します。共有前にギャラリーの利用条件と元の作品記録を確認してください。

### 独自ギャラリーの追加

公開ギャラリーのページURLを **Gallery URL** に貼り付け、テーマと作者またはクレジットを指定します。写真では **Photography** と撮影者のクレジットを使用してください。**Render JavaScript** は必要かつ許可されている場合だけ有効にします。

### ローリングコレクションとプレビュー

タイマーは Wikimedia キューを小さな単位で処理します。保留中の作業、待機時間、サムネイル、オリジナルはカタログに表示されます。プレビュー確認では新しいオリジナルを要求せず、既存キューをキャンセルしません。

**Artist Catalogue** を開き、アーティストを選択して **Save & fetch thumbnails only** にすると、オリジナルをダウンロードせずに計画を保存できます。**Artwork previews** では作品を絞り込み、タイトルを検索して、**Preview only** または **On this computer** を選べます。

### モニターの再接続

**Separate wallpapers** と **One theme across monitors** を選択します。レイアウトが安定すると、GNOME が再検出したモニターに同じテーマの個別画像を復元します。アプリは各画面の向きに合う作品を優先します。

## ローカルデータとメンテナンス

データは `~/.local/share/wallpaper-sync/` に保存されます。**Back up configuration** はカタログと GNOME 設定をバックアップします。`library/` はカタログとは別にバックアップしてください。

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## テスト

インストーラーと同じPythonインタープリターでオフラインテストを実行します。

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

任意の `test_render.py` は Playwright と Chrome を使い、合成 HTML で JavaScript ギャラリーリーダーをテストします。リポジトリに Playwright をインストールするか、アプリケーションのモジュールを指す `NODE_PATH` を設定してください。

### 詳細な動作

- Wikimedia タイマーは約15分ごとに確認し、実行ごとにページ、サムネイル、オリジナルを最大1件ずつ処理します。
- HTTP 429 または 503 の後は少なくとも1時間待ち、`Retry-After` を尊重し、遅延を最大24時間まで倍増できます。
- 更新時には期限対象のローリングファイルを退役し、永久ファイル、お気に入り、編集済みファイル、現在の壁紙、ブラックリスト項目を保護します。
- サムネイルは壁紙許容量とは別に最大64 MBのJPEGデータを使用し、ローリングファイルの置換後も保持されます。
- 月次ローテーションは元の日付または短い月の最終日を使用します。失われた間隔は最大1回だけキャッチアップ変更を行います。

## ライセンス

Wallpaper Sync は [GNU General Public License v3](LICENSE) の下で配布されます。作品や第三者素材は各ソースの利用条件に従います。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
