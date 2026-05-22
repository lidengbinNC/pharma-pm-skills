---
name: hospital-match
description: 医院名称智能匹配工具。当用户需要将两份 Excel 中的医院名称对齐、匹配、关联整行数据时触发。支持精确匹配、标准化匹配、别名匹配、包含匹配、核心名称匹配和模糊匹配（Jaccard + 编辑距离）。典型场景：两份销售报表医院名不一致需要合并、不同来源的医院名录对齐。
triggers:
  - 医院匹配
  - 医院名对齐
  - 医院名称匹配
---

# 医院名称匹配工具

## 功能

解决不同体系中医院名称不一致的问题，支持多策略匹配：
1. 精确匹配
2. 标准化匹配（去后缀、统一附属写法、全半角转换）
3. 别名匹配（大学简称展开/缩写、序号写法变换）
4. 包含匹配
5. 核心名称匹配
6. 模糊匹配（Jaccard + 编辑距离）

## 使用方式

脚本位于 `~/.claude/scripts/hospital_matcher.py`，通过 Python 调用：

```bash
python ~/.claude/scripts/hospital_matcher.py --file1 A.xlsx --file2 B.xlsx --output 匹配结果.xlsx
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--file1` | Excel 文件 1 路径 | 必需 |
| `--file2` | Excel 文件 2 路径 | 必需 |
| `--col1` | 文件 1 中医院名称列名 | 第一列 |
| `--col2` | 文件 2 中医院名称列名 | 第一列 |
| `--output` | 输出文件路径 | 匹配结果.xlsx |
| `--threshold` | 最低相似度阈值 | 0.6 |
| `--top_n` | 每个医院最多返回候选匹配数 | 3 |
| `--base` | 基准表（1 或 2） | 1 |
| `--aliases` | 额外别名 JSON 文件路径 | 无 |
| `--unmatched-sheet` | 输出未匹配项工作表 | 否 |
| `--demo` | 使用内置示例数据演示 | 否 |

### 示例

```bash
# 基本用法
python ~/.claude/scripts/hospital_matcher.py --file1 销售数据.xlsx --file2 医院名录.xlsx

# 指定列名和阈值
python ~/.claude/scripts/hospital_matcher.py --file1 A.xlsx --file2 B.xlsx --col1 医院名 --col2 机构名称 --threshold 0.7

# 演示模式
python ~/.claude/scripts/hospital_matcher.py --demo
```

## 来源

https://github.com/lidengbinNC/pharma-pm-skills

## 依赖

- Python 3.10+
- pandas
- openpyxl
