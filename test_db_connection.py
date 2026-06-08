# -*- coding: utf-8 -*-
"""DB2 数据库连接测试脚本"""
import ibm_db

# -------------------------- 配置区（改成你自己的）-------------------------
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
# ---------------------------------------------------------------------------

print("=" * 50)
print("🔌 正在测试 DB2 数据库连接...")
print(f"   HOST: DB2_DSN 中的 HOSTNAME")
print(f"   DATABASE: FP2AHIS")
print(f"   PORT: 50101")
print("=" * 50)

conn = None
try:
    conn = ibm_db.connect(DB2_DSN, DB2_USER, DB2_PWD)
    if not conn:
        print("❌ 连接失败：ibm_db.connect 返回了空值")
        exit(1)

    print("✅ DB2 数据库连接成功！")

    # 顺手查个版本号确认能正常执行SQL
    stmt = ibm_db.exec_immediate(conn, "SELECT CURRENT_TIMESTAMP FROM SYSIBM.SYSDUMMY1")
    row = ibm_db.fetch_assoc(stmt)
    if row:
        print(f"📅 服务器当前时间：{list(row.values())[0]}")

    print("\n🎉 连接测试全部通过！")

except Exception as e:
    print(f"❌ 连接失败：{e}")
    exit(1)

finally:
    if conn:
        ibm_db.close(conn)
        print("🔒 连接已关闭")
