# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for the Windows build.

Produces dist/watchdeck/ (one-folder), with the built SPA inside it. User data
lives outside this folder, so reinstalling/updating cannot lose settings.
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(SPECPATH).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND_DIST = ROOT / "frontend" / "dist"
ICON = Path(SPECPATH) / "watchdeck.ico"


def unique(items):
    return list(dict.fromkeys(items))


datas = [(str(FRONTEND_DIST), "frontend/dist")]
binaries = []
hiddenimports = [
    "app",
    "app.main",
    "app.config",
    "uvicorn",
    "uvicorn.config",
    "uvicorn.server",
    "uvicorn.protocols.http.h11_impl",
    "uvicorn.protocols.http.httptools_impl",
    "uvicorn.protocols.websockets.websockets_impl",
    "PIL.Image",
    "PIL.ImageDraw",
]
hiddenimports += collect_submodules("app")
hiddenimports += collect_submodules("pystray")
hiddenimports += collect_submodules("anyio")

# Packages with data files or dynamically selected submodules.
for package in ("simplejustwatchapi", "httpx2", "httpcore2"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(package)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    [str(BACKEND / "windows_main.py")],
    pathex=[str(BACKEND)],
    binaries=unique(binaries),
    datas=unique(datas),
    hiddenimports=unique(hiddenimports),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["pytest", "tkinter", "uvloop"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="watchdeck",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON.is_file() else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="watchdeck",
)
