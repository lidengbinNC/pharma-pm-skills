---
name: ppt-gen
description: PDF/Word 文档转 PPT 演示文稿工具。当用户说"生成PPT"、"做PPT"、"转PPT"、"PDF转PPT"、"Word转PPT"、"文档转PPT"、"幻灯片"、"演示文稿"、"PPT大纲"、"ppt"时触发。将 PDF/Word 文档提取为结构化文本和页面图片，结合多模态理解生成 PPT 大纲 JSON，再通过 python-pptx 渲染为 .pptx 文件。支持 4 种主题、6 种幻灯片类型。
triggers:
  - 生成PPT
  - 做PPT
  - 转PPT
  - PDF转PPT
  - Word转PPT
  - 文档转PPT
  - 幻灯片
  - 演示文稿
  - PPT大纲
  - ppt
---

# PPT 生成 Skill

将 PDF/Word 文档转为结构化 PPT 演示文稿。

## 核心原则：遇疑必问

**在生成 PPT 过程中，遇到任何不确定的内容问题，必须先询问用户确认。**

- **主题选择**：不确定文档适用哪种主题时，询问用户
- **内容取舍**：原文档内容过多需要精简时，展示大纲让用户确认
- **类型选择**：不确定某页该用 bullets 还是 table 时，默认 bullets，但可询问

## 项目目录

```
D:/obsidian-data/projects/ppt-gen/
  01-active/
    <文档名>/              # 每个文档一个会话目录（用文档名命名）
      session.md           # 迭代决策日志
      outline_v1.json      # 初版大纲
      outline_v2.json      # 修改版
      outline_final.json   # 终版
      output/              # 渲染产出
        v1.pptx
        v2.pptx
        final.pptx
  02-templates/            # 可复用大纲模板
    <品类/场景>.json       # 从终版提炼的结构模板
  04-scripts/
    ...
```

## 脚本路径

```
D:/obsidian-data/projects/ppt-gen/04-scripts/
  ppt_gen_extract.py    # 文本提取
  ppt_gen_render.py     # PPT 渲染
  ppt_gen_templates.py  # 主题 + 模板（被 render 引用）
```

## 来源

https://github.com/lidengbinNC/pharma-pm-skills

## 6 步工作流

### 1. 输入确认 + 会话初始化

用户提供 PDF/Word 文件路径，确认文件存在。支持的格式：`.pdf`, `.docx`, `.doc`。

**自动创建会话目录**：
- 以文档名（去掉扩展名）为目录名，在 `D:/obsidian-data/projects/ppt-gen/01-active/` 下创建
- 目录内创建 `session.md`（从 `_template_session.md` 复制并填写基本信息）
- 创建 `output/` 子目录
- 若该文档目录已存在，读取 `session.md` 了解历史版本，继续迭代

### 2. 结构化提取

运行提取脚本：

```bash
python D:/obsidian-data/projects/ppt-gen/04-scripts/ppt_gen_extract.py "<文件路径>" --output-dir ppt_extract_output
```

产出：
- `ppt_extract_output/content.md` — 结构化文本（带 `#`/`##`/`###` 标题层级 + Markdown 表格）
- `ppt_extract_output/pages/*.png` — 每页渲染图片（仅 PDF）

**读取提取结果**：读取 `content.md` 的全部内容。对于含表格/图表/复杂版式的页面，同时查看 `pages/` 下对应的 PNG 图片（多模态理解）。

### 3. 大纲生成（分批）

根据提取的文本（和关键页面图片），生成 PPT 大纲 JSON。

**分批策略**：
- 每批 5-8 页原文档内容
- 含表格/图表/复杂版式的页面：文本 + 页面图片一起喂
- 纯文字页：仅用文本即可

**JSON Schema**：

```json
{
  "meta": {
    "title": "文档标题",
    "subtitle": "副标题",
    "author": "",
    "theme": "medical_blue"
  },
  "slides": [
    {
      "type": "title",
      "title": "主标题",
      "subtitle": "副标题",
      "date": "2026-05-20"
    },
    {
      "type": "section",
      "title": "章节标题",
      "subtitle": "章节描述"
    },
    {
      "type": "bullets",
      "title": "要点页标题",
      "items": [
        {"text": "一级要点", "level": 0, "bold": false},
        {"text": "二级要点", "level": 1, "bold": false},
        {"text": "加粗要点", "level": 0, "bold": true}
      ]
    },
    {
      "type": "table",
      "title": "对比表格标题",
      "headers": ["列1", "列2", "列3"],
      "rows": [["数据1", "数据2", "数据3"]]
    },
    {
      "type": "two_column",
      "title": "双栏对比标题",
      "left_title": "方案A",
      "left_items": [{"text": "要点", "level": 0}],
      "right_title": "方案B",
      "right_items": [{"text": "要点", "level": 0}]
    },
    {
      "type": "quote",
      "title": "核心定位",
      "quote": "关键金句或定位语",
      "source": "来源"
    }
  ]
}
```

**6 种幻灯片类型选择指南**：

| 类型 | 使用场景 |
|------|---------|
| `title` | 封面页（仅首页） |
| `section` | 章节分隔（每个主要章节前） |
| `bullets` | 要点列表（最常用，不确定时默认） |
| `table` | 对比数据、参数列表 |
| `two_column` | 双栏对比（如竞品对比、前后对比） |
| `quote` | 核心定位语、金句强调 |

**5 种主题**：

| 主题 | 适用场景 | 配色 |
|------|---------|------|
| `clean_gray` | 通用/任何场景（默认） | 中灰 #333333 + 浅灰背景 |
| `medical_blue` | 医药/专业/商务 | 深蓝 #0D47A1 + 浅蓝背景 |
| `medical_green` | 医药/健康/生命科学 | 深绿 #1B5E20 + 浅绿背景 |
| `warm_orange` | 活力/营销/推广 | 深橙 #E65100 + 浅橙背景 |
| `minimal_dark` | 科技/高端/简约 | 深灰 #374151 + 深色背景 |

**OCR 纠正表**（提取文本常见乱码）：

| 乱码 | 正确 |
|------|------|
| 尊麻疹 | 荨麻疹 |
| 川期 | Ⅲ期 |
| 妊坑率 | 妊娠率 |
| 辨别 | 辨别（注意上下文） |

### 4. 人工审核 + 版本记录

将大纲以可读 Markdown 展示给用户，支持：
- 修改/增删幻灯片
- 更换主题
- 调整幻灯片类型
- 修改内容要点

**版本保存规则**：
- 首版大纲保存为 `outline_v1.json`
- 用户修改后保存为 `outline_v2.json`，以此类推
- 用户确认满意后保存为 `outline_final.json`
- 每次版本变更在 `session.md` 中记录：变更内容、原因、类型分布

### 5. PPT 渲染

用户确认后，将 JSON 写入会话目录（如 `outline_v1.json`），运行渲染脚本：

```bash
python D:/obsidian-data/projects/ppt-gen/04-scripts/ppt_gen_render.py "<json_file>" "<output.pptx>"
```

输出 .pptx 保存到会话目录的 `output/` 下，命名 `v1.pptx`、`v2.pptx`、`final.pptx`。

### 6. 质量检查 + 模板提取

报告：
- 总页数
- 各类型分布
- 主题名称

**终版模板提取**：当用户确认最终版本后，询问是否将此结构提炼为可复用模板：
- 提取大纲结构（去掉具体内容，保留类型分布和章节框架）
- 保存到 `02-templates/<品类或场景>.json`
- 在 `session.md` 终版总结中记录关键经验和可复用模式

## 乱码检测

若提取结果 `content.md` 开头出现 `⚠️ 乱码检测` 警告，说明 CJK 字符占比 < 30%，文本可能不可靠。应告知用户：
- 文件可能使用了 Type3 编码字体
- 建议使用 OCR 预处理后再提取
- 可以尝试通过页面图片（pages/*.png）多模态理解内容
