#!/bin/bash
set -euo pipefail
app="$HOME/.local/share/wallpaper-sync"
units="$HOME/.config/systemd/user"
systemctl --user disable --now wallpaper-sync-{refresh.timer,rotate.timer,wiki.timer,serve.service}
systemctl --user stop wallpaper-sync-{refresh,rotate,wiki}.service
/usr/bin/python3 "$app/sync.py" restore
rm -f "$units"/wallpaper-sync-{wiki.timer,wiki.service,serve.service,rotate.service,refresh.service,rotate.timer,refresh.timer}
systemctl --user daemon-reload
rm -f "$app"/{sync.py,wikiqueue.py,catalogue.py,thumbnails.py,nga.json,artworks.json,captions.py,languages.json,descriptions.json,monet.json,index.html,render.cjs,install.sh,uninstall.sh,README.md,LICENSE,desktop-A.jpg,desktop-B.jpg}
echo "Restored desktop. Library, catalogue and backups retained in $app"
