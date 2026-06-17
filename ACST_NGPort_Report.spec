# -*- mode: python ; coding: utf-8 -*-
import os
# 系统 DB2 客户端会在运行时自动检测（通过注册表和默认路径）
# 无需捆绑 clidriver，避免 DLL 版本冲突
a = Analysis(
    ['ACST_NGPort_Report.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['ibm_db_dbi', 'ibm_db_ctx'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# 移除 PyInstaller 自动收集的 DB2 DLL（可能来自 clidriver 或系统 SQLLIB），
# 让运行时通过系统 DB2 客户端的 bin 目录加载，避免 DLL 与其支撑文件分离
a.binaries = [
    (name, path, typecode)
    for (name, path, typecode) in a.binaries
    if 'sqllib' not in path.lower() and 'clidriver' not in path.lower()
]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ACST_NGPort_Report',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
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
    name='ACST_NGPort_Report',
)
