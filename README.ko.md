# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [**한국어**](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync는 갤러리에서 로컬 배경화면 라이브러리를 만들고 GNOME 데스크톱에서 이미지를 순환합니다. 모니터별 미리보기, 공용 또는 개별 배경화면, 즐겨찾기, 테마 필터, 영어·번체 중국어·간체 중국어 설명을 지원합니다.

![Claude Monet 갤러리와 가로·세로 디스플레이 미리보기 화면을 보여주는 Wallpaper Sync](docs/wallpaper-sync-monet.jpg)

데모는 가로 화면에 《수련 (아가판서스)》을, 세로 화면에 《양산을 든 여인》을 표시합니다. [클리블랜드 미술관](https://www.clevelandart.org/art/1960.81) · [내셔널 갤러리 오브 아트](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[작품 카탈로그](docs/artworks.ko.md) · [설치](#gnome에서-설치) · [미디어 추가](#미디어-추가) · [설정](#설정과-모니터)

## GNOME에서 설치

systemd 사용자 서비스를 사용하는 GNOME Linux 데스크톱이 필요합니다. 설치기는 Python 3.10 이상과 Requests, lxml, Pillow, PyGObject를 사용합니다. Ubuntu에서는 `python3-requests`, `python3-lxml`, `python3-pil`, `python3-gi`를 설치합니다. 데스크톱 설명에는 선택적으로 `python3-gi-cairo`, GTK/Pango 및 적절한 글꼴이 필요합니다.

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

설치기는 로컬 서비스와 타이머를 설정합니다. 완료 후 같은 컴퓨터의 브라우저에서 표시된 주소를 엽니다. 새 설치는 빈 라이브러리로 시작하며 기존 설치의 카탈로그와 라이브러리는 유지됩니다.

업데이트하려면 `git pull --ff-only`를 실행한 다음 `./install.sh`를 실행합니다. 업데이트 전에 카탈로그와 라이브러리를 백업하세요.

### 선택적 JavaScript 갤러리 렌더링

정적 갤러리는 Node가 필요 없습니다. JavaScript가 필요한 갤러리에서는 systemd 사용자 서비스의 `PATH`에 `node`를 추가하고 공식 배포판의 Chrome Stable과 애플리케이션 폴더의 Playwright를 설치한 뒤 **Render JavaScript**를 활성화합니다.

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## 미디어 추가

1. **Sources & rotation settings**를 펼치고 **Open artwork**에서 작품을 선택합니다.
2. **Add artwork**를 선택해 작품을 등록합니다.
3. **Download new images**를 선택해 모든 설정 소스를 확인합니다.
4. **Art** 또는 **Photography**에서 **Use** 또는 **Use…**를 선택해 배경화면으로 사용합니다.

사용자 갤러리의 공개 URL을 입력하고 테마와 작가 또는 출처를 지정할 수 있습니다. **Blacklist**는 이미지를 순환에서 제외하며, **Remove**는 소스 확인만 중지하고 이미 다운로드한 파일은 유지합니다.

## 아티스트 카탈로그와 저장소

카탈로그는 `library/`의 검증된 파일과 `originals/`의 보존된 사본을 집계합니다. 아티스트를 선택하고 매일, 매주 또는 매월 스케줄을 설정할 수 있습니다. **Rolling collection**은 오프라인 컬렉션을 7일, 14일 또는 30일로 제한합니다. **Download all**은 저장 용량 제한까지 적합한 다운로드를 영구 보관합니다.

순환 간격은 1~10,080의 분, 시간, 일, 주 또는 월로 설정할 수 있습니다. 영구 파일, 즐겨찾기, 편집된 파일, 현재 배경화면, 차단 항목은 보호됩니다.

## 설정과 모니터

- **해상도**: 4K에는 3840 × 2160을 사용합니다.
- **시간**: **Rotate every**에서 간격을 설정합니다.
- **디스플레이**: 공용 배경화면에는 **Same wallpaper**, 개별 배경화면에는 **Separate wallpapers**를 사용합니다.
- **순환**: 테마 또는 아티스트에 고정합니다.
- **언어**: 인터페이스와 설명 언어를 별도로 설정합니다.

레이아웃이 바뀌면 **Rescan**을 선택하세요. **One theme across monitors**는 모든 모니터에서 같은 테마를 유지합니다.

## 권리와 출처

앱은 설정된 출처에서 가져온 이미지만 저장합니다. 공유 전에 갤러리 이용 조건과 원본 작품 기록을 확인하세요.

### 사용자 갤러리 추가

공개 갤러리 페이지 URL을 **Gallery URL**에 붙여 넣고 테마와 작가 또는 출처를 지정하세요. 사진에는 **Photography**와 촬영자 출처를 사용하세요. **Render JavaScript**는 필요하고 허용된 경우에만 활성화하세요.

### 롤링 컬렉션과 미리보기

타이머는 Wikimedia 대기열을 작은 단계로 처리합니다. 대기 작업, 냉각 시간, 썸네일 및 원본은 카탈로그에 표시됩니다. 미리보기 확인은 원본을 새로 요청하지 않으며 이미 대기된 작업을 취소하지 않습니다.

**Artist Catalogue**를 열고 아티스트를 선택한 다음 원본을 받지 않고 계획을 저장하려면 **Save & fetch thumbnails only**를 사용하세요. **Artwork previews**에서 작품을 필터링하고 제목을 검색하며 **Preview only** 또는 **On this computer**를 선택할 수 있습니다.

### 모니터 재연결

**Separate wallpapers**와 **One theme across monitors**를 선택하세요. 레이아웃이 안정되면 GNOME이 모니터를 다시 감지하고 같은 테마의 개별 이미지를 복원합니다. 앱은 각 화면 방향에 맞는 작품을 우선합니다.

## 로컬 데이터와 유지관리

데이터는 `~/.local/share/wallpaper-sync/`에 저장됩니다. **Back up configuration**은 카탈로그와 GNOME 설정을 백업합니다. `library/`는 카탈로그와 함께 별도로 백업하세요.

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## 테스트

설치기에 사용한 Python 인터프리터로 오프라인 테스트를 실행합니다.

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

선택적 `test_render.py`는 합성 HTML로 JavaScript 갤러리 리더를 Playwright와 Chrome으로 테스트합니다. 체크아웃에 Playwright를 설치하거나 애플리케이션의 node_modules를 가리키도록 `NODE_PATH`를 설정하세요.

### 자세한 동작

- Wikimedia 타이머는 약 15분마다 확인하며 한 번에 페이지, 썸네일 또는 원본 중 최대 하나만 처리합니다.
- HTTP 429 또는 503 이후에는 최소 1시간 대기하고 `Retry-After`를 존중하며 지연을 최대 24시간까지 두 배로 늘릴 수 있습니다.
- 새로 고침 때 순환 파일의 교체 대상은 퇴역시키고 영구 파일, 즐겨찾기, 편집 파일, 현재 배경화면, 차단 항목은 보호합니다.
- 썸네일은 배경화면 용량과 별도로 최대 64MB의 JPEG 데이터를 사용하며 순환 파일 교체 후에도 유지됩니다.
- 월간 회전은 원래 날짜 또는 짧은 달의 마지막 날을 사용하며 놓친 간격은 최대 한 번만 보충 변경합니다.

## 라이선스

Wallpaper Sync는 [GNU General Public License v3](LICENSE)으로 배포됩니다. 작품과 기타 타사 자료는 각 출처의 이용 조건을 따릅니다.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
