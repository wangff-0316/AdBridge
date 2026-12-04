<div align="center">
  <img src="icon.png" width="104" alt="AdBridge 图标">

  <h1>AdBridge · 广告数据桥</h1>

  <p><strong>从 Power BI 到 AI，让广告数据交付更简单。</strong></p>
  <p>一款本地优先的 Windows 桌面工具，专为广告数据导出、质量校验与 AI 深度分析而设计。</p>

  <p>
    <a href="https://github.com/wangff-0316/AdBridge/releases/latest"><img alt="最新版本" src="https://img.shields.io/github/v/release/wangff-0316/AdBridge?style=flat-square&amp;color=A4472E"></a>
    <a href="https://github.com/wangff-0316/AdBridge/actions/workflows/windows.yml"><img alt="构建状态" src="https://github.com/wangff-0316/AdBridge/actions/workflows/windows.yml/badge.svg"></a>
    <img alt="Windows x64" src="https://img.shields.io/badge/Windows-x64-615D53?style=flat-square">
    <img alt="Local First" src="https://img.shields.io/badge/Local-First-386343?style=flat-square">
  </p>

  <p><a href="https://github.com/wangff-0316/AdBridge/releases/latest/download/AdBridge-Setup-x64.exe"><strong>下载安装版</strong></a> · <a href="https://github.com/wangff-0316/AdBridge/releases/latest/download/AdBridge-Portable-x64.zip">下载便携版</a> · <a href="https://github.com/wangff-0316/AdBridge/releases">版本记录</a></p>
</div>

---

## 为什么开发 AdBridge？

在日常广告分析中，Power BI 负责连接数据源、整理模型和呈现指标。但当需要借助 AI 深入分析具体 Campaign、Targeting 或 Search Term 时，反复导出报表、检查字段和整理文件，往往比分析本身更繁琐。

AdBridge 试图解决这个小而真实的问题：**每周导出一次完整数据，之后按需分析不同店铺、单品或类目。**

它不是广告管理系统，也不替代 Power BI 或 AI 分析工具。它只负责中间的数据交付工作，将已经加载到 Power BI 的广告数据整理成结构清晰、可校验、便于分析的数据包。

## 工作方式

~~~mermaid
flowchart LR
    A["业务数据源"] --> B["Power BI Desktop"]
    B --> C["AdBridge"]
    C --> D["标准化 ZIP"]
    D --> E["AI 广告分析"]
    style C fill:#F3E0D6,stroke:#A4472E,color:#252420
~~~

打开并刷新 Power BI 后，通过 AdBridge 读取本地数据模型，完成校验与打包，再由使用者自行将数据交给获准使用的分析工具。整个导出过程无需登录 Microsoft 账号。

## 核心功能

| 功能 | 说明 |
| --- | --- |
| Power BI 集成 | 从「外部工具」菜单启动，自动接收当前本地模型连接参数；也支持独立启动。 |
| 一键导出 | 批量读取约定的 17 张业务及核查表，支持 CSV 和 Parquet。 |
| 范围筛选 | 默认导出全部负责产品，也可按店铺、类目、管理分组或单个 ASIN 精确匹配。 |
| 质量校验 | 检查主键、关联关系、完整周次及数据覆盖情况，校验不通过时停止打包。 |
| AI 数据包 | 自动生成 manifest、质量报告、口径说明和文件哈希，按实际数据周次命名 ZIP。 |
| 历史记录 | 查看导出时间、周次、产品数及文件路径，快速打开保存目录。 |
| 界面与外观 | Paper & Clay 暖纸色与陶土色设计，支持浅色、深色及跟随系统。 |
| 应用内更新 | 检查 GitHub Releases、查看更新说明、下载安装包，进行 SHA-256 校验后确认覆盖安装。 |

## 下载与安装

| 版本 | 适用场景 |
| --- | --- |
| [AdBridge-Setup-x64.exe](https://github.com/wangff-0316/AdBridge/releases/latest/download/AdBridge-Setup-x64.exe) | 推荐。安装并注册 Power BI 外部工具，需要管理员权限。 |
| [AdBridge-Portable-x64.zip](https://github.com/wangff-0316/AdBridge/releases/latest/download/AdBridge-Portable-x64.zip) | 免安装。完整解压后运行 AdBridge.exe，保留同目录依赖文件。 |
| [SHA-256 校验文件](https://github.com/wangff-0316/AdBridge/releases/latest/download/AdBridge-Setup-x64.exe.sha256) | 用于核对安装包完整性。 |

**运行条件**

- Windows 64 位、Power BI Desktop，以及已打开并刷新完成的兼容数据模型。
- [DAX Studio](https://daxstudio.org/)（建议 3.3 或更新版本），含命令行工具 DSCMD。
- 当前模型须符合 AdBridge 约定的广告数据表及字段结构。本工具不是通用 Power BI 全表导出器，也不附带业务数据库或 PBIX 数据中心。

> 安装程序尚未进行数字签名。请遵循所在组织的软件安装与数据安全规定；SHA-256 校验不能替代代码签名。

## 快速开始

1. 打开 Power BI Desktop 中的广告分析数据中心，刷新数据。
2. 通过 **外部工具 → AdBridge** 启动软件，或独立运行并填写已打开的 PBIX/PBIP 文件名。
3. 如未识别 DSCMD，在「设置」中定位 DAX Studio 的命令行程序。
4. 首页保留默认的「全部负责产品」，选择保存位置与 CSV 格式，点击「一键导出 AI 数据包」。
5. 导出完成后，在授权范围内将 ZIP 交给 AI，按需指定店铺及产品开展分析。

「检查模型」可单独验证数据及查看最新周次、产品数等信息，但它同样会读取全部约定表；正式导出会重新读取。导出过程中请勿刷新或切换 Power BI 模型。

## 数据包结构

以示例周次为例，实际文件名由导出数据决定。

~~~text
2026-W01.zip
├── manifest.json
├── 数据质量报告.json
├── 数据说明.md
├── 产品维度表.csv
├── 店铺维度表.csv
├── 周次维度表.csv
├── ASIN广告汇总周数据.csv
├── AD广告商品周数据.csv
├── CAM广告活动周数据.csv
├── TR广告投放周数据.csv
├── PL广告位周数据.csv
├── ST搜索词周数据.csv
├── SD匹配目标周数据.csv
└── 其余关联维度及核查表（共17张CSV表）
~~~

- **manifest.json**：导出范围、周次、表结构、记录数与文件哈希。
- **数据质量报告.json**：校验结果、数据覆盖及口径警告。
- **数据说明.md**：帮助分析者理解统计粒度、关联方式和分析边界。

Parquet 模式保留原始字符串列，避免标识符或数值精度丢失；分析时需要显式转换数值类型。一般使用 CSV 即可。

## 关于数据安全

AdBridge 采用本地优先设计。读取的是已经加载到 Power BI 的本地数据模型，而非直接访问业务数据库。

- 只读导出，不刷新或修改 Power BI 模型，不执行广告操作。
- 不存储数据库账号密码，不自动上传广告数据，不接入 AI API。
- 设置与导出历史保存在本机 %LOCALAPPDATA%\AdBridge；移除历史记录不会删除实际数据包。
- 仅在主动检查或下载更新时连接公开的 GitHub 发布服务。
- 导出校验仅证明文件内部一致性，不代表源数据库已经完成审计。

分析时应区分 Campaign 整体表现和 ASIN 商品层表现。合集广告不能重复归因，不同事实表指标不能直接相加；筛选后的投放范围表仍保留原始负责范围统计。

## 软件更新

从 1.1.0 开始，安装版可在「更新中心」完成检查、下载、校验和确认安装。首次从 1.0.0 升级时，需要手动下载新版安装程序覆盖安装。更新通常保留本地设置及历史记录；便携版需手动下载并替换完整程序目录。

正式版本通过 GitHub Actions 构建并发布，只有自动化测试及构建通过后才进入 Releases。已发布版本不会由流水线重复覆盖。

## 开发与构建

技术栈：Python · PySide6 · DSCMD · PyArrow · SQLite · PyInstaller · Inno Setup · GitHub Actions。

~~~text
AdBridge/
├── app.py                      # 桌面应用与导出交互
├── paper.py                    # 主题样式与更新中心
├── core.py                     # 数据读取、校验、筛选及打包
├── updates.py                  # 版本检查及安装包完整性验证
├── version.py                  # 统一版本号
├── icon.png                    # 应用图标
├── installer/                  # Windows 安装程序
├── tests/                      # 自动化测试
└── .github/workflows/          # 构建及发布流水线
~~~

<details>
<summary>本地运行与打包</summary>

环境：Windows x64 / Python 3.11。

~~~powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe app.py
~~~

构建桌面程序：

~~~powershell
.venv\Scripts\python.exe -c "from PIL import Image; Image.open('icon.png').convert('RGBA').save('icon.ico', sizes=[(16,16),(32,32),(48,48),(128,128),(256,256)])"
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --name AdBridge --icon icon.ico --add-data "icon.png;." app.py
~~~

发布：提升 version.py 中的版本号，更新 RELEASE_NOTES.md 后提交 main。流水线自动测试、构建 EXE 与便携 ZIP，并发布对应版本及 SHA-256 文件。

</details>

## 项目状态与反馈

现有数据导出核心已完成全量实机导出验证。新版界面、应用内更新及覆盖安装仍需持续进行 Windows 实机验收。

如有使用问题，可在 [Issues](https://github.com/wangff-0316/AdBridge/issues) 中反馈。请不要上传真实广告明细、内部数据库地址、凭据或包含公司信息的日志。

参考：[Power BI 外部工具注册](https://learn.microsoft.com/zh-cn/power-bi/transform-model/desktop-external-tools-register) · [DAX Studio CSV 导出命令](https://daxstudio.org/docs/features/command-line/commands/export-csv-command/)

---

<div align="center">
  <sub>AdBridge · 为自己的日常工作而开发的一款小工具。</sub>
</div>
