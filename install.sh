#!/usr/bin/env bash
# ============================================================
# 医药产品经理 Claude Code 一键安装脚本
# 使用方式: bash install.sh
# ============================================================

set -e

# 颜色
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

ok()   { echo -e "${GREEN}[OK]${NC} $1"; }
warn() { echo -e "${YELLOW}[!]${NC} $1"; }
fail() { echo -e "${RED}[X]${NC} $1"; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CLAUDE_DIR="$HOME/.claude"
SKILLS_DIR="$CLAUDE_DIR/skills"
SCRIPTS_DIR="$CLAUDE_DIR/scripts"

echo "========================================="
echo " 医药产品经理 Claude Code 安装脚本"
echo "========================================="
echo ""

# ----------------------------------------------------------
# 0. 前置依赖检查
# ----------------------------------------------------------
echo ">>> 步骤 0: 检查前置依赖"

check_cmd() {
    if command -v "$1" &>/dev/null; then
        ok "$1 已安装: $($1 --version 2>&1 | head -1)"
    else
        fail "$1 未安装，请先安装: $2"
    fi
}

check_cmd node  "https://nodejs.org (需 20+)"
check_cmd git   "https://git-scm.com"
check_cmd python "https://python.org (需 3.10+)"
check_cmd claude "npm install -g @anthropic-ai/claude-code"

echo ""

# ----------------------------------------------------------
# 1. 安装本地 Skills + 脚本
# ----------------------------------------------------------
echo ">>> 步骤 1: 安装本地 Skills"

mkdir -p "$SKILLS_DIR"
mkdir -p "$SCRIPTS_DIR"

for skill_dir in "$SCRIPT_DIR/skills"/*/; do
    skill_name="$(basename "$skill_dir")"
    if [ -d "$SKILLS_DIR/$skill_name" ]; then
        warn "$skill_name 已存在，跳过（如需更新请先删除旧版）"
    else
        cp -r "$skill_dir" "$SKILLS_DIR/$skill_name"
        ok "$skill_name 已安装"
    fi
done

# 复制脚本
if [ -f "$SCRIPT_DIR/scripts/hospital_matcher.py" ]; then
    cp "$SCRIPT_DIR/scripts/hospital_matcher.py" "$SCRIPTS_DIR/hospital_matcher.py"
    ok "hospital_matcher.py 已安装到 $SCRIPTS_DIR"
fi

echo ""

# ----------------------------------------------------------
# 2. 安装 Python 依赖
# ----------------------------------------------------------
echo ">>> 步骤 2: 安装 Python 依赖"

pip install -r "$SCRIPT_DIR/requirements.txt" -q
ok "Python 依赖已安装 (openpyxl, python-pptx, python-docx, pandas)"

echo ""

# ----------------------------------------------------------
# 3. 安装 LLM Wiki Agent Skill
# ----------------------------------------------------------
echo ">>> 步骤 3: 安装 LLM Wiki Agent Skill"

if command -v npx &>/dev/null; then
    npx skills add https://github.com/nashsu/llm_wiki_skill.git --skill llm-wiki 2>/dev/null && ok "llm-wiki Agent Skill 已安装" || warn "llm-wiki Agent Skill 安装失败，可稍后手动安装"
else
    warn "npx 不可用，请手动运行: npx skills add https://github.com/nashsu/llm_wiki_skill.git --skill llm-wiki"
fi

echo ""

# ----------------------------------------------------------
# 4. 安装 Statusline
# ----------------------------------------------------------
echo ">>> 步骤 4: 安装 Statusline"

STATUSLINE_DIR="$SCRIPT_DIR/statusline"
if [ -d "$STATUSLINE_DIR" ]; then
    cd "$STATUSLINE_DIR"
    node install.js 2>/dev/null && ok "Statusline 已安装" || warn "Statusline 安装失败，请尝试手动安装"
    cd "$SCRIPT_DIR"
else
    warn "statusline/ 目录未找到，请确认打包完整"
fi

echo ""

# ----------------------------------------------------------
# 5. 插件市场 Skills 提示
# ----------------------------------------------------------
echo ">>> 步骤 5: 插件市场 Skills（需在 Claude Code 会话中安装）"
echo ""
echo "  以下 Skills 需要在 Claude Code 会话中手动安装："
echo ""
echo "  /plugin install superpowers@claude-plugins-official"
echo "  /plugin install planning-with-files"
echo "  /plugin install claude-skills"
echo "  /plugin install Humanizer-zh"
echo ""

# ----------------------------------------------------------
# 6. LLM Wiki 桌面应用提示
# ----------------------------------------------------------
echo ">>> 步骤 6: LLM Wiki 桌面应用（需手动下载安装）"
echo ""
echo "  下载地址: https://github.com/nashsu/llm_wiki/releases"
echo "  安装后在 Settings 中配置 LLM 提供商（API Key + Model）"
echo ""

echo "========================================="
echo " 安装完成！"
echo "========================================="
echo ""
echo " 后续步骤："
echo "  1. 启动 Claude Code，运行上述 /plugin install 命令"
echo "  2. 下载并安装 LLM Wiki 桌面应用"
echo "  3. 重启 Claude Code，输入 / 验证 Skills 已加载"
