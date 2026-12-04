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
import time
import base64
import mimetypes
import subprocess
import traceback
import webbrowser

APP_NAME = "رسّام الخرائط"
APP_VERSION = "1.2.0"


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def data_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.join(base, "VisualMapper")
    os.makedirs(d, exist_ok=True)
    return d


# البرامج ذات الواجهة بدون نافذة أوامر ليس لها stdout/stderr
LOG_FILE = os.path.join(data_dir(), "debug.log")
if sys.stdout is None or sys.stderr is None:
    try:
        _f = open(LOG_FILE, "a", encoding="utf-8", buffering=1)
    except Exception:
        _f = open(os.devnull, "w")
    sys.stdout = sys.stdout or _f
    sys.stderr = sys.stderr or _f


def log(msg):
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(msg) + "\n")
    except Exception:
        pass


def documents_dir():
    """مجلد المستندات الحقيقي (حتى لو كان منقولاً إلى OneDrive)."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes
            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def maps_dir():
    d = os.path.join(documents_dir(), "رسام الخرائط")
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        d = documents_dir()
    return d


AUTOSAVE = os.path.join(data_dir(), "autosave.vmap")
RECENT = os.path.join(data_dir(), "recent.json")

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
    return str(result)


class Api:
    def __init__(self):
        self._window = None
        self._start_path = None
        self._last_dir = None
        for a in sys.argv[1:]:
            if a.lower().endswith((".vmap", ".json")) and os.path.isfile(a):
                self._start_path = os.path.abspath(a)
                break

    # ---------- مساعدات
    def _dir(self):
        if self._last_dir and os.path.isdir(self._last_dir):
            return self._last_dir
        return maps_dir()

    def _dialog(self, kind_const, **kw):
        """يفتح نافذة ملفات ويندوز، مع محاولات احتياطية إن رفض pywebview بعض الخيارات."""
        attempts = [dict(kw, directory=self._dir()), kw, {k: v for k, v in kw.items() if k != "file_types"}]
        last = None
        for opts in attempts:
            try:
                return self._window.create_file_dialog(kind_const, **opts)
            except Exception as e:
                last = e
                log("dialog error: " + repr(e))
        raise last

    def _ask_save(self, name, kind):
        types = FILTERS.get(kind, ("كل الملفات (*.*)",))
        path = _first(self._dialog(_dialog_const("SAVE"), save_filename=name, file_types=types))
        if not path:
            return None
        if kind and not os.path.splitext(path)[1]:
            path += "." + kind
        self._last_dir = os.path.dirname(path)
        return path

    def _add_recent(self, path):
        try:
            items = self._read_recent()
            items = [p for p in items if os.path.normcase(p) != os.path.normcase(path)]
            items.insert(0, path)
            with open(RECENT, "w", encoding="utf-8") as f:
                json.dump(items[:15], f, ensure_ascii=False)
        except Exception as e:
            log("recent: " + repr(e))

    def _read_recent(self):
        try:
            with open(RECENT, "r", encoding="utf-8") as f:
                return [p for p in json.load(f) if isinstance(p, str)]
        except Exception:
            return []

    # ---------- واجهة JS
    def info(self):
        return {"version": APP_VERSION, "maps_dir": maps_dir()}

    def startup(self):
        if self._start_path:
            try:
                with open(self._start_path, "r", encoding="utf-8") as f:
                    self._add_recent(self._start_path)
                    return {"path": self._start_path, "content": f.read()}
            except Exception:
                pass
        return None

    def save_text(self, content, name, kind):
        try:
            path = self._ask_save(name, kind)
            if not path:
                return None
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            if kind == "vmap":
                self._add_recent(path)
            return path
        except Exception as e:
            log(traceback.format_exc())
            return {"error": str(e)}

    def save_to_path(self, path, content):
        try:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(content)
            os.replace(tmp, path)
            self._add_recent(path)
            return True
        except Exception:
            log(traceback.format_exc())
            return False

    def open_doc(self):
        try:
            path = _first(self._dialog(_dialog_const("OPEN"), file_types=FILTERS["vmap"] + ("كل الملفات (*.*)",)))
            if not path:
                return None
            return self.open_path(path)
        except Exception as e:
            log(traceback.format_exc())
            return {"error": str(e)}

    def open_path(self, path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self._last_dir = os.path.dirname(path)
            self._add_recent(path)
            return {"path": path, "content": content}
        except Exception as e:
            return {"error": str(e)}

    def recent_files(self):
        out = []
        for p in self._read_recent():
            if os.path.isfile(p):
                out.append({"path": p, "name": os.path.splitext(os.path.basename(p))[0],
                            "folder": os.path.dirname(p),
                            "time": time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))})
        return out

    def save_image(self, data_url, name, kind):
        try:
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
        except Exception as e:
            log(traceback.format_exc())
            return {"error": str(e)}

    def show_in_folder(self, path):
        try:
            if path and os.path.exists(path):
                subprocess.Popen(f'explorer /select,"{os.path.normpath(path)}"')
            else:
                os.startfile(os.path.dirname(path) if path else maps_dir())
            return True
        except Exception as e:
            log(repr(e))
            return False

    def open_maps_folder(self):
        try:
            os.startfile(maps_dir())
            return True
        except Exception as e:
            log(repr(e))
            return False

    def open_file(self, path):
        try:
            os.startfile(path)
            return True
        except Exception:
            return False

    def pick_images(self, multiple=True):
        try:
            res = self._dialog(_dialog_const("OPEN"), allow_multiple=bool(multiple), file_types=IMAGE_TYPES)
        except Exception:
            return []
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
            self._window.set_title(title)
        except Exception:
            pass

    def open_url(self, url):
        if url and url.startswith(("http://", "https://", "mailto:")):
            webbrowser.open(url)



def free_port():
    """منفذ محلي فارغ لهذا البرنامج وحده — حتى لا يعرض برنامج آخر مفتوح واجهته داخل نافذتنا."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port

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
    api._window = window
    try:
        webview.settings["ALLOW_DOWNLOADS"] = True  # احتياط: إن تعذّر الاتصال تُحفظ الملفات في مجلد التنزيلات
    except Exception:
        pass
    webview.start(gui="edgechromium", private_mode=False, http_port=free_port(), storage_path=os.path.join(data_dir(), "webview"))


if __name__ == "__main__":
    main()
