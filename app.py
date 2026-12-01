# -*- coding: utf-8 -*-
"""
رسّام الخرائط — Visual Mapper
غلاف ويندوز: يعرض الواجهة (index.html) داخل نافذة WebView2 ويوفر لها
الحفظ والفتح وتصدير الصور وملفات PDF عبر نوافذ ويندوز الأصلية.
"""
import os
import sys
import io
import json
import base64
import mimetypes
import webbrowser

APP_NAME = "رسّام الخرائط"


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "VisualMapper")
    os.makedirs(d, exist_ok=True)
    return d


# البرامج ذات الواجهة بدون نافذة أوامر ليس لها stdout/stderr
if sys.stdout is None or sys.stderr is None:
    try:
        _f = open(os.path.join(data_dir(), "debug.log"), "a", encoding="utf-8", buffering=1)
    except Exception:
        _f = open(os.devnull, "w")
    sys.stdout = sys.stdout or _f
    sys.stderr = sys.stderr or _f

AUTOSAVE = os.path.join(data_dir(), "autosave.vmap")

FILTERS = {
    "vmap": ("خريطة (*.vmap)",),
    "png": ("صورة PNG (*.png)",),
    "jpg": ("صورة JPG (*.jpg;*.jpeg)",),
    "pdf": ("ملف PDF (*.pdf)",),
    "svg": ("رسم SVG (*.svg)",),
    "txt": ("ملف نصي (*.txt)",),
    "webp": ("صورة WEBP (*.webp)",),
    "gif": ("صورة GIF (*.gif)",),
}
IMAGE_TYPES = ("الصور (*.png;*.jpg;*.jpeg;*.gif;*.webp;*.bmp;*.svg;*.ico)", "كل الملفات (*.*)")


def _dialog_const(name):
    import webview
    fd = getattr(webview, "FileDialog", None)
    if fd is not None:
        return getattr(fd, name)
    return getattr(webview, name + "_DIALOG")


def _first(result):
    if not result:
        return None
    if isinstance(result, (list, tuple)):
        return result[0] if result else None
    return result


class Api:
    def __init__(self):
        self.window = None
        self.start_path = None
        for a in sys.argv[1:]:
            if a.lower().endswith((".vmap", ".json")) and os.path.isfile(a):
                self.start_path = os.path.abspath(a)
                break

    # ---------- مساعدات
    def _ask_save(self, name, kind):
        types = FILTERS.get(kind, ("كل الملفات (*.*)",))
        try:
            res = self.window.create_file_dialog(_dialog_const("SAVE"), save_filename=name, file_types=types)
        except Exception:
            res = self.window.create_file_dialog(_dialog_const("SAVE"), save_filename=name)
        path = _first(res)
        if path and kind and not os.path.splitext(path)[1]:
            path += "." + kind
        return path

    # ---------- واجهة JS
    def startup(self):
        if self.start_path:
            try:
                with open(self.start_path, "r", encoding="utf-8") as f:
                    return {"path": self.start_path, "content": f.read()}
            except Exception:
                pass
        return None

    def save_text(self, content, name, kind):
        path = self._ask_save(name, kind)
        if not path:
            return None
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return path

    def save_to_path(self, path, content):
        try:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(content)
            os.replace(tmp, path)
            return True
        except Exception:
            return False

    def open_doc(self):
        try:
            res = self.window.create_file_dialog(_dialog_const("OPEN"), file_types=FILTERS["vmap"] + ("كل الملفات (*.*)",))
        except Exception:
            res = self.window.create_file_dialog(_dialog_const("OPEN"))
        path = _first(res)
        if not path:
            return None
        with open(path, "r", encoding="utf-8") as f:
            return {"path": path, "content": f.read()}

    def save_image(self, data_url, name, kind):
        path = self._ask_save(name, kind)
        if not path:
            return None
        head, b64 = data_url.split(",", 1)
        raw = base64.b64decode(b64) if ";base64" in head else b64.encode("utf-8")
        if kind == "pdf":
            from PIL import Image
            im = Image.open(io.BytesIO(raw))
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, (255, 255, 255))
                bg.paste(im, mask=im.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            im.save(path, "PDF", resolution=200.0)
        else:
            with open(path, "wb") as f:
                f.write(raw)
        return path

    def pick_images(self, multiple=True):
        try:
            res = self.window.create_file_dialog(_dialog_const("OPEN"), allow_multiple=bool(multiple), file_types=IMAGE_TYPES)
        except Exception:
            res = self.window.create_file_dialog(_dialog_const("OPEN"), allow_multiple=bool(multiple))
        if not res:
            return []
        paths = list(res) if isinstance(res, (list, tuple)) else [res]
        out = []
        for p in paths:
            try:
                mime = mimetypes.guess_type(p)[0] or "image/png"
                if p.lower().endswith(".svg"):
                    mime = "image/svg+xml"
                with open(p, "rb") as f:
                    out.append(f"data:{mime};base64," + base64.b64encode(f.read()).decode("ascii"))
            except Exception:
                pass
        return out

    def autosave(self, content):
        try:
            tmp = AUTOSAVE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(content)
            os.replace(tmp, AUTOSAVE)
            return True
        except Exception:
            return False

    def load_autosave(self):
        try:
            with open(AUTOSAVE, "r", encoding="utf-8") as f:
                return f.read()
        except Exception:
            return None

    def set_title(self, title):
        try:
            self.window.set_title(title)
        except Exception:
            pass

    def open_url(self, url):
        if url and url.startswith(("http://", "https://", "mailto:")):
            webbrowser.open(url)


def main():
    import webview
    api = Api()
    window = webview.create_window(
        APP_NAME,
        url=resource_path("index.html"),
        js_api=api,
        width=1440,
        height=900,
        min_size=(1000, 640),
        text_select=False,
        background_color="#FFFFFF",
        maximized=True,
    )
    api.window = window
    webview.start(gui="edgechromium", private_mode=False, storage_path=os.path.join(data_dir(), "webview"))


if __name__ == "__main__":
    main()
