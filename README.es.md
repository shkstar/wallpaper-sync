# Wallpaper Sync

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [**Español**](README.es.md)

Wallpaper Sync crea una biblioteca local a partir de galerías y cambia los fondos en el escritorio GNOME. La aplicación admite vistas previas por monitor, fondos compartidos o independientes, favoritos, filtros por tema y subtítulos opcionales en inglés, chino tradicional y chino simplificado.

![Wallpaper Sync mostrando la galería Claude Monet y vistas previas para pantallas horizontales y verticales](docs/wallpaper-sync-monet.jpg)

La demostración muestra *Nenúfares (Agapanthus)* en la pantalla horizontal y *Mujer con sombrilla* en la vertical. [Museo de Arte de Cleveland](https://www.clevelandart.org/art/1960.81) · [Galería Nacional de Arte](https://www.nga.gov/artworks/61379-woman-parasol-madame-monet-and-her-son)

[Catálogo de obras](docs/artworks.es.md) · [Instalación](#instalación-en-gnome) · [Añadir medios](#añadir-medios) · [Configuración](#configuración-y-monitores)

## Instalación en GNOME

Usa un escritorio Linux con GNOME y servicios de usuario systemd. El instalador utiliza Python 3.10 o posterior con Requests, lxml, Pillow y PyGObject. En Ubuntu, instala `python3-requests`, `python3-lxml`, `python3-pil` y `python3-gi`. Los subtítulos opcionales requieren `python3-gi-cairo`, GTK/Pango y fuentes adecuadas.

```sh
git clone https://github.com/shkstar/wallpaper-sync.git
cd wallpaper-sync
./install.sh
```

El instalador configura el servicio local y los temporizadores. Al terminar, abre en el navegador del mismo equipo la dirección indicada. Una instalación nueva empieza con una biblioteca vacía. Las instalaciones existentes conservan el catálogo y la biblioteca.

Para actualizar: ejecuta `git pull --ff-only` y después `./install.sh`. Haz una copia de seguridad del catálogo y la biblioteca antes de actualizar.

### Renderizado JavaScript opcional

Las galerías estáticas no necesitan Node. Para galerías que requieren JavaScript, añade `node` al `PATH` del servicio systemd, instala Google Chrome estable y Playwright en la carpeta de la aplicación y activa **Render JavaScript**. Consulta la [documentación de Playwright](https://playwright.dev/docs/browsers).

```sh
npm install --prefix "$HOME/.local/share/wallpaper-sync" --no-save playwright
```

## Añadir medios

1. Expande **Sources & rotation settings**. En **Open artwork**, elige una obra y revisa su fuente.
2. Elige **Add artwork** para registrar una obra.
3. Elige **Download new images** para comprobar todas las fuentes.
4. Navega por **Art** o **Photography** y selecciona **Use** o **Use…** para usar una imagen.

Para una galería propia, pega una URL pública y añade un tema y artista o atribución. **Blacklist** excluye una imagen de la rotación. **Remove** deja de comprobar una fuente sin borrar los archivos ya descargados.

## Catálogo de artistas y almacenamiento

El catálogo cuenta los archivos comprobados en `library/` y las copias preservadas en `originals/`. Selecciona artistas y elige una frecuencia diaria, semanal o mensual. **Rolling collection** limita la colección sin conexión a 7, 14 o 30 días. **Download all** conserva las descargas elegibles hasta el límite de almacenamiento.

La rotación admite intervalos de 1 a 10.080 y puede usar minutos, horas, días, semanas o meses. Las imágenes permanentes, los favoritos, los archivos editados, los fondos activos y los elementos bloqueados están protegidos.

## Configuración y monitores

- **Resolución**: usa 3840 × 2160 para 4K y desactiva el fallback de 2560 × 1440 si es necesario.
- **Frecuencia**: ajusta el intervalo en **Rotate every**.
- **Pantallas**: usa **Same wallpaper** para duplicar el fondo o **Separate wallpapers** para previsualizarlos por separado.
- **Rotación**: fija la rotación a un artista o tema.
- **Idioma**: configura por separado el idioma de la interfaz y las descripciones.

Después de cambiar la disposición, usa **Rescan**. **One theme across monitors** mantiene el mismo artista en todas las pantallas.

## Derechos y fuentes

La aplicación solo guarda imágenes obtenidas desde fuentes configuradas. Comprueba las condiciones de uso de cada galería y consulta el registro original antes de compartir una obra.

### Añadir tu propia galería

Pega una página pública en **Gallery URL** e indica un tema y el artista o atribución. Para fotografías, usa **Photography** y atribuye al fotógrafo. Activa **Render JavaScript** solo cuando sea necesario y esté permitido. La aplicación importa fuentes web y no ofrece subida local.

### Colección progresiva y vistas previas

El temporizador procesa la cola de Wikimedia en pasos pequeños. El catálogo muestra el trabajo pendiente, los enfriamientos, las miniaturas y los originales. Una comprobación de vistas previas no descarga originales ni cancela trabajos ya en cola.

Abre **Artist Catalogue**, elige artistas y usa **Save & fetch thumbnails only** para guardar el plan sin descargar originales. **Artwork previews** permite filtrar, buscar títulos y seleccionar **Preview only** o **On this computer**.

### Reconectar una pantalla

Selecciona **Separate wallpapers** y **One theme across monitors**. Cuando GNOME detecte de nuevo una pantalla, restaurará una imagen distinta por pantalla después de estabilizarse el diseño. La aplicación prioriza obras compatibles con la orientación de cada pantalla.

## Datos locales y mantenimiento

Los datos se guardan en `~/.local/share/wallpaper-sync/`. Usa **Back up configuration** para copiar el catálogo y la configuración de GNOME. Haz una copia separada de `library/`.

```sh
systemctl --user status wallpaper-sync-serve.service
systemctl --user list-timers 'wallpaper-sync-*'
journalctl --user -u 'wallpaper-sync-*' -n 60
```

## Pruebas

Ejecuta las pruebas sin conexión con el mismo intérprete Python que usa el instalador.

```sh
for test in test_sync.py test_wikiqueue.py test_catalogue.py test_thumbnails.py test_artworks.py test_themes.py test_languages.py test_monitors.py test_captions.py; do
  /usr/bin/python3 "$test"
done
```

La prueba opcional `test_render.py` usa Playwright y Chrome para probar galerías JavaScript con HTML sintético. Instala Playwright en el repositorio o establece `NODE_PATH` a los módulos de la instalación.

### Detalles adicionales

- El temporizador de Wikimedia revisa aproximadamente cada 15 minutos y procesa como máximo una página, miniatura u original por ejecución.
- Los errores HTTP 429 o 503 esperan al menos una hora, respetan `Retry-After` y pueden duplicar el retraso hasta 24 horas.
- La colección móvil retira archivos elegibles durante la actualización y protege originales permanentes, favoritos, archivos editados, fondos activos y elementos bloqueados.
- Las miniaturas usan hasta 64 MB de JPEG separados del límite de fondos y sobreviven a la sustitución de archivos móviles.
- La frecuencia mensual usa el día original o el último día del mes más corto. Los intervalos omitidos producen como máximo un cambio de recuperación.

## Licencia

Wallpaper Sync se distribuye bajo la [GNU General Public License v3](LICENSE). Las obras y el material de terceros están sujetos a las condiciones de sus fuentes.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
