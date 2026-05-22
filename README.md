# 医药产品经理 Claude Code 一键安装包

> 专为医药行业产品经理设计的 Claude Code 环境配置包，一条命令完成全部安装。

## 快速安装

### Windows（PowerShell）

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1
```

### macOS / Linux / Git Bash

```bash
bash install.sh
```

## 安装内容

| 步骤 | 内容 | 说明 |
|------|------|------|
| 0 | 前置依赖检查 | Node.js 20+、Git、Python 3.10+、Claude Code |
| 1 | 医药 PM Skills | pharma-excel、hospital-match、ppt-gen、aihot |
| 2 | Python 依赖 | openpyxl、python-pptx、python-docx、pandas |
| 3 | LLM Wiki Agent Skill | 让 Claude Code 查询你的 LLM Wiki 知识库 |
| 4 | Statusline | 双行彩色状态栏（模型、上下文占用、缓存命中率） |
| 5 | 插件市场 Skills | 提示手动安装 superpowers、planning-with-files 等 |
| 6 | LLM Wiki 桌面应用 | 提示手动下载安装 |

## 前置依赖

安装前请确保已安装：

| 软件 | 最低版本 | 安装方式 |
|------|---------|---------|
| Node.js | 20+ | https://nodejs.org |
| Git | 2.x | https://git-scm.com |
| Python | 3.10+ | https://python.org |
| Claude Code | 最新 | `npm install -g @anthropic-ai/claude-code` |

同时需要至少一个 LLM API Key（Anthropic / OpenAI / Google）。

## 安装后步骤

1. 在 Claude Code 会话中安装插件市场 Skills：

```
/plugin install superpowers@claude-plugins-official
/plugin install planning-with-files
/plugin install claude-skills
/plugin install Humanizer-zh
```

2. 下载安装 LLM Wiki 桌面应用：https://github.com/nashsu/llm_wiki/releases

3. 重启 Claude Code，输入 `/` 验证 Skills 已加载

## 目录结构

```
pharma-pm-setup/
├── install.sh              # macOS/Linux 安装脚本
├── install.ps1             # Windows PowerShell 安装脚本
├── requirements.txt        # Python 依赖
├── README.md               # 本文件
├── skills/                 # 本地 Skills
│   ├── pharma-excel/       # 医药 Excel 处理
│   ├── hospital-match/     # 医院名称匹配
│   ├── ppt-gen/            # PDF/Word 转 PPT
│   └── aihot/              # AI 资讯查询
├── scripts/                # Python 工具脚本
│   └── hospital_matcher.py # 医院匹配脚本
└── statusline/             # Statusline 组件
    ├── context-statusline.js
    └── install.js
```

## Skills 说明

### pharma-excel

医药 Excel 处理、分析、合并。典型场景：销售报表分析、药品数据汇总、多表合并、数据清洗。

### hospital-match

医院名称智能匹配，支持 6 种策略：精确匹配、标准化匹配、别名匹配、包含匹配、核心名称匹配、模糊匹配（Jaccard + 编辑距离）。

```bash
python ~/.claude/scripts/hospital_matcher.py --file1 A.xlsx --file2 B.xlsx --output 匹配结果.xlsx
```

### ppt-gen

PDF/Word 转 PPT 演示文稿。典型场景：周报/月报/产品方案转 PPT。

### aihot

AI 资讯查询。跟踪 AI+医药行业动态、竞品发布、大模型进展。

## 卸载

1. 删除 `~/.claude/skills/` 下的 pharma-excel、hospital-match、ppt-gen、aihot 目录
2. 删除 `~/.claude/scripts/hospital_matcher.py` 和 `~/.claude/scripts/context-statusline.js`
3. 移除 `~/.claude/settings.json` 中的 `statusLine` 配置项
4. `pip uninstall openpyxl python-pptx python-docx pandas`

## 许可证

MIT
