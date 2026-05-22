# ============================================================
# 医药产品经理 Claude Code 一键安装脚本 (Windows PowerShell)
# 使用方式: powershell -ExecutionPolicy Bypass -File install.ps1
# ============================================================

$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ClaudeDir = Join-Path $env:USERPROFILE ".claude"
$SkillsDir = Join-Path $ClaudeDir "skills"
$ScriptsDir = Join-Path $ClaudeDir "scripts"

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host " 医药产品经理 Claude Code 安装脚本" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

# ----------------------------------------------------------
# 0. 前置依赖检查
# ----------------------------------------------------------
Write-Host ">>> 步骤 0: 检查前置依赖" -ForegroundColor Yellow

function Check-Command {
    param([string]$Name, [string]$Url)
    if (Get-Command $Name -ErrorAction SilentlyContinue) {
        Write-Host "[OK] $Name 已安装" -ForegroundColor Green
    } else {
        Write-Host "[X] $Name 未安装，请先安装: $Url" -ForegroundColor Red
        exit 1
    }
}

Check-Command "node" "https://nodejs.org (需 20+)"
Check-Command "git" "https://git-scm.com"
Check-Command "python" "https://python.org (需 3.10+)"
Check-Command "claude" "npm install -g @anthropic-ai/claude-code"

Write-Host ""

# ----------------------------------------------------------
# 1. 安装本地 Skills + 脚本
# ----------------------------------------------------------
Write-Host ">>> 步骤 1: 安装本地 Skills" -ForegroundColor Yellow

New-Item -ItemType Directory -Force -Path $SkillsDir | Out-Null
New-Item -ItemType Directory -Force -Path $ScriptsDir | Out-Null

Get-ChildItem -Path (Join-Path $ScriptDir "skills") -Directory | ForEach-Object {
    $skillName = $_.Name
    $destPath = Join-Path $SkillsDir $skillName
    if (Test-Path $destPath) {
        Write-Host "[!] $skillName 已存在，跳过" -ForegroundColor Yellow
    } else {
        Copy-Item -Path $_.FullName -Destination $destPath -Recurse
        Write-Host "[OK] $skillName 已安装" -ForegroundColor Green
    }
}

# 复制脚本
$hospitalMatcher = Join-Path $ScriptDir "scripts\hospital_matcher.py"
if (Test-Path $hospitalMatcher) {
    Copy-Item -Path $hospitalMatcher -Destination (Join-Path $ScriptsDir "hospital_matcher.py") -Force
    Write-Host "[OK] hospital_matcher.py 已安装到 $ScriptsDir" -ForegroundColor Green
}

Write-Host ""

# ----------------------------------------------------------
# 2. 安装 Python 依赖
# ----------------------------------------------------------
Write-Host ">>> 步骤 2: 安装 Python 依赖" -ForegroundColor Yellow

pip install -r (Join-Path $ScriptDir "requirements.txt") -q
Write-Host "[OK] Python 依赖已安装" -ForegroundColor Green

Write-Host ""

# ----------------------------------------------------------
# 3. 安装 LLM Wiki Agent Skill
# ----------------------------------------------------------
Write-Host ">>> 步骤 3: 安装 LLM Wiki Agent Skill" -ForegroundColor Yellow

try {
    npx skills add https://github.com/nashsu/llm_wiki_skill.git --skill llm-wiki 2>$null
    Write-Host "[OK] llm-wiki Agent Skill 已安装" -ForegroundColor Green
} catch {
    Write-Host "[!] llm-wiki Agent Skill 安装失败，可稍后手动安装" -ForegroundColor Yellow
}

Write-Host ""

# ----------------------------------------------------------
# 4. 安装 Statusline
# ----------------------------------------------------------
Write-Host ">>> 步骤 4: 安装 Statusline" -ForegroundColor Yellow

$statuslineDir = Join-Path $ScriptDir "statusline"

try {
    Push-Location $statuslineDir
    node install.js 2>$null
    Write-Host "[OK] Statusline 已安装" -ForegroundColor Green
    Pop-Location
} catch {
    Write-Host "[!] Statusline 安装失败，请尝试手动安装" -ForegroundColor Yellow
    Pop-Location
}

Write-Host ""

# ----------------------------------------------------------
# 5. 插件市场 Skills 提示
# ----------------------------------------------------------
Write-Host ">>> 步骤 5: 插件市场 Skills（需在 Claude Code 会话中安装）" -ForegroundColor Yellow
Write-Host ""
Write-Host "  以下 Skills 需要在 Claude Code 会话中手动安装："
Write-Host ""
Write-Host "  /plugin install superpowers@claude-plugins-official"
Write-Host "  /plugin install planning-with-files"
Write-Host "  /plugin install claude-skills"
Write-Host "  /plugin install Humanizer-zh"
Write-Host ""

# ----------------------------------------------------------
# 6. LLM Wiki 桌面应用提示
# ----------------------------------------------------------
Write-Host ">>> 步骤 6: LLM Wiki 桌面应用（需手动下载安装）" -ForegroundColor Yellow
Write-Host ""
Write-Host "  下载地址: https://github.com/nashsu/llm_wiki/releases"
Write-Host "  安装后在 Settings 中配置 LLM 提供商（API Key + Model）"
Write-Host ""

Write-Host "=========================================" -ForegroundColor Cyan
Write-Host " 安装完成！" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host " 后续步骤："
Write-Host "  1. 启动 Claude Code，运行上述 /plugin install 命令"
Write-Host "  2. 下载并安装 LLM Wiki 桌面应用"
Write-Host "  3. 重启 Claude Code，输入 / 验证 Skills 已加载"
