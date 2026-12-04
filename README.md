# AdBridge 广告数据桥

本地只读 Power BI 数据导出、校验和 AI 数据包生成工具。适配 17 张广告业务及核查表，不登录 Microsoft、不读取公司数据库凭据、不自动上传。

## 使用

1. 安装 DAX Studio（建议 3.3 或更新版本），打开并刷新 AI 广告分析数据中心 PBIX/PBIP。
2. 在 Windows 上运行 AdBridge。通过 Power BI 外部工具启动时自动接收 server/database；独立启动可输入已打开的文件名（如 `AI广告分析数据中心.pbix`），DAX Studio 负责匹配本地模型。
3. 在设置中检查 dscmd.exe 路径；选择全部、店铺或产品范围、CSV/Parquet、保存目录；先检查模型或直接导出。
4. 只在公司授权的范围内上传生成的 ZIP。它包含 17 张表、manifest、质量报告和数据说明。

## 本地开发

Windows x64 / Python 3.11:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe app.py
```

构建：

```powershell
.venv\Scripts\python.exe -c "from PIL import Image; Image.open('icon.png').save('icon.ico', sizes=[(16,16),(32,32),(48,48),(128,128),(256,256)])"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name AdBridge --icon icon.ico --add-data "icon.png;." app.py
```

## 下载与更新

从 [Releases](https://github.com/wangff-0316/AdBridge/releases/latest) 下载正式安装版 EXE 或便携 ZIP。旧版本需手动覆盖安装一次；之后在更新中心检查正式版本、下载、校验 SHA-256、确认覆盖安装。设置与历史记录仍保留在原本地目录。便携版请手动替换整个目录。安装程序未签名，需遵循公司政策。

## 发布流程

在 `version.py` 提升版本号、更新 `RELEASE_NOTES.md` 后提交 main。Windows CI 先执行单元测试与界面启动检查，再生成安装包、便携包、SHA-256 文件。只有构建通过才自动创建对应 GitHub Release；已发布版本不覆盖。更新中心仅访问公开 GitHub，不传输业务数据。校验和可验证文件完整性，不替代代码签名。

## 设计与数据安全

- DSCMD 使用官方 `export csv` 命令和明确的 17 张表白名单，拒绝远程连接，所有中间文件本地临时存放。
- 原始数据包先做内部一致性校验，再筛选；产品范围保留相关 Campaign 的完整活动指标，不能归为该产品销售。AI广告投放范围保留原始负责范围统计，覆盖核查按子集重算。
- Parquet 采用字符串列以保存原始标识符及数值精度，AI 计算需转换类型；默认 CSV。
- 历史记录存于 `%LOCALAPPDATA%\AdBridge`，移除记录不会删除实际数据包。
- 不提交真实数据、PBIX、连接凭据、导出包。源码测试仅用合成数据。
- 检查模型会读取17张表，因此并非轻量连接探测；实际导出会再次查询。导出时不要刷新或切换模型。
- 只读导出，不执行 Power BI 刷新、写回或广告操作。源数据库完整性不能由本工具证明。

## 验收边界

既有核心已完成全量实机导出验收；新版界面、覆盖安装、更新下载及 Power BI 实际连接仍需在 Windows 上验证。源代码不包含任何真实业务数据。

官方文档：[Power BI 外部工具](https://learn.microsoft.com/zh-cn/power-bi/transform-model/desktop-external-tools-register) · [DSCMD Export CSV](https://daxstudio.org/docs/features/command-line/commands/export-csv-command/)
