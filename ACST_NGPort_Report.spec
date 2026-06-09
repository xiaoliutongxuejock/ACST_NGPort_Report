# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置 for ACST_NGPort_Report

关键：ibm_db 依赖 IBM CLI Driver (clidriver) 的原生 DLL，
必须将 clidriver 目录打包进 EXE 并注册 hidden import。
"""

import os
import sysconfig

# 动态获取 clidriver 路径，避免硬编码
_clidriver_src = os.path.join(
    sysconfig.get_path("purelib"), "clidriver"
)

a = Analysis(
    ['ACST_NGPort_Report.py'],
    pathex=[],
    binaries=[],
    datas=[
        # 将整个 clidriver 目录打包进去（含 bin/ cfg/ msg/ 等）
        (_clidriver_src, 'clidriver'),
    ],
    hiddenimports=[
        'ibm_db',
        '_ibm_db_register_dll',
    ],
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
    a.binaries,
    a.datas,
    [],
    name='ACST_NGPort_Report',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,           # 临时开启控制台用于调试 DLL 加载问题
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
