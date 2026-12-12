# PyInstaller onedir: application modules bundled in PYZ and UI assets stored as a
# compressed resource archive under the hidden _internal directory.
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

_spec = Path(SPECPATH).resolve()
_search = [_spec, *_spec.parents, Path(__file__).resolve(), *Path(__file__).resolve().parents]
ROOT = next((p for p in _search if (p / "desktop" / "main.py").is_file() and (p / "database" / "schema.sql").is_file()), None)
if ROOT is None:
    raise SystemExit("Could not locate project root for PyInstaller spec")
MAIN = ROOT / "desktop" / "main.py"
datas = [
    (str(ROOT / "database" / "schema.sql"), "database"),
    (str(ROOT / "frontend_bundle.zip"), "resources"),
]
binaries = []
hiddenimports = []
for package in ("fastapi", "starlette", "uvicorn", "httpx", "webview", "clr_loader"):
    try:
        hiddenimports += collect_submodules(package)
    except Exception:
        pass
for package in ("webview", "clr_loader"):
    try:
        pkg_datas, pkg_bins, pkg_hidden = collect_all(package)
        datas += pkg_datas
        binaries += pkg_bins
        hiddenimports += pkg_hidden
    except Exception:
        pass
hiddenimports += ["clr", "pythonnet", "pythoncom", "pywintypes", "win32com", "win32com.client", "win32timezone", "uvicorn.logging"]

analysis = Analysis(
    [str(MAIN)],
    pathex=[str(ROOT), str(ROOT / "desktop")],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=["tkinter", "pytest", "IPython", "jupyter"],
    noarchive=False,
    optimize=2,
)
pyz = PYZ(analysis.pure)
exe = EXE(
    pyz, analysis.scripts, [], exclude_binaries=True,
    name="BaghdadiMobileERP",
    icon=str(ROOT / "assets" / "icons" / "baghdadi.ico"),
    version=str(ROOT / "desktop" / "version_info.txt"),
    debug=False, bootloader_ignore_signals=False,
    strip=False, upx=False, console=False,
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe, analysis.binaries, analysis.datas,
    strip=False, upx=False,
    name="BaghdadiMobileERP",
)
