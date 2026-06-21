# ACST_NGPort_Report

NGPort 日报自动导出与推送工具 —— 从 IBM DB2 数据库查询前一天的产线不良品（LFNG）数据，导出为 Excel 报表，并通过企业微信群机器人自动推送到指定群聊。

## 功能概览

- **DB2 数据查询**：连接 IBM DB2 数据库（`FP2AHIS`），查询 `HIS.HASHTHS_D` 表中前一天的不良品记录
- **Excel 报表生成**：将查询结果导出为 `.xlsx` 文件，自动按内容调整列宽（支持中文字符宽度适配）
- **企业微信推送**：通过群机器人 Webhook 上传并发送 Excel 文件到企业微信群
- **日志记录**：每次运行生成带日期的独立日志文件（`Export_Log_YYYYMMDD.log`）
- **自动清理**：默认保留最近 15 天的报表和日志，超期文件自动删除
- **可打包为 EXE**：支持通过 PyInstaller 打包为 Windows 可执行文件，方便部署到定时任务

## 目录结构

```
ACST_NGPort_Report/
├── ACST_NGPort_Report.py        # 主程序
├── ACST_NGPort_Report.spec      # PyInstaller 打包配置
├── requirements.txt             # Python 依赖
├── test_db_connection.py        # DB2 数据库连接测试脚本
├── test.py                      # 测试占位文件
├── build/                       # PyInstaller 构建中间文件
├── dist/                        # PyInstaller 打包输出目录
└── README.md                    # 本文件
```

## 环境要求

| 依赖 | 最低版本 |
|------|----------|
| Python | 3.8+ |
| ibm_db | 3.2.0+ |
| pandas | 1.5.0+ |
| openpyxl | 3.0.0+ |
| requests | 2.28.0+ |

> **注意**：`ibm_db` 需要本地安装 IBM DB2 客户端驱动（ODBC/CLI driver）。如果未安装，请参考 [IBM Db2 Python Driver 文档](https://github.com/ibmdb/python-ibmdb) 进行安装。

## 快速开始

### 1. 克隆并进入项目

```bash
cd ACST_NGPort_Report
```

### 2. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 3. 测试数据库连接

在运行主程序前，先确认 DB2 数据库可以正常连通：

```bash
python test_db_connection.py
```

如果看到 `🎉 连接测试全部通过！` 则表示连接正常。

### 4. 修改配置

编辑 `ACST_NGPort_Report.py` 顶部的配置区域，替换为你的实际信息：

```python
# -------------------------- 配置区（请改成你自己的）-------------------------
DB2_DSN = (
    "DATABASE=FP2AHIS;"          # 数据库名
    "HOSTNAME=10.6.151.83;"      # DB2 主机地址
    "PORT=50101;"                # 端口号
    "PROTOCOL=TCPIP;"
    "UID=fp2ahisa1;"             # 用户名
    "PWD=XXXXX;"             # 密码
    "AUTHENTICATION=SERVER;"
)
DB2_USER = "fp2ahisa1"
DB2_PWD = "f2ahis810"
OUTPUT_DIR = r"D:\Daily_Reports"                                  # 报表输出目录
WEBHOOK_KEY = "10a8daa7-2b53-4a01-ba48-970576c744db"             # 企业微信群机器人 Webhook Key
# ---------------------------------------------------------------------------
```

### 5. 运行

```bash
python ACST_NGPort_Report.py
```

运行成功后，会在 `OUTPUT_DIR` 下生成：
- `YYYYMMDD_NGPORT.xlsx` — 当日报表
- `Export_Log_YYYYMMDD.log` — 当日日志

同时 Excel 文件会被推送到企业微信群。

### 重要！！！若想打包部署到其他电脑上使用，请使用pyinstaller ACST_NGPort_Report.spec命令，被部署电脑上需安装DB2 CLI客户端


## 核心逻辑说明

### SQL 查询

```sql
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
```

- **数据源**：`HIS.HASHTHS_D` 表
- **筛选条件**：`CLM_CATE LIKE 'LFNG'`（不良品分类为 LFNG），时间范围为前一天全天
- **聚合维度**：按 `CRR_ID`、时间戳（精确到分钟）、`PRODUCT_ID`、`NX_ROUTE_ID` 分组统计记录数

### 输出列说明

| 列名 | 说明 |
|------|------|
| CRR_ID | 不良品记录 ID |
| T_DATE | 时间戳（精确到分钟，18位截取） |
| PRODUCT_ID | 产品 ID |
| NX_ROUTE_ID | 工艺路线 ID |
| RECORD_COUNT | 该组合下的记录数 |

### 自动清理策略

程序每次运行时，会扫描 `OUTPUT_DIR` 下所有文件，删除修改时间超过 **15 天** 的旧文件（可在 `cleanup_old_files(keep_days=15)` 调用处调整保留天数）。

## 打包为 Windows 可执行文件

 ibm_db 连接 DB2 数据库时，依赖 IBM 提供的 CLI 驱动 DLL（位于 clidriver/bin/ 目录下的 db2app64.dll、db2cli64.dll
  等）。源码运行时，这些 DLL 通过 .pth 文件自动注册到系统路径，所以 python ACST_NGPort_Report.py 正常。

  PyInstaller 打包成 EXE 后，两个环节断了：
  1. .pth 文件不生效 →os.add_dll_directory() 不会被调用，DLL 目录未注册
  2. clidriver 目录不会自动打包 →即使注册了也找不到 DLL 文件

  结果：ibm_db.connect() 找不到底层 DLL，返回 NULL without setting an exception。

  解决

  代码层面（ACST_NGPort_Report.py）—在 import ibm_db 之前，手动调用 os.add_dll_directory() 注册 clidriver/bin
  路径，兼容打包后和源码运行两种场景。

  打包层面（.spec 文件或命令行参数）—把 clidriver 目录作为数据文件打包进 EXE，并声明 ibm_db 和 _ibm_db_register_dll
  为隐藏导入。

  打包命令
```bash
  pyinstaller --onefile -w --clean --hidden-import ibm_db --hidden-import _ibm_db_register_dll --add-data "D:\Program Files\Python3.10\Lib\site-packages\clidriver;clidriver" ACST_NGPort_Report.py
```
项目已包含 PyInstaller 的 `.spec` 配置文件，可直接打包：



打包后的 exe 文件位于 `dist/` 目录下。

当前 `.spec` 配置为 **无控制台窗口** (`console=False`)，适合在后台或 Windows 计划任务中运行。

## 部署建议

### Windows 计划任务

1. 将打包好的 exe 或 Python 脚本放置在固定路径
2. 打开 **任务计划程序**（Task Scheduler）
3. 创建基本任务，设置触发器为每天上午某个时间（如 8:00）
4. 操作选择"启动程序"，指向 exe 或 `python.exe` + 脚本路径

### 日志监控

建议定期检查 `OUTPUT_DIR` 下的日志文件，关注 `ERROR` 级别的日志记录。日志文件名格式为 `Export_Log_YYYYMMDD.log`。

## 常见问题

### Q: 运行时报 `ibm_db` 找不到？

A: `ibm_db` 依赖 IBM DB2 CLI 驱动。Windows 下需要安装 [IBM Data Server Driver](https://www.ibm.com/support/pages/download-initial-version-115-clients-and-drivers)。确保驱动安装后 `db2cli` 命令可用。

### Q: 企业微信发送失败？

A: 常见原因：
- Webhook Key 已过期或错误 → 在企业微信群机器人设置中重新获取
- 机器人在群中被移除 → 重新添加机器人
- 网络无法访问 `qyapi.weixin.qq.com` → 检查防火墙/代理设置
- 文件过大（超过 20MB）→ 企业微信机器人有文件大小限制

### Q: Excel 列宽没有自适应？

A: 程序会遍历所有单元格内容，中文字符按 2 个宽度、ASCII 字符按 1 个宽度计算，取最大值后加 2 的余量，限制在 8~60 之间。如果特殊字符显示不全，可在代码中调整 `adjusted_width` 的计算逻辑。

## License

Internal Use Only
