# PyInstaller specification: builds the folder dist/GumRush.
a = Analysis(
    ["pac-man.py"],
    datas=[("assets", "assets")],
    hiddenimports=["mazegenerator"],
    # pygame works without pkg_resources, which crashes some builds.
    excludes=["pytest", "mypy", "flake8", "pkg_resources"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, name="GumRush", console=True,
          exclude_binaries=True)
coll = COLLECT(exe, a.binaries, a.datas, name="GumRush")
