# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['F:\\jobs automation\\desktop\\dashboard.py'],
    pathex=['F:\\jobs automation\\database', 'F:\\jobs automation\\shared', 'F:\\jobs automation\\engine', 'F:\\jobs automation\\desktop', 'F:\\jobs automation'],
    binaries=[],
    datas=[],
    hiddenimports=['engine.ats.workday', 'engine.ats.greenhouse', 'engine.ats.lever', 'engine.ats.oracle', 'engine.ats.successfactors', 'engine.ats.icims', 'engine.ats.smartrecruiters', 'engine.ats.taleo', 'engine.ats.ashby', 'engine.ats.jobvite', 'engine.ats.bamboohr', 'engine.ats.recruitee', 'engine.ats.generic'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='dashboard',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='dashboard',
)
