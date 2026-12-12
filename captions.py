"""Wallpaper captions and optional desktop links. Originals are read only."""

from pathlib import Path
import json
import subprocess
import sys
from urllib.parse import urlsplit

from PIL import Image, ImageChops, ImageFilter

LANGUAGES = json.loads(Path(__file__).with_name("languages.json").read_text())
DESCRIPTIONS = json.loads(Path(__file__).with_name("descriptions.json").read_text())


def translate(text, language):
    return LANGUAGES[language].get(text, text)


def localized(row, custom, language):
    key = (
        "Monet/" + row["accession"]
        if row["artist"] == "Claude Monet" and row["accession"]
        else row["file"]
    )
    versions = DESCRIPTIONS.get(key, {})
    entry = versions.get(language, {})
    data = dict(row)
    for field in ("institution", "artist", "category"):
        data[field] = translate(data[field], language)
    if data["year"] and language != "en":
        data["year"] = (
            data["year"].replace("c. ", "約" if language == "zh-Hant" else "约") + "年"
        )
    data["title"] = entry.get("title", row["title"])
    result = describe(data, custom)
    result["original_note"] = entry.get("note", "")
    result["note"] = custom.get("note") or result["original_note"]
    result["language"] = language
    result["year"] = data["year"]
    result["artist"] = data["artist"]
    result["institution"] = data["institution"]
    return result


def web_link(url):
    """These are user-opened links, never shell commands or crawler inputs."""
    try:
        p = urlsplit(url)
        return bool(
            p.scheme in ("http", "https")
            and p.hostname
            and p.username is None
            and "\\" not in url
            and not any(c.isspace() or ord(c) < 32 for c in url)
        )
    except ValueError:
        return False


def describe(row, custom=None):
    """Resolve the same label and destination for desktop, menu and gallery."""
    custom = custom or {}
    title = row["title"]
    fallback = title or row["category"] or "Wallpaper"
    byline = " · ".join(
        str(value)
        for value in (row["artist"], row["year"], row["institution"])
        if value
    )
    link = next(
        (
            url
            for url in (custom.get("link"), row["source"], row["url"])
            if url and web_link(url)
        ),
        "",
    )
    return dict(
        title=custom.get("title") or fallback,
        byline=byline,
        note=custom.get("note", ""),
        link=link,
        original_title=fallback,
        custom=custom,
    )


def text_mask(text, width, size, family, max_lines):
    # Pango handles line breaks, character fallback and mixed scripts.
    import gi

    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    gi.require_foreign("cairo")
    import cairo
    from gi.repository import Pango, PangoCairo

    surface = cairo.ImageSurface(
        cairo.FORMAT_A8, width + 8, int(size * max_lines * 2.4) + 16
    )
    context = cairo.Context(surface)
    layout = PangoCairo.create_layout(context)
    font = Pango.FontDescription(family)
    font.set_absolute_size(round(size * Pango.SCALE))
    layout.set_font_description(font)
    layout.set_width(width * Pango.SCALE)
    layout.set_wrap(Pango.WrapMode.WORD_CHAR)
    layout.set_ellipsize(Pango.EllipsizeMode.END)
    layout.set_height(-max_lines)
    layout.set_text(" ".join(text.split()), -1)
    context.move_to(4, 4)
    context.set_source_rgba(1, 1, 1, 1)
    PangoCairo.show_layout(context, layout)
    surface.flush()
    mask = Image.frombytes(
        "L",
        (surface.get_width(), surface.get_height()),
        bytes(surface.get_data()),
        "raw",
        "L",
        surface.get_stride(),
        1,
    )
    return mask.crop(mask.getbbox()) if mask.getbbox() else None


def paint(image, details):
    """Render on a fitted, per-display copy using a feathered lower-left scrim."""
    w, h = image.size
    if min(w, h) < 160:
        return
    scale = min(w, h) / 1080
    left = round(w * 0.036)
    bottom = min(round(h * 0.10), max(84, round(h * 0.046)))
    max_width = round(min(w * 0.86, 760 * scale))
    layers = []
    for text, points, font, lines in (
        (details["title"], 24, "Noto Serif", 2),
        (details["byline"], 15, "Noto Sans Medium", 2),
        (details["note"], 14, "Noto Sans", 2),
    ):
        if text:
            mask = text_mask(text, max_width, max(5, points * scale), font, lines)
            if mask is not None:
                layers.append(mask)
    if not layers:
        return
    gap = max(2, round(10 * scale))
    block = sum(m.height for m in layers) + gap * (len(layers) - 1)
    top = h - bottom - block
    if top < 0:
        return
    reach = left + max(m.width for m in layers)
    fade_y = round(min(top, 155 * scale))
    fade_x = round(min(w - reach, 355 * scale))
    sw, sh = reach + fade_x, h - top + fade_y

    def feather(length, fade):
        # Smoothstep keeps both edges of the gradient soft.
        data = []
        for i in range(length):
            t = min(1, i / max(1, fade))
            data.append(round(255 * t * t * (3 - 2 * t)))
        return bytes(data)

    vertical = Image.frombytes("L", (1, sh), feather(sh, fade_y)).resize((sw, sh))
    horizontal = Image.frombytes("L", (sw, 1), feather(sw, fade_x)[::-1]).resize(
        (sw, sh)
    )
    scrim = ImageChops.multiply(vertical, horizontal).point(lambda x: x * 0.57)
    image.paste((0, 0, 0), (0, h - sh, sw, h), scrim)
    y = top
    for mask in layers:
        pad = max(2, round(3 * scale))
        shadow = Image.new("L", (mask.width + 2 * pad, mask.height + 2 * pad))
        shadow.paste(mask, (pad, pad))
        image.paste(
            (0, 0, 0),
            (left - pad, y - pad + max(1, round(scale))),
            shadow.filter(ImageFilter.GaussianBlur(pad / 2)),
        )
        image.paste((255, 255, 255), (left, y), mask)
        y += mask.height + gap


class DesktopMenu:
    """Isolate the optional GTK event loop from the HTTP server."""

    def __init__(self):
        self.process = None

    def enable(self, enabled):
        if self.process and self.process.poll() is None:
            if enabled:
                return
            self.process.terminate()
            self.process.wait(timeout=4)
        if not enabled:
            return
        import select

        self.process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("sync.py")), "indicator"],
            stdout=subprocess.PIPE,
            text=True,
        )
        ready, _, _ = select.select([self.process.stdout], [], [], 5)
        if not ready or self.process.stdout.readline().strip() != "ready":
            self.enable(False)
            raise ValueError(
                "Desktop menu unavailable. Check GNOME AppIndicators and GTK 3."
            )


def run_menu(read_items, read_language):
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("AyatanaAppIndicator3", "0.1")
    from gi.repository import Gtk, Gio, GLib, AyatanaAppIndicator3 as Indicator

    if not Gtk.init_check()[0]:
        raise RuntimeError("No graphical session")
    app = Indicator.Indicator.new(
        "wallpaper-sync",
        "folder-pictures-symbolic",
        Indicator.IndicatorCategory.APPLICATION_STATUS,
    )
    app.set_title("Wallpaper Sync")
    last = None

    def update():
        nonlocal last
        items = read_items()
        language = read_language()
        if (items, language) == last:
            return True
        menu = Gtk.Menu()

        def open_link(_, uri):
            Gio.AppInfo.launch_default_for_uri(uri, None)

        for monitor, details in items:
            label = Gtk.MenuItem.new_with_label(monitor)
            label.set_sensitive(False)
            menu.append(label)
            title = details["title"]
            if len(title) > 54:
                title = title[:53] + "…"
            item = Gtk.MenuItem.new_with_label(title + " ↗")
            if details["link"]:
                item.connect("activate", open_link, details["link"])
            else:
                item.set_sensitive(False)
            menu.append(item)
            menu.append(Gtk.SeparatorMenuItem())
        home = Gtk.MenuItem.new_with_label(translate("Open Wallpaper Sync", language))
        home.connect("activate", open_link, "http://127.0.0.1:8743/")
        menu.append(home)
        menu.show_all()
        app.set_menu(menu)
        last = items, language
        return True

    update()
    app.set_status(Indicator.IndicatorStatus.ACTIVE)
    GLib.timeout_add_seconds(10, update)
    print("ready", flush=True)
    Gtk.main()
