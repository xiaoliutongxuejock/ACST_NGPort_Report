# -*- coding: utf-8 -*-
import os
import sys
import logging  # 提前 import，方便调试

if hasattr(sys, "_MEIPASS"):
    # ========== DB2 驱动初始化（打包后环境）==========
    # 优先使用系统已安装的 DB2 客户端（通过注册表 / 默认路径检测），
    # 找不到再用捆绑的 clidriver

    _sys_db2_path = None

    # 1) 尝试从注册表读取系统 DB2 安装路径
    try:
        import winreg
        for _reg_path in [
            r"SOFTWARE\IBM\DB2\GLOBAL_PROFILE",
            r"SOFTWARE\IBM\DB2",
        ]:
            try:
                _key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _reg_path)
                try:
                    _db2path, _ = winreg.QueryValueEx(_key, "DB2PATH")
                except Exception:
                    _db2path, _ = winreg.QueryValueEx(_key, "DB2 Path Name")
                winreg.CloseKey(_key)
                if _db2path and os.path.isdir(_db2path):
                    _sys_db2_path = _db2path
                    break
            except Exception:
                pass
    except Exception:
        pass

    # 2) 检查常见系统 DB2 安装路径
    if not _sys_db2_path:
        for _candidate in [
            r"C:\Program Files\IBM\SQLLIB",
            r"C:\Program Files (x86)\IBM\SQLLIB",
        ]:
            if os.path.isdir(os.path.join(_candidate, "bin")):
                _sys_db2_path = _candidate
                break

    if _sys_db2_path:
        # ---- 使用系统 DB2 客户端 ----
        _db2_bin = os.path.join(_sys_db2_path, "bin")
        os.environ["PATH"] = _db2_bin + os.pathsep + os.environ["PATH"]
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(_db2_bin)
            except Exception:
                pass
    else:
        # ---- 使用捆绑的 clidriver（无系统 DB2 的机器）----
        _clidriver_root = os.path.join(sys._MEIPASS, "ibm_db", "clidriver")
        _clidriver_bin = os.path.join(_clidriver_root, "bin")

        # IBM_DB_HOME 告诉驱动去哪里找 cfg/msg/conv 等支撑文件
        os.environ["IBM_DB_HOME"] = _clidriver_root
        os.environ["DB2_HOME"] = _clidriver_root

        os.environ["PATH"] = _clidriver_bin + os.pathsep + os.environ["PATH"]
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(_clidriver_bin)
            except Exception:
                pass

    # 清理临时变量
    del _sys_db2_path

from datetime import datetime, timedelta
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
OUTPUT_DIR = r"Daily_Reports"  # 报表存放目录
WEBHOOK_KEY = "380502b1-4e84-4324-b7d1-ef799f71c2a7"  # 企业微信群机器人Webhook的key
#WEBHOOK_KEY = "10a8daa7-2b53-4a01-ba48-970576c744db"  # test
# ---------------------------------------------------------------------------

# 日期格式：YYYYMMDD
DATE_STR = (datetime.now()-timedelta(days=1)).strftime("%Y%m%d")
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
        #对CRR_ID进行去重计数
        sql_CRR_ID_count = """
        select
            count(distinct CRR_ID) as CRR_ID_COUNT
        from
            HIS.HASHTHS_D
        WHERE
            CLM_CATE LIKE 'LFNG'
            AND T_STAMP >= CURRENT_DATE - 1 DAY
            AND T_STAMP < CURRENT_DATE
        """
        # c（自动取昨天整天数据）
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
        # 执行CRR_ID计数SQL
        stmt_count = ibm_db.exec_immediate(conn, sql_CRR_ID_count)
        row_count = ibm_db.fetch_assoc(stmt_count)
        crr_id_count = row_count["CRR_ID_COUNT"] if row_count else 0
        logger.info(f"CRR_ID去重计数：{crr_id_count}")
        # 执行主SQL获取数据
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
        return EXCEL_PATH, crr_id_count

    except Exception as e:
        logger.error(f"导出失败：{str(e)}")
        raise
    finally:
        if conn:
            ibm_db.close(conn)

def send_text_to_wecom(content):
    """通过企业微信群机器人发送文本消息"""
    try:
        send_url = f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={WEBHOOK_KEY}"
        payload = {
            "msgtype": "text",
            "text": {"content": content}
        }
        send_resp = requests.post(send_url, json=payload, timeout=30)
        send_json = send_resp.json()
        if send_json.get("errcode") != 0:
            raise Exception(f"文本发送失败：{send_json}")
        logger.info("文本消息推送成功")
        return True
    except Exception as e:
        logger.error(f"文本消息推送失败：{str(e)}")
        raise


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
        # 1. 导出Excel（同时获取CRR_ID去重计数）
        file_path, crr_id_count = export_db2_to_excel()
        # 2. 推送文本消息（CRR_ID统计）
        report_date = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")
        text_content = f"NGPort统计：\n日期：{report_date}\nNG CST数量：{crr_id_count}"
        send_text_to_wecom(text_content)
        # 3. 推送Excel文件
        send_file_to_wecom(file_path)
        print("[OK] 导出+推送全部成功")
    except Exception as e:
        print(f"[FAIL] {e}")