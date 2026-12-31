# Wallpaper Sync

Readme : [English](README.md) · [**Français**](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Wallpaper Sync crée une bibliothèque locale à partir de galeries et fait défiler les images sur le bureau GNOME. L’application prend en charge les aperçus par écran, les fonds partagés ou distincts, les favoris, les filtres par thème et les légendes facultatives en anglais, chinois traditionnel et chinois simplifié.

![Wallpaper Sync affichant la galerie Claude Monet et les aperçus pour des écrans paysage et portrait](docs/wallpaper-sync-monet.jpg)

La démonstration affiche *Nymphéas (Agapanthus)* sur l’écran paysage et *La Femme à l’ombrelle* sur l’écran portrait. [Musée d’art de Cleveland](https://www.clevelandart.org/art/1960.81) · [National Gallery of Art](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[Catalogue des œuvres](docs/artworks.fr.md) · [Installation](#installation-sur-gnome) · [Ajouter des médias](#ajouter-des-médias) · [Paramètres](#paramètres-et-écrans)

## Installation sur GNOME

Utilisez Linux avec GNOME et les services utilisateur systemd. L’installation utilise Python 3.10 ou supérieur avec Requests, lxml, Pillow et PyGObject. Sur Ubuntu, installez les paquets `python3-requests`, `python3-lxml`, `python3-pil` et `python3-gi`. Les légendes optionnelles nécessitent `python3-gi-cairo`, GTK/Pango et des polices adaptées. Le menu optionnel utilise GTK 3, Ayatana AppIndicator et GNOME AppIndicator.

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

L’installeur configure les services et minuteries locales. Lorsqu’il a terminé, ouvrez l’adresse indiquée dans un navigateur sur le même ordinateur. Une nouvelle installation commence avec une bibliothèque vide ; une installation existante conserve son catalogue et ses fichiers.

Pour mettre à jour une copie propre : `git pull --ff-only` puis `./install.sh`. Sauvegardez votre catalogue et votre bibliothèque avant toute mise à jour.

### Rendu JavaScript facultatif

Les galeries statiques ne nécessitent pas Node. Pour les galeries JavaScript, rendez `node` disponible dans le `PATH` du service systemd, installez Chrome stable et Playwright dans le dossier de l’application, puis activez **Render JavaScript**. Voir [la documentation Playwright](https://playwright.dev/docs/browsers).

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## Ajouter des médias

1. Développez **Sources & rotation settings**. Choisissez une œuvre dans **Open artwork**, consultez sa source, puis choisissez **Add artwork**.
2. Choisissez **Download new images** pour vérifier toutes les sources configurées.
3. Parcourez **Art** ou **Photography**, puis choisissez **Use** ou **Use…** pour appliquer un fond.
4. Pour vos propres galeries, saisissez une URL publique, indiquez un thème et un artiste ou une source, puis ajoutez la source.

Les favoris sont conservés en permanence. **Blacklist** exclut une image de la rotation. **Remove** arrête seulement la surveillance d’une source ; les fichiers déjà téléchargés restent dans la bibliothèque.

## Catalogue des artistes et stockage

Le catalogue compte les médias vérifiés dans `library/` et les copies préservées dans `originals/`. Choisissez des artistes, une fréquence quotidienne, hebdomadaire ou mensuelle, puis **Save plan** ou **Save & expand collection**. **Rolling collection** limite l’offre hors ligne à 7, 14 ou 30 jours. **Download all** conserve les téléchargements éligibles jusqu’à la limite de stockage configurée.

La rotation peut être réglée de 1 minute à 10 080 mois. Les choix quotidiens, hebdomadaires et mensuels utilisent des contrôles persistants à l’heure locale. Les fichiers permanents, favoris, fichiers modifiés, fonds actifs et entrées bloquées sont protégés.

## Paramètres et écrans

- **Résolution** : utilisez 3840 × 2160 pour du 4K et désactivez le fallback 2560 × 1440 si nécessaire.
- **Horaires** : choisissez une unité et une fréquence dans **Rotate every**.
- **Écrans** : utilisez **Same wallpaper** pour les dupliquer ou **Separate wallpapers** pour les prévisualiser indépendamment.
- **Rotation** : épinglez la rotation à un artiste ou à un thème.
- **Langue** : configurez séparément les langues de l’interface et des descriptions.

Après avoir changé la disposition des écrans, choisissez **Rescan**. Une galerie peut désigner un artiste différent pour chaque écran à moins d’activer **One theme across monitors**.

## Droits et sources

L’application ne conserve des œuvres que lorsqu’elles proviennent de sources configurées. Vérifiez les conditions d’utilisation des galeries et consultez les notices originales avant toute redistribution.

### Ajouter votre propre galerie

Collez une page de galerie publique dans **Gallery URL**. Indiquez un thème et le nom de l’artiste ou la source. Pour les photographies, utilisez **Photography** et indiquez le photographe. Activez **Render JavaScript** uniquement si nécessaire et autorisé. L’application importe des sources web, mais n’offre aucun téléversement local.

### Collection progressive et aperçus

La minuterie vérifie régulièrement la file Wikimedia en plusieurs petites étapes. Les travaux en attente, les temps de refroidissement, les miniatures et les originaux sont affichés dans le catalogue. Une vérification en aperçu ne demande pas automatiquement les originaux ni n’annule les travaux déjà placés dans la file.

Ouvrez **Artist Catalogue**, choisissez des artistes, puis **Save & fetch thumbnails only** pour enregistrer le plan sans télécharger les originaux. **Artwork previews** permet de filtrer les œuvres, de rechercher des titres et de choisir **Preview only** ou **On this computer**.

### Reconnexion d’un écran

Sélectionnez **Separate wallpapers** et **One theme across monitors**. Après la reconnexion d’un écran, GNOME restaure les images distinctes une fois la disposition stabilisée. L’application privilégie les œuvres correspondant à l’orientation de chaque écran et peut élargir le thème si nécessaire.

## Données locales et maintenance

Les données sont conservées dans `~/.local/share/wallpaper-sync/`. Utilisez **Back up configuration** pour sauvegarder la catalogue et les paramètres GNOME. Sauvegardez séparément `library/`.

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## Tests

Exécutez les tests hors ligne avec l’interpréteur Python utilisé par l’installeur.

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

Le test facultatif `test_render.py` utilise Playwright et Chrome pour tester les galeries JavaScript avec du HTML synthétique. Installez Playwright dans le dépôt ou définissez `NODE_PATH` vers les modules de l’installation applicative.

### Vérifications détaillées

- La minuterie Wikimedia vérifie environ toutes les 15 minutes et traite au plus une page, miniature ou image originale par passage.
- Les échecs HTTP 429 ou 503 appliquent un délai d’au moins une heure, respectent `Retry-After` et peuvent doubler le délai jusqu’à 24 heures.
- La collection progressive fait expirer les fichiers éligibles lors du rafraîchissement tout en protégeant les fichiers permanents, favoris, modifiés, actifs et bloqués.
- Les miniatures locales utilisent jusqu’à 64 Mo de données JPEG séparées du stockage des fonds. Elles survivent au remplacement des fichiers progressifs.
- Mensuel signifie le jour d’origine ou le dernier jour du mois plus court. Les intervalles manqués produisent au plus une mise à jour de rattrapage.

## Licence

Wallpaper Sync est distribué sous [GNU General Public License v3](LICENSE). Les œuvres et autres contenus tiers restent soumis aux conditions de leurs sources.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
