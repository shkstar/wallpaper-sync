#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
app="$HOME/.local/share/wallpaper-sync"
units="$HOME/.config/systemd/user"
python=/usr/bin/python3
if [[ ${1:-} == --help ]]; then
    echo "Usage: ./install.sh [PRIVATE_BACKUP_FOLDER]"
    exit 0
fi
"$python" -c 'import requests,lxml.html,PIL,gi'
command -v gsettings >/dev/null
mkdir -p "$app" "$units"
if [[ "$PWD" != "$app" ]];then
 for f in sync.py catalogue.py wikiqueue.py thumbnails.py nga.json captions.py languages.json descriptions.json monet.json artworks.json index.html render.cjs install.sh uninstall.sh README.md LICENSE;do cp "$f" "$app/";done
fi
if [[ -n "${1:-}" && ! -e "$app/catalog.db" ]];then
 cp -r "$1/library" "$1/catalog.db" "$app/"
fi
"$python" "$app/sync.py" backup
for job in serve rotate refresh wiki;do
 type=oneshot
 if [[ $job == serve ]];then type=simple;fi
 cat >"$units/wallpaper-sync-$job.service" <<EOF
[Unit]
Description=Wallpaper Sync $job
After=graphical-session-pre.target
PartOf=graphical-session.target
[Service]
Type=$type
ExecStart=$python "%h/.local/share/wallpaper-sync/sync.py" $job
UMask=0077
Nice=10
TimeoutStartSec=2h
[Install]
WantedBy=graphical-session.target
EOF
done
if [[ ! -e "$units/wallpaper-sync-rotate.timer" ]];then
cat >"$units/wallpaper-sync-rotate.timer" <<EOF
[Unit]
Description=Rotate Wallpaper Sync
[Timer]
OnActiveSec=30min
OnUnitActiveSec=30min
AccuracySec=1s
[Install]
WantedBy=timers.target
EOF
fi
cat >"$units/wallpaper-sync-refresh.timer" <<EOF
[Unit]
Description=Refresh Wallpaper Sync daily
[Timer]
OnCalendar=*-*-* 05:10:00
Persistent=true
[Install]
WantedBy=timers.target
EOF
cat >"$units/wallpaper-sync-wiki.timer" <<EOF
[Unit]
Description=Process one Wikimedia task per quarter hour
[Timer]
OnActiveSec=2min
OnUnitActiveSec=15min
RandomizedDelaySec=45s
[Install]
WantedBy=timers.target
EOF
systemctl --user daemon-reload
systemctl --user enable --now wallpaper-sync-{refresh.timer,rotate.timer,wiki.timer,serve.service}
systemctl --user restart wallpaper-sync-serve.service
echo "Open http://127.0.0.1:8743/ to add sources and manage wallpapers."
