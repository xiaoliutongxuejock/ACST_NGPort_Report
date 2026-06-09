# -*- coding: utf-8 -*-
import os
import sys
import logging
from datetime import datetime

# ---------- PyInstaller 打包后 clidriver DLL 目录注册 ----------
# ibm_db 依赖 IBM DB2 CLI Driver（clidriver/bin 下的 DLL 及 cfg/、msg/ 等）。
# 源码运行时由 .pth 文件自动调用 _ibm_db_register_dll 注册 DLL 目录。
# PyInstaller 不处理 .pth 文件，因此需要手动注册。
#
# 核心问题与解决方案：
#   os.add_dll_directory() 会调用 SetDefaultDllDirectories，开启 Windows
#   "安全 DLL 搜索模式"——此模式下 PATH 环境变量不再被搜索，仅搜索
#   通过 AddDllDirectory 注册的目录 + 系统目录 + 应用程序目录。
#   但这会导致 db2app64.dll 内部的依赖加载（GSKit 等）失败，
#   因为 ibm_db 内部使用原生 LoadLibrary，可能不受此搜索策略约束。
#
# 方案：优先使用 IBM_DB_HOME 环境变量 + PATH，避免 os.add_dll_directory()
# 触发安全搜索模式。ibm_db C 扩展原生支持 IBM_DB_HOME 环境变量来定位
# clidriver 根目录（包含 bin/、cfg/、msg/ 等子目录）。
# def _register_clidriver():
#     if sys.platform != "win32":
#         return

#     clidriver_root = None   # clidriver 根目录（含 cfg/ msg/ 等）
#     bin_dir = None          # clidriver/bin 目录（含所有 DLL）

#     # 1. PyInstaller 打包后的路径（最高优先级）
#     if getattr(sys, "frozen", False):
#         clidriver_root = os.path.join(sys._MEIPASS, "clidriver")
#         bin_dir = os.path.join(clidriver_root, "bin")
#         if not os.path.isdir(bin_dir):
#             bin_dir = clidriver_root
#     # 2. IBM_DB_HOME 环境变量（用户手动指定）
#     elif os.environ.get("IBM_DB_HOME"):
#         clidriver_root = os.environ["IBM_DB_HOME"].strip('"')
#         bin_dir = os.path.join(clidriver_root, "bin")
#     # 3. 系统 site-packages（源码运行时 .pth 文件已注册，此处做兜底）
#     else:
#         try:
#             import sysconfig
#             clidriver_root = os.path.join(
#                 sysconfig.get_path("purelib"), "clidriver"
#             )
#             bin_dir = os.path.join(clidriver_root, "bin")
#         except Exception:
#             pass

#     if not (bin_dir and os.path.isdir(bin_dir)):
#         return

#     frozen = getattr(sys, "frozen", False)
#     _debug = frozen  # 打包后打印诊断信息

#     # ① 设置 IBM_DB_HOME —— ibm_db C 扩展优先使用此环境变量定位 clidriver
#     os.environ["IBM_DB_HOME"] = clidriver_root
#     if _debug:
#         print(f"[DEBUG] frozen={frozen}, _MEIPASS={getattr(sys, '_MEIPASS', 'N/A')}")
#         print(f"[DEBUG] IBM_DB_HOME={clidriver_root}")
#         print(f"[DEBUG] bin_dir={bin_dir}")
#         print(f"[DEBUG] db2app64.dll exists: {os.path.isfile(os.path.join(bin_dir, 'db2app64.dll'))}")
#         print(f"[DEBUG] db2cli64.dll exists: {os.path.isfile(os.path.join(bin_dir, 'db2cli64.dll'))}")
#         print(f"[DEBUG] cfg/ exists: {os.path.isdir(os.path.join(clidriver_root, 'cfg'))}")
#         print(f"[DEBUG] msg/ exists: {os.path.isdir(os.path.join(clidriver_root, 'msg'))}")

#     # ② 收集 bin_dir 及其所有子目录（icc64/、amd64.VC14.CRT/ 等），
#     #    全部加入 PATH，确保 db2app64.dll 的传递依赖也能被原生 LoadLibrary 找到。
#     dll_dirs = [bin_dir]
#     for root, dirs, _ in os.walk(bin_dir):
#         for d in dirs:
#             dll_dirs.append(os.path.join(root, d))
#     os.environ["PATH"] = os.pathsep.join(dll_dirs) + os.pathsep + os.environ.get("PATH", "")

#     # ③ 将子目录下的 VC 运行时 DLL 复制/平铺到 bin_dir，
#     #    解决 exe 临时目录下 SxS 清单激活失败的问题。
#     #    db2app64.dll 加载时需要 msvcp140.dll、vcruntime140.dll 等，
#     #    正常安装通过 SxS manifest 在 amd64.VC14.CRT/ 子目录查找。
#     #    PyInstaller 的临时目录不支持 SxS 激活，直接平铺 DLL 解决。
#     if frozen:
#         import shutil as _shutil
#         for _sub in ["amd64.VC14.CRT", "amd64.VC12.CRT"]:
#             _sub_path = os.path.join(bin_dir, _sub)
#             if os.path.isdir(_sub_path):
#                 for _f in os.listdir(_sub_path):
#                     if _f.endswith(".dll"):
#                         _src = os.path.join(_sub_path, _f)
#                         _dst = os.path.join(bin_dir, _f)
#                         if not os.path.exists(_dst):
#                             try:
#                                 _shutil.copy2(_src, _dst)
#                             except Exception:
#                                 pass

#     if _debug:
#         print(f"[DEBUG] DLL search dirs ({len(dll_dirs)}):")
#         for d in sorted(dll_dirs):
#             print(f"  {d}")
#         print(f"[DEBUG] DLLs in bin_dir:")
#         for f in sorted(os.listdir(bin_dir)):
#             if f.endswith('.dll'):
#                 print(f"  {f}")

#     # ③ 仅在源码运行时导入 _ibm_db_register_dll（它内部调用
#     #    os.add_dll_directory()，会触发安全 DLL 搜索模式，在 EXE 中反而有害）
#     if not frozen:
#         try:
#             import _ibm_db_register_dll
#         except Exception:
#             pass

# _register_clidriver()
# -------------------------------------------------------------------

import ibm_db
import pandas as pd
import requests

# -------------------------- 配置区（请改成你自己的）-------------------------
DB2_DSN = (
    "DATABASE=FP2AHIS;"
    "HOSTNAME=10.6.151.83;"
    "PORT=50101;"
    "PROTOCOL=TCPIP;"
    "UID=fp2ahisa1;"
    "PWD=f2ahis810;"
    "AUTHENTICATION=SERVER;"
)
DB2_USER = "fp2ahisa1"
DB2_PWD = "f2ahis810"
OUTPUT_DIR = r"D:\Daily_Reports"  # 报表存放目录
WEBHOOK_KEY = "380502b1-4e84-4324-b7d1-ef799f71c2a7"  # 企业微信群机器人Webhook的key
# ---------------------------------------------------------------------------

# 日期格式：YYYYMMDD
DATE_STR = datetime.now().strftime("%Y%m%d")
EXCEL_NAME = f"{DATE_STR}_NGPORT.xlsx"
EXCEL_PATH = os.path.join(OUTPUT_DIR, EXCEL_NAME)
LOG_PATH = os.path.join(OUTPUT_DIR, f"Export_Log_{DATE_STR}.log")

# 确保输出目录存在（日志文件需要目录已存在）
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 日志初始化
logging.basicConfig(
    filename=LOG_PATH,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)
logger = logging.getLogger()

def cleanup_old_files(keep_days=15):
    """清理OUTPUT_DIR下超过keep_days天的旧文件"""
    if not os.path.exists(OUTPUT_DIR):
        return
    now = datetime.now()
    for filename in os.listdir(OUTPUT_DIR):
        file_path = os.path.join(OUTPUT_DIR, filename)
        if not os.path.isfile(file_path):
            continue
        file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
        if (now - file_mtime).days > keep_days:
            try:
                os.remove(file_path)
                logger.info(f"已清理旧文件：{file_path}")
            except Exception as e:
                logger.warning(f"清理文件失败 {file_path}：{e}")

def export_db2_to_excel():
    """连接DB2，执行SQL，导出为带日期的xlsx"""
    conn = None
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        cleanup_old_files()
        logger.info("开始连接DB2数据库...")
        conn = ibm_db.connect(DB2_DSN, DB2_USER, DB2_PWD)
        if not conn:
            raise Exception("DB2连接失败")
        logger.info("DB2连接成功")

        # 你的日报SQL（自动取昨天整天数据）
        sql = """
        SELECT CRR_ID,
               LEFT(T_STAMP, 18) AS T_DATE,
               PRODUCT_ID,
               NX_ROUTE_ID,
               COUNT(*) AS RECORD_COUNT
        FROM HIS.HASHTHS_D
        WHERE CLM_CATE LIKE 'LFNG'
          AND T_STAMP >= CURRENT_DATE - 1 DAY
          AND T_STAMP < CURRENT_DATE
        GROUP BY CRR_ID, LEFT(T_STAMP, 18), PRODUCT_ID, NX_ROUTE_ID
        """
        stmt = ibm_db.exec_immediate(conn, sql)
        results = []
        row = ibm_db.fetch_assoc(stmt)
        while row:
            results.append(row)
            row = ibm_db.fetch_assoc(stmt)

        df = pd.DataFrame(results)
        df.to_excel(EXCEL_PATH, index=False, engine="openpyxl")

        # 自动调整列宽
        from openpyxl import load_workbook
        from openpyxl.utils import get_column_letter

        wb = load_workbook(EXCEL_PATH)
        ws = wb.active

        for col_idx, col_cells in enumerate(ws.columns, start=1):
            # 计算该列的最大字符宽度
            max_width = 0
            col_letter = get_column_letter(col_idx)
            for cell in col_cells:
                if cell.value:
                    # 中文字符算2个宽度，其他算1个
                    cell_width = sum(2 if ord(c) > 127 else 1 for c in str(cell.value))
                    max_width = max(max_width, cell_width)
            # 设置列宽，加一点余量，最小8，最大60
            adjusted_width = min(max(max_width + 2, 8), 60)
            ws.column_dimensions[col_letter].width = adjusted_width

        wb.save(EXCEL_PATH)
        logger.info(f"Excel生成成功：{EXCEL_PATH}")
        return EXCEL_PATH

    except Exception as e:
        logger.error(f"导出失败：{str(e)}")
        raise
    finally:
        if conn:
            ibm_db.close(conn)

def send_file_to_wecom(file_path):
    """通过企业微信群机器人发送文件"""
    try:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在：{file_path}")

        # 1. 上传文件获取 media_id
        upload_url = (
            f"https://qyapi.weixin.qq.com/cgi-bin/webhook/upload_media"
            f"?key={WEBHOOK_KEY}&type=file"
        )
        with open(file_path, "rb") as f:
            up_resp = requests.post(upload_url, files={"media": f}, timeout=30)
        up_json = up_resp.json()
        if up_json.get("errcode") != 0:
            raise Exception(f"上传失败：{up_json}")
        media_id = up_json.get("media_id")
        logger.info(f"文件上传成功，media_id={media_id}")

        # 2. 发送文件消息
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={WEBHOOK_KEY}"
        payload = {
            "msgtype": "file",
            "file": {"media_id": media_id}
        }
        send_resp = requests.post(send_url, json=payload, timeout=30)
        send_json = send_resp.json()
        if send_json.get("errcode") != 0:
            raise Exception(f"发送失败：{send_json}")
        logger.info("企业微信发送成功")
        return True

    except Exception as e:
        logger.error(f"企业微信发送失败：{str(e)}")
        raise

if __name__ == "__main__":
    try:
        # 1. 导出Excel
        file_path = export_db2_to_excel()
        # 2. 推送到企业微信
        send_file_to_wecom(file_path)
        print("[OK] 导出+推送全部成功")
    except Exception as e:
        print(f"[FAIL] {e}")