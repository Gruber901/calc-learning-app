# PyInstaller build recipe. Run through build.ps1, which prerenders the lesson math into
# build/math_cache first. Produces dist/CalcLearningApp/CalcLearningApp.exe (a folder
# build: starts faster than a single-file exe, which matters with matplotlib).

datas = [
    ("app/content", "app/content"),          # topic cards
    ("app/lessons", "app/lessons"),          # lessons + outline
    ("assets/fonts", "assets/fonts"),
    ("assets/icon.ico", "assets"),
    ("assets/icon.png", "assets"),
    ("assets/thumbnails", "assets/thumbnails"),   # hand-made Graphs gallery thumbnails
    ("build/math_cache", "math_cache"),      # prerendered lesson math (see build.ps1)
]

a = Analysis(
    ["main.py"],
    pathex=["."],
    datas=datas,
    hiddenimports=[
        "mpl_toolkits.mplot3d",              # loaded by name for projection="3d"
        "matplotlib.backends.backend_qtagg",
    ],
    excludes=["tkinter", "PyQt5", "PyQt6", "IPython", "pytest", "tools", "tests"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CalcLearningApp",
    icon="assets/icon.ico",
    console=False,                           # no black console window behind the app
    upx=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    upx=False,
    name="CalcLearningApp",
)
