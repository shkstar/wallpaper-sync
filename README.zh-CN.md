# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [**简体中文**](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync 会从画廊建立本地壁纸库，并在 GNOME 桌面上轮播图片。应用支持逐台显示器预览、共享或独立壁纸、收藏夹、主题筛选，以及英文、繁体中文和简体中文的可选说明。

![Wallpaper Sync 显示 Claude Monet 图库，以及横屏和竖屏显示器预览](docs/wallpaper-sync-monet.jpg)

演示在横屏上显示《睡莲（水龙骨）》，在竖屏上显示《撑阳伞的女人》。[克利夫兰艺术博物馆](https://www.clevelandart.org/art/1960.81) · [美国国家美术馆](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[作品目录](docs/artworks.zh-CN.md) · [安装](#在-gnome-上安装) · [添加媒体](#添加媒体) · [设置](#设置与显示器)

## 在 GNOME 上安装

使用带有 systemd 用户服务的 GNOME Linux 桌面。安装程序使用系统 Python 3.10 或更高版本，以及 Requests、lxml、Pillow 和 PyGObject。在 Ubuntu 上可安装 `python3-requests`、`python3-lxml`、`python3-pil` 和 `python3-gi`。可选桌面说明还需要 `python3-gi-cairo`、GTK/Pango 和合适的字体。

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

安装程序会配置本地服务和定时器。完成后，在同一台电脑的浏览器中打开安装程序显示的地址。全新安装从空库开始；现有安装会保留目录和库。

更新干净的副本时，先运行 `git pull --ff-only`，再运行 `./install.sh`。更新前请备份目录和库。

### 可选的 JavaScript 图库渲染

静态图库不需要 Node。对于需要 JavaScript 的图库，请让 `node` 可被 systemd 用户服务的 `PATH` 找到，安装官方 Google Chrome Stable，并在应用目录安装 Playwright，然后启用 **Render JavaScript**。详见 [Playwright 浏览器文档](https://playwright.dev/docs/browsers)。

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## 添加媒体

1. 展开 **Sources & rotation settings**，在 **Open artwork** 中选择作品并查看来源。
2. 选择 **Add artwork** 注册作品。
3. 选择 **Download new images** 检查所有已配置的来源。
4. 在 **Art** 或 **Photography** 中选择 **Use** 或 **Use…** 将图片设为壁纸。

自定义画廊只需粘贴公开网址，并填写主题、艺术家或署名。**Blacklist** 会将图片排除在轮播之外；**Remove** 会停止检查来源，但保留已经下载的文件。

## 艺术家目录与存储

目录会统计 `library/` 中已验证的媒体和 `originals/` 中保留的副本。选择艺术家，并设定每日、每周或每月计划。**Rolling collection** 可将离线供应限制为 7、14 或 30 天。**Download all** 会在存储上限内永久保留符合条件的下载。

轮播间隔可以设置为 1 到 10,080，单位为分钟、小时、天、周或月。永久图片、收藏、手动修改的文件、当前壁纸和黑名单条目受到保护。

## 设置与显示器

- **分辨率**：4K 使用 3840 × 2160。
- **时间**：在 **Rotate every** 中设置间隔。
- **显示器**：**Same wallpaper** 使用相同壁纸，**Separate wallpapers** 可逐屏预览。
- **轮播**：可固定到一个主题或艺术家。
- **语言**：界面语言和说明语言可分别设置。

修改显示器布局后选择 **Rescan**。启用 **One theme across monitors** 可让所有显示器保持同一主题或艺术家。

## 权利与来源

应用只保存从已配置来源获取的图片。分享前请检查画廊使用条款，并查看原始作品记录。

### 添加自己的画廊

将公开画廊页面网址粘贴到 **Gallery URL**，并填写主题、艺术家或署名。照片使用 **Photography** 并标注摄影者。仅在需要且获得许可时启用 **Render JavaScript**。应用只导入网页来源，不提供本地文件上传。

### 滚动收藏与缩略图预览

定时器会分小批处理 Wikimedia 队列。待处理作品、冷却时间、缩略图和原图会显示在目录中。仅预览检查不会请求新的原图，也不会取消已经排队的任务。

打开 **Artist Catalogue**，选择艺术家，然后使用 **Save & fetch thumbnails only** 保存计划而不下载原图。**Artwork previews** 可筛选艺术家、搜索标题，并在 **Preview only** 与 **On this computer** 间切换。

### 重新连接显示器

选择 **Separate wallpapers** 与 **One theme across monitors**。布局稳定后，GNOME 再次检测到显示器时，会恢复同一主题下的独立图片。应用优先选择符合每个屏幕方向的作品，并可在需要时扩大主题。

## 本地数据与维护

数据保存在 `~/.local/share/wallpaper-sync/`。**Back up configuration** 会备份目录和 GNOME 设置；请与目录一起分别备份 `library/`。

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## 测试

使用安装程序所用的 Python 解释器运行离线测试。

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

可选的 `test_render.py` 使用 Playwright 和 Chrome，通过合成 HTML 测试 JavaScript 图库读取器。请在检出目录安装 Playwright，或将 `NODE_PATH` 指向应用目录中的 node_modules。

### 详细行为

- Wikimedia 定时器约每 15 分钟检查一次，每次最多处理一个页面、缩略图或原图。
- 遇到 HTTP 429 或 503 时至少等待一小时，遵守 `Retry-After`，并可将延迟最多翻倍至 24 小时。
- 刷新期间会退役符合条件的滚动文件，同时保护永久文件、收藏、编辑文件、当前壁纸和黑名单条目。
- 缩略图最多使用 64 MB JPEG 数据，独立于壁纸配额，并在滚动文件替换后继续保留。
- 月度轮播使用原始日期或较短月份的最后一天；错过的日历间隔最多只触发一次追赶更新。

## 许可证

Wallpaper Sync 使用 [GNU General Public License v3](LICENSE) 分发。作品及第三方材料受各自来源条款约束。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
