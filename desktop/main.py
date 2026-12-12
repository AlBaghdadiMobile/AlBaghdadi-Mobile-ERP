from __future__ import annotations
import logging, os, socket, sys, threading, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
DESKTOP_DIR = Path(__file__).resolve().parent
for import_path in (ROOT, DESKTOP_DIR):
    if str(import_path) not in sys.path:
        sys.path.insert(0, str(import_path))
import uvicorn
from backend.api import application
from backend.paths import data_root
from app_paths import log_root
from window_host import run_native_window

TITLE = "معرض البغدادي — نظام إدارة الهواتف والمبيعات"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def ready(url: str, timeout: float = 25) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                return response.status == 200
        except Exception:
            time.sleep(.2)
    return False


def single_instance():
    if os.name != "nt":
        return None
    import ctypes
    kernel = ctypes.windll.kernel32
    handle = kernel.CreateMutexW(None, False, "Local\\AlBaghdadiMobileERP")
    if not handle:
        raise RuntimeError("تعذر إنشاء قفل تشغيل البرنامج.")
    if kernel.GetLastError() == 183:
        kernel.CloseHandle(handle)
        raise RuntimeError("برنامج معرض البغدادي يعمل بالفعل.")
    return handle


def configure_logging():
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        handler = logging.FileHandler(log_root() / "desktop.log", encoding="utf-8")
        handler.setFormatter(formatter)
        root.addHandler(handler)
    except OSError:
        pass


def main() -> int:
    configure_logging()
    mutex = None
    server = None
    thread = None
    try:
        mutex = single_instance()
        smoke_test = os.environ.get("BAGHDADI_DESKTOP_SMOKE_TEST") == "1"
        port = int(os.environ.get("BAGHDADI_SMOKE_PORT", "18080")) if smoke_test else free_port()
        config = uvicorn.Config(application, host="127.0.0.1", port=port, log_level="warning", access_log=False, log_config=None)
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, name="BaghdadiLocalServer", daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{port}"
        if not ready(base + "/api/health"):
            raise RuntimeError("تعذر بدء قاعدة البيانات والخدمات المحلية. راجع ملف السجل داخل مجلد بيانات البرنامج.")
        if smoke_test:
            for path in ("/", "/assets/styles.css", "/assets/app.js", "/icons/icon-192.png", "/manifest.webmanifest"):
                with urllib.request.urlopen(base + path, timeout=5) as response:
                    if response.status != 200:
                        raise RuntimeError("فشل اختبار مورد الواجهة: " + path)
            logging.info("Frozen desktop smoke test passed: API and frontend resources returned HTTP 200.")
            return 0
        if os.name == "nt":
            profile = data_root() / "webview-profile"
            run_native_window(base, title=TITLE, storage_path=profile)
        else:
            import webbrowser
            print(f"واجهة التطوير المحلية: {base}")
            webbrowser.open(base)
            while thread.is_alive():
                time.sleep(.5)
        return 0
    except Exception as exc:
        logging.exception("Desktop startup failed")
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, str(exc), "معرض البغدادي", 0x10)
            except Exception:
                pass
        else:
            print(str(exc), file=sys.stderr)
        return 1
    finally:
        if server:
            server.should_exit = True
            if thread:
                thread.join(timeout=5)
        if mutex and os.name == "nt":
            try:
                import ctypes
                ctypes.windll.kernel32.CloseHandle(mutex)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
