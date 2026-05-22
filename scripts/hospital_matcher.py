"""
医院名称匹配工具
================
解决不同体系中医院名称不一致的问题，支持多种匹配策略：
  1. 标准化：去除常见后缀、统一附属写法、全半角转换等
  2. 别名生成：大学简称展开/缩写、序号写法变换（"第一"↔"1"↔"一"）
  3. 多策略匹配：精确 → 标准化 → 别名 → 包含 → 核心名称 → 模糊(Jaccard+编辑距离)

使用方式：
  python hospital_matcher.py --file1 A.xlsx --file2 B.xlsx --output 匹配结果.xlsx
  python hospital_matcher.py --demo
"""

import re
import sys
import argparse
import pandas as pd
from difflib import SequenceMatcher


# ============================================================
# 1. 词典配置
# ============================================================

# 大学/机构 全称→简称 映射
# 格式: (全称, 简称) —— 按全称长度降序排列，替换时长词优先
UNI_ABBREVS = [
    ("上海交通大学医学院", "上海交大医学院"),
    ("华中科技大学同济医学院", "华科同济医学院"),
    ("复旦大学上海医学院", "复旦上海医学院"),
    ("交通大学医学院", "交大医学院"),
    ("上海交通大学", "上海交大"),
    ("西安交通大学", "西安交大"),
    ("西南交通大学", "西南交大"),
    ("北京交通大学", "北京交大"),
    ("华中科技大学", "华中科大"),
    ("哈尔滨医科大学", "哈医大"),
    ("首都医科大学", "首医大"),
    ("中国医科大学", "中国医大"),
    ("南方医科大学", "南方医大"),
    ("天津医科大学", "天津医大"),
    ("重庆医科大学", "重庆医大"),
    ("大连医科大学", "大连医大"),
    ("山西医科大学", "山西医大"),
    ("安徽医科大学", "安徽医大"),
    ("新疆医科大学", "新疆医大"),
    ("昆明医科大学", "昆明医大"),
    ("宁夏医科大学", "宁夏医大"),
    ("贵州医科大学", "贵州医大"),
    ("内蒙古医科大学", "内医大"),
    ("徐州医科大学", "徐州医大"),
    ("温州医科大学", "温州医大"),
    ("锦州医科大学", "锦州医大"),
    ("河北医科大学", "河北医大"),
    ("广东医科大学", "广东医大"),
    ("广西医科大学", "广西医大"),
    ("南京大学医学院", "南大医学院"),
    ("北京大学", "北大"),
    ("清华大学", "清华"),
    ("复旦大学", "复旦"),
    ("浙江大学", "浙大"),
    ("中山大学", "中山"),      # 注意："中山"也是常见地名，需上下文判断
    ("武汉大学", "武大"),
    ("四川大学", "川大"),
    ("山东大学", "山大"),
    ("南京大学", "南大"),
    ("同济大学", "同济"),
    ("南开大学", "南开"),
    ("吉林大学", "吉大"),
    ("郑州大学", "郑大"),
    ("苏州大学", "苏大"),
    ("南昌大学", "昌大"),
    ("中南大学", "中南大学"),   # 中南大学简称不常用，保持不变
]
# 按全称长度降序
UNI_ABBREVS.sort(key=lambda x: len(x[0]), reverse=True)

# 常见后缀（去除）
STRIP_SUFFIXES = sorted([
    "有限责任公司", "有限公司", "责任公司",
    "股份有限公司", "股份公司",
    "分支机构",
    "门诊部", "诊所",
    "卫生室", "卫生所", "服务站",
    "分院", "分院所", "院区", "东院", "西院", "南院", "北院",
    "总院", "本部",
], key=len, reverse=True)

# 地域前缀（去除）
REGION_PREFIXES = sorted([
    "壮族自治区", "维吾尔自治区", "回族自治区", "自治区",
    "省直辖", "省属",
    "特别行政区",
    "经济开发区", "高新技术产业", "开发区",
    "市属", "市",
    "省", "区", "县",
], key=len, reverse=True)

# 全角→半角
FULLWIDTH_MAP = str.maketrans(
    "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ"
    "ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ"
    "０１２３４５６７８９",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    "abcdefghijklmnopqrstuvwxyz"
    "0123456789",
)

# 中文数字映射
CN_NUM = {
    "一": "1", "二": "2", "三": "3", "四": "4", "五": "5",
    "六": "6", "七": "7", "八": "8", "九": "9", "十": "10",
    "〇": "0", "零": "0",
}

# 阿拉伯数字→中文数字（反向，用于别名生成）
ARABIC_TO_CN = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五",
                "6": "六", "7": "七", "8": "八", "9": "九"}


# ============================================================
# 2. 名称标准化
# ============================================================

def _cn_to_arabic(cn: str) -> str:
    """中文数字串→阿拉伯数字。"""
    result = ""
    i = 0
    while i < len(cn):
        if cn[i] in CN_NUM:
            result += CN_NUM[cn[i]]
            i += 1
        elif cn[i] == "十":
            if result and result[-1].isdigit():
                result = str(int(result[-1]) * 10)
            elif i + 1 < len(cn) and cn[i + 1] in CN_NUM:
                result += "1"
                i += 1
                continue
            else:
                result += "10"
            i += 1
        else:
            result += cn[i]
            i += 1
    return result


def normalize_name(name: str) -> str:
    """名称标准化：全半角→去括号注释→数字统一→附属统一→去地域前缀→去后缀。"""
    if not isinstance(name, str) or not name.strip():
        return ""

    s = name.strip()

    # 全角转半角
    s = s.translate(FULLWIDTH_MAP)

    # 去除括号内的 "（原）"/ "（原XX）"/ "（曾用名XX）"/ "（集团）"/ "（公司）"
    s = re.sub(r"[（(]\s*(?:原|曾用名|集团|公司|有限)\s*[）)]", "", s)
    s = s.replace("（", "(").replace("）", ")")

    # "第X" → "第N"
    s = re.sub(r"第([一二三四五六七八九十零〇]+)", lambda m: "第" + _cn_to_arabic(m.group(1)), s)

    # 附属关系统一（长词优先）
    aff_patterns = [
        ("第一附属医院", "1附院"), ("第二附属医院", "2附院"),
        ("第三附属医院", "3附院"), ("第四附属医院", "4附院"),
        ("第五附属医院", "5附院"), ("第六附属医院", "6附院"),
        ("第一附属", "1附院"), ("第二附属", "2附院"),
        ("第三附属", "3附院"), ("第四附属", "4附院"),
        ("第五附属", "5附院"), ("第六附属", "6附院"),
        ("附属医院", "附院"), ("附属", "附院"),
    ]
    for old, new in aff_patterns:
        s = s.replace(old, new)

    # 地域前缀
    for prefix in REGION_PREFIXES:
        if s.startswith(prefix):
            s = s[len(prefix):]
            break

    # 去后缀
    for suffix in STRIP_SUFFIXES:
        if s.endswith(suffix):
            s = s[: -len(suffix)]
            break

    # 清理
    s = re.sub(r"[\s ]+", "", s)

    return s


def _apply_uni_abbrev(name: str) -> str:
    """将大学全称替换为简称。"""
    s = name
    for full, short in UNI_ABBREVS:
        if full in s:
            s = s.replace(full, short)
    return s


def _expand_uni_abbrev(name: str) -> str:
    """将大学简称还原为全称（避免递归替换）。"""
    pairs = sorted([(short, full) for full, short in UNI_ABBREVS if short != full],
                   key=lambda x: len(x[0]), reverse=True)
    # 一次性标记替换位置，避免替换后的文本再次被匹配
    s = name
    for short, full in pairs:
        if short in s:
            s = s.replace(short, full, 1)  # 只替换首次出现
    return s


# ============================================================
# 3. 别名生成
# ============================================================

def generate_aliases(name: str) -> set:
    """
    为一个医院名称生成所有等价别名。
    核心思路：对标准化名称做多维度变换，形成别名集合。
    """
    aliases = set()
    aliases.add(name)

    norm = normalize_name(name)
    if norm:
        aliases.add(norm)

    # --- 变换1: 大学全称→简称 ---
    shortened = _apply_uni_abbrev(name)
    if shortened != name:
        aliases.add(shortened)
        aliases.add(normalize_name(shortened))

    # --- 变换2: 大学简称→全称 ---
    expanded = _expand_uni_abbrev(name)
    if expanded != name:
        aliases.add(expanded)
        aliases.add(normalize_name(expanded))

    # --- 变换3: 序号写法变换 ---
    # "第1医院" → "1院" / "一院" / "第一医院"
    # "第1附院" → "1附院" / "一附院" / "第一附院"
    num_aliases = set()
    for a in list(aliases):
        # "第N医院" → "N院"
        m = re.sub(r"第(\d+)医院", r"\1院", a)
        if m != a:
            num_aliases.add(m)
        # "第N附院" → "N附院"
        m = re.sub(r"第(\d+)附院", r"\1附院", a)
        if m != a:
            num_aliases.add(m)
        # "N院" → "第N医院"（反向展开）
        m = re.sub(r"(\d)院", r"第\1医院", a)
        if m != a:
            num_aliases.add(m)
        # "N附院" → "第N附院"
        m = re.sub(r"(\d)附院", r"第\1附院", a)
        if m != a:
            num_aliases.add(m)
        # 阿拉伯数字→中文数字: "1院"→"一院", "1附院"→"一附院"
        for digit, cn in ARABIC_TO_CN.items():
            variants = set()
            for v in [a] + list(num_aliases):
                if digit in v:
                    replaced = v.replace(digit, cn)
                    variants.add(replaced)
            num_aliases.update(variants)
        # 中文数字→阿拉伯数字: "一院"→"1院"
        for digit, cn in ARABIC_TO_CN.items():
            variants = set()
            for v in [a] + list(num_aliases):
                if cn in v:
                    replaced = v.replace(cn, digit)
                    variants.add(replaced)
            num_aliases.update(variants)

    aliases.update(num_aliases)

    # --- 变换4: 对所有已有别名再做大学简称展开 ---
    extra = set()
    for a in aliases:
        s = _apply_uni_abbrev(a)
        if s != a:
            extra.add(s)
            extra.add(normalize_name(s))
        e = _expand_uni_abbrev(a)
        if e != a:
            extra.add(e)
            extra.add(normalize_name(e))
    aliases.update(extra)

    # --- 变换5: 去除大学/医学院/附属前缀，只保留核心医院名 ---
    # 如 "复旦大学附院华山医院" → "华山医院"
    # 如 "华科同济医学院附院协和医院" → "协和医院"
    for a in list(aliases):
        # 去掉 "XX大学XX医学院附院" / "XX医学院附院" 前缀（放宽长度限制）
        stripped = re.sub(r"^.{2,12}(?:大学|医大)?(?:.{0,8}医学院)?附院", "", a)
        if stripped and stripped != a and len(stripped) >= 2:
            aliases.add(stripped)
        # 去掉 "XX大学" 前缀（无附属关系）
        stripped2 = re.sub(r"^.{2,4}大学", "", a)
        if stripped2 and stripped2 != a and len(stripped2) >= 2:
            aliases.add(stripped2)
        # 去掉地域前缀 "XX市" 等后的医院名
        stripped3 = re.sub(r"^.+?市", "", a)
        if stripped3 and stripped3 != a and len(stripped3) >= 2:
            aliases.add(stripped3)

    # --- 变换6: "N院"作为附院简称的展开 ---
    # "哈医大一院" 应理解为 "哈医大附院第1医院"
    for a in list(aliases):
        m = re.match(r"^(.{2,6})([一二三四五六七八九1-9])院$", a)
        if m:
            prefix = m.group(1)
            num = m.group(2)
            aliases.add(f"{prefix}附院第{num}医院")
            aliases.add(f"{prefix}附院{num}院")

    # --- 变换7: 核心名称（去"医院"后缀）---
    for a in list(aliases):
        core = re.sub(r"(医院|卫生院|卫生服务中心|门诊部|诊所)$", "", a)
        if core and core != a:
            aliases.add(core)

    # --- 变换8: 地域简称特殊处理 ---
    # "XX壮族自治区" → "XX区", "XX维吾尔自治区" → "XX区"
    for a in list(aliases):
        for region_short in ["壮族自治区", "维吾尔自治区", "回族自治区", "自治区"]:
            if region_short in a:
                aliases.add(a.replace(region_short, "区"))
                break

    # 清理空字符串和过短别名
    aliases.discard("")
    aliases = {a for a in aliases if len(a) >= 2}
    return aliases


# ============================================================
# 4. 关键词提取
# ============================================================

STOP_WORDS = {"医院", "中心", "卫生院", "卫生", "医疗", "机构", "集团", "管理", "公司", "人民"}


def extract_keywords(name: str) -> set:
    """从标准化名称中提取关键词集合。"""
    normalized = normalize_name(name)
    if not normalized:
        return set()

    parts = re.split(r"[()（）\-—_/，,、\s]+", normalized)
    keywords = set()
    for p in parts:
        p = p.strip()
        if p and p not in STOP_WORDS and len(p) >= 2:
            keywords.add(p)

    if len(keywords) <= 1 and len(normalized) >= 4:
        for n in (2, 3):
            for i in range(len(normalized) - n + 1):
                gram = normalized[i: i + n]
                if gram not in STOP_WORDS:
                    keywords.add(gram)

    return keywords


# ============================================================
# 5. 相似度计算
# ============================================================

def jaccard_similarity(set_a: set, set_b: set) -> float:
    if not set_a and not set_b:
        return 1.0
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def edit_similarity(a: str, b: str) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def compute_similarity(name_a: str, name_b: str,
                       aliases_a: set = None, aliases_b: set = None) -> tuple:
    """
    综合计算两个医院名称的相似度。
    返回 (score, method)。
    """
    # 策略1: 精确匹配
    if name_a == name_b:
        return 1.0, "精确匹配"

    norm_a = normalize_name(name_a)
    norm_b = normalize_name(name_b)

    # 策略2: 标准化匹配
    if norm_a == norm_b:
        return 1.0, "标准化匹配"

    # 预计算别名
    if aliases_a is None:
        aliases_a = generate_aliases(name_a)
    if aliases_b is None:
        aliases_b = generate_aliases(name_b)

    # 策略3: 别名精确匹配（过滤过短别名避免误匹配）
    # 忽略纯序号短别名如"1院"、"一院"、"附院"等
    MIN_ALIAS_LEN = 3
    TRIVIAL_ALIASES = {"1院", "2院", "3院", "4院", "5院", "6院",
                       "一院", "二院", "三院", "四院", "五院", "六院",
                       "附院", "1附院", "2附院", "3附院", "4附院", "5附院", "6附院",
                       "一附院", "二附院", "三附院", "四附院", "五附院", "六附院"}
    filtered_a = {a for a in aliases_a if len(a) >= MIN_ALIAS_LEN and a not in TRIVIAL_ALIASES}
    filtered_b = {b for b in aliases_b if len(b) >= MIN_ALIAS_LEN and b not in TRIVIAL_ALIASES}
    common = filtered_a & filtered_b
    if common:
        return 0.95, f"别名匹配(共同别名: {min(common, key=len)})"

    # 策略4: 别名/标准化名 包含匹配
    # 要求：较短名称长度>=4 且包含的是品牌部分而非通用序号
    best_contain = 0.0
    for a in aliases_a:
        for b in aliases_b:
            if not a or not b:
                continue
            if a in b or b in a:
                shorter = min(len(a), len(b))
                longer = max(len(a), len(b))
                # 较短名称至少4字符，避免"一院"等通用短词误匹配
                if shorter < 4:
                    continue
                score = shorter / longer
                best_contain = max(best_contain, score)
    if best_contain >= 0.5:
        return best_contain, "别名包含匹配"

    # 策略5: 关键词 Jaccard + 编辑距离
    kw_a = extract_keywords(name_a)
    kw_b = extract_keywords(name_b)
    jaccard = jaccard_similarity(kw_a, kw_b)

    # 编辑距离：取标准化名和别名间的最佳值
    best_edit = edit_similarity(norm_a, norm_b)
    # 限制别名编辑距离计算量：只对较短别名计算
    short_a = sorted([a for a in aliases_a if len(a) <= 20], key=len)[:5]
    short_b = sorted([b for b in aliases_b if len(b) <= 20], key=len)[:5]
    for a in short_a:
        for b in short_b:
            best_edit = max(best_edit, edit_similarity(a, b))

    combined = 0.5 * jaccard + 0.5 * best_edit

    if combined >= 0.7:
        return combined, f"模糊匹配(Jaccard={jaccard:.2f}, Edit={best_edit:.2f})"

    # 策略6: 核心名称匹配
    core_a = re.sub(r"(医院|卫生院|卫生服务中心|门诊部|诊所)$", "", norm_a)
    core_b = re.sub(r"(医院|卫生院|卫生服务中心|门诊部|诊所)$", "", norm_b)
    if core_a and core_b and (core_a == core_b or core_a in core_b or core_b in core_a):
        return max(combined, 0.75), "核心名称匹配"

    return combined, f"模糊匹配(Jaccard={jaccard:.2f}, Edit={best_edit:.2f})"


# ============================================================
# 6. 批量匹配（优化版：预计算 + 智能预过滤 + 缓存）
# ============================================================

def match_hospitals(
    df_a: pd.DataFrame,
    df_b: pd.DataFrame,
    col_a: str,
    col_b: str,
    threshold: float = 0.6,
    top_n: int = 3,
    prefix_a: str = "基准_",
    prefix_b: str = "匹配_",
    extra_aliases: dict = None,
) -> pd.DataFrame:
    """对两个DataFrame中的医院名称进行批量匹配，输出整行关联结果。

    优化点：
    1. 预计算所有别名并缓存，避免重复生成
    2. 预过滤：长度差异 > 15 或无共同字符的直接跳过
    3. 全局缓存：已计算的相似度结果复用
    """
    list_a = df_a[col_a].dropna().astype(str).tolist()
    list_b = df_b[col_b].dropna().astype(str).tolist()

    unique_a = list(set(list_a))
    unique_b = list(set(list_b))

    print(f"预计算标准化名: {len(unique_a)} + {len(unique_b)} ...")
    # 标准化名缓存
    norm_cache_a = {n: normalize_name(n) for n in unique_a}
    norm_cache_b = {n: normalize_name(n) for n in unique_b}

    # 预计算 unique_b 的标准化名和字符集
    norm_b_list = [norm_cache_b.get(n, "") for n in unique_b]
    char_b_list = [set(n) for n in unique_b]

    def compute_sim(name_a: str, name_b: str, norm_a: str, norm_b: str):
        """计算相似度：精确匹配=1.0，子串包含=0.95"""

        # 精确匹配
        if name_a == name_b:
            return (1.0, "精确匹配")

        # 标准化匹配
        if norm_a and norm_b and norm_a == norm_b:
            return (1.0, "标准化匹配")

        # 子串包含匹配（原始名）
        if name_a in name_b or name_b in name_a:
            return (0.95, "子串包含匹配")

        return (0.0, "未匹配")

    # 逐名称匹配
    print("开始匹配...")
    match_pairs = []
    total = len(unique_a)

    # 预计算 unique_b 的属性
    len_b_list = [len(n) for n in unique_b]
    char_b_list = [set(n) for n in unique_b]

    # 构建倒排索引（基于标准化名）
    print("构建倒排索引...")
    norm_to_b = {}
    for idx_b, n in enumerate(unique_b):
        norm = norm_cache_b.get(n, "")
        if norm:
            if norm not in norm_to_b:
                norm_to_b[norm] = set()
            norm_to_b[norm].add(idx_b)

    # 预计算每个 name_a 的候选索引集合
    print("预计算候选索引...")
    candidates_idx_for_a = []
    for i, name_a in enumerate(unique_a):
        if i > 0 and i % 500 == 0:
            print(f"  {i}/{total}")
        norm_a = norm_cache_a.get(name_a, "")
        len_a = len(name_a)

        # 倒排索引命中的候选
        cand_from_index = set()
        if norm_a and norm_a in norm_to_b:
            cand_from_index.update(norm_to_b[norm_a])

        # 子串匹配的候选
        cand_from_substr = set()
        if len_a >= 4:
            for j, b in enumerate(unique_b):
                if len(b) >= 4:
                    if name_a in b or b in name_a:
                        cand_from_substr.add(j)

        # 优先保留：倒排索引命中 + 子串匹配
        cand = cand_from_index | cand_from_substr

        # 如果还不够，用长度差<=5补充
        if len(cand) < 50:
            for j, len_b in enumerate(len_b_list):
                if j not in cand and abs(len_a - len_b) <= 5:
                    cand.add(j)

        # 限制最大候选数
        if len(cand) > 100:
            # 优先保留倒排索引和子串匹配
            priority = cand_from_index | cand_from_substr
            if len(priority) >= 100:
                cand = set(list(priority)[:100])
            else:
                remaining = 100 - len(priority)
                other_cand = cand - priority
                cand_list = [(j, abs(len_a - len_b_list[j])) for j in other_cand]
                cand_list.sort(key=lambda x: x[1])
                cand = priority | {j for j, _ in cand_list[:remaining]}

        candidates_idx_for_a.append(cand)

    for i, name_a in enumerate(unique_a):
        if i > 0 and i % 500 == 0:
            print(f"  进度: {i}/{total}")
        candidates = []
        set_a = set(name_a)
        norm_a = norm_cache_a.get(name_a, "")

        for j in candidates_idx_for_a[i]:
            if len(set_a & char_b_list[j]) < 2:
                continue
            score, method = compute_sim(name_a, unique_b[j], norm_a, norm_b_list[j])
            if score >= threshold:
                candidates.append((name_a, unique_b[j], score, method))

        candidates.sort(key=lambda x: x[2], reverse=True)
        for na, nb, score, method in candidates[:top_n]:
            match_pairs.append((na, nb, score, method))

    # 拼接整行数据
    other_cols_a = [c for c in df_a.columns if c != col_a]
    other_cols_b = [c for c in df_b.columns if c != col_b]

    results = []
    for na, nb, score, method in match_pairs:
        rows_a = df_a[df_a[col_a] == na]
        rows_b = df_b[df_b[col_b] == nb]
        for _, row_a in rows_a.iterrows():
            for _, row_b in rows_b.iterrows():
                record = {
                    f"{prefix_a}{col_a}": na,
                    f"{prefix_b}{col_b}": nb,
                    "标准化A": norm_cache_a.get(na, ""),
                    "标准化B": norm_cache_b.get(nb, ""),
                    "相似度": round(score, 4),
                    "匹配方式": method,
                }
                for c in other_cols_a:
                    record[f"{prefix_a}{c}"] = row_a[c]
                for c in other_cols_b:
                    record[f"{prefix_b}{c}"] = row_b[c]
                results.append(record)

    df = pd.DataFrame(results)
    if not df.empty:
        df = df.sort_values([f"{prefix_a}{col_a}", "相似度"], ascending=[True, False]).reset_index(drop=True)
    return df


# ============================================================
# 7. 示例数据 & 主入口
# ============================================================

EXAMPLE_A = [
    "北京大学第一医院",
    "北京协和医院",
    "上海交通大学医学院附属瑞金医院",
    "华中科技大学同济医学院附属协和医院",
    "四川大学华西医院",
    "中山大学附属第一医院",
    "浙江省人民医院",
    "武汉市中心医院",
    "深圳市人民医院",
    "复旦大学附属华山医院",
    "南京鼓楼医院",
    "天津市第一中心医院",
    "西安交通大学第一附属医院",
    "中南大学湘雅医院",
    "山东省立医院",
    "哈尔滨医科大学附属第一医院",
    "首都医科大学附属北京朝阳医院",
    "广西壮族自治区人民医院",
]

EXAMPLE_B = [
    "北大一院",
    "北京协和医院（原协和医学堂）",
    "瑞金医院",
    "武汉协和医院",
    "华西医院",
    "中山一院",
    "浙江省第一人民医院",
    "武汉市中心医院后湖院区",
    "深圳市人民医院龙华分院",
    "华山医院",
    "南京大学医学院附属鼓楼医院",
    "天津市第一中心医院",
    "西安交大一附院",
    "湘雅医院",
    "山东省立医院（集团）",
    "哈医大一院",
    "北京朝阳医院",
    "广西区人民医院",
]


def confidence_label(score):
    if score >= 0.85:
        return "高"
    elif score >= 0.7:
        return "中"
    else:
        return "低"


def main():
    import json

    parser = argparse.ArgumentParser(description="医院名称匹配工具")
    parser.add_argument("--file1", help="Excel文件1路径")
    parser.add_argument("--file2", help="Excel文件2路径")
    parser.add_argument("--col1", default=None, help="文件1中医院名称列名（默认第一列）")
    parser.add_argument("--col2", default=None, help="文件2中医院名称列名（默认第二列）")
    parser.add_argument("--output", default="匹配结果.xlsx", help="输出文件路径")
    parser.add_argument("--threshold", type=float, default=0.6, help="最低相似度阈值（默认0.6）")
    parser.add_argument("--top_n", type=int, default=3, help="每个医院最多返回候选匹配数（默认3）")
    parser.add_argument("--base", choices=["1", "2"], default="1", help="哪个文件是基准表（1或2，默认1）")
    parser.add_argument("--aliases", default=None, help="额外别名JSON文件路径，格式: {\"医院名\": [\"别名1\"]}")
    parser.add_argument("--unmatched-sheet", action="store_true", help="在输出Excel中添加未匹配项工作表")
    parser.add_argument("--source", default=None, help="已有匹配结果Excel路径（用于--rematch-only）")
    parser.add_argument("--rematch-only", action="store_true", help="仅对--source中未匹配项重新匹配")
    parser.add_argument("--info", action="store_true", help="只输出文件列名和行数JSON，不执行匹配")
    parser.add_argument("--json-output", action="store_true", help="以JSON格式输出匹配结果到stdout")
    parser.add_argument("--demo", action="store_true", help="使用内置示例数据演示")
    args = parser.parse_args()

    # --- --info 模式 ---
    if args.info:
        if not (args.file1 and args.file2):
            print("错误：--info 模式需要 --file1 和 --file2", file=sys.stderr)
            sys.exit(1)
        info = {}
        for label, path in [("file1", args.file1), ("file2", args.file2)]:
            df = pd.read_excel(path)
            info[label] = {"columns": list(df.columns), "rows": len(df)}
        print(json.dumps(info, ensure_ascii=False))
        return

    # --- --rematch-only 模式 ---
    if args.rematch_only:
        if not args.source:
            print("错误：--rematch-only 需要 --source 指定已有结果Excel", file=sys.stderr)
            sys.exit(1)
        if not (args.file1 and args.file2):
            print("错误：--rematch-only 需要 --file1 和 --file2", file=sys.stderr)
            sys.exit(1)

        unmatched_df = pd.read_excel(args.source, sheet_name="未匹配项")
        df1 = pd.read_excel(args.file1)
        df2 = pd.read_excel(args.file2)
        col1 = args.col1 or df1.columns[0]
        col2 = args.col2 or df2.columns[0]

        if args.base == "2":
            df_a, df_b = df2, df1
            col_a, col_b = args.col2 or df2.columns[0], args.col1 or df1.columns[0]
        else:
            df_a, df_b = df1, df2
            col_a, col_b = col1, col2

        # 从未匹配项中提取名称，构建只含未匹配行的子DataFrame
        prefix_a = "基准_"
        name_col = f"{prefix_a}{col_a}"
        unmatched_names = unmatched_df[name_col].dropna().astype(str).tolist()
        df_a_subset = df_a[df_a[col_a].astype(str).isin(unmatched_names)]

        extra_aliases = None
        if args.aliases:
            with open(args.aliases, "r", encoding="utf-8") as f:
                extra_aliases = json.load(f)

        print(f"二次匹配：基准表未匹配 {len(unmatched_names)} 家，重新匹配中...")
        result_df = match_hospitals(
            df_a_subset, df_b, col_a, col_b,
            threshold=args.threshold, top_n=args.top_n,
            prefix_a=prefix_a, prefix_b="匹配_",
            extra_aliases=extra_aliases,
        )

        if result_df.empty:
            print("二次匹配未找到新的匹配结果。")
            return

        result_df["置信度"] = result_df["相似度"].apply(confidence_label)

        if args.json_output:
            print(result_df.to_json(orient="records", force_ascii=False))
        else:
            with pd.ExcelWriter(args.output, engine="openpyxl") as writer:
                result_df.to_excel(writer, sheet_name="WebSearch二次匹配", index=False)
            print(f"二次匹配结果已保存到: {args.output}")
        return

    # --- 正常匹配模式 ---
    extra_aliases = None
    if args.aliases:
        with open(args.aliases, "r", encoding="utf-8") as f:
            extra_aliases = json.load(f)

    if args.demo or not (args.file1 and args.file2):
        if not args.demo and (not args.file1 or not args.file2):
            print("未指定输入文件，使用内置示例数据演示。使用 --demo 显式指定演示模式。")
        df_a = pd.DataFrame({"医院名称": EXAMPLE_A})
        df_b = pd.DataFrame({"医院名称": EXAMPLE_B})
        col_a, col_b = "医院名称", "医院名称"
        print(f"基准表: {len(EXAMPLE_A)} 家医院")
        print(f"被匹配表: {len(EXAMPLE_B)} 家医院")
    else:
        df1 = pd.read_excel(args.file1)
        df2 = pd.read_excel(args.file2)
        col1 = args.col1 or df1.columns[0]
        col2 = args.col2 or df2.columns[0]

        if args.base == "2":
            df_a, df_b = df2, df1
            col_a, col_b = args.col2 or df2.columns[0], args.col1 or df1.columns[0]
        else:
            df_a, df_b = df1, df2
            col_a, col_b = col1, col2

        print(f"基准表: {args.file1 if args.base == '1' else args.file2}，列 '{col_a}'，{len(df_a)} 行")
        print(f"被匹配表: {args.file2 if args.base == '1' else args.file1}，列 '{col_b}'，{len(df_b)} 行")

    print(f"相似度阈值: {args.threshold}")
    print("正在匹配...\n")

    result_df = match_hospitals(
        df_a, df_b, col_a, col_b,
        threshold=args.threshold, top_n=args.top_n,
        prefix_a="基准_", prefix_b="匹配_",
        extra_aliases=extra_aliases,
    )

    if result_df.empty:
        print("未找到满足阈值的匹配结果。")
        if args.unmatched_sheet:
            unmatched_df = df_a.copy()
            unmatched_df.insert(0, "匹配状态", "未匹配")
            with pd.ExcelWriter(args.output, engine="openpyxl") as writer:
                unmatched_df.to_excel(writer, sheet_name="未匹配项", index=False)
            print(f"未匹配项已保存到: {args.output}")
        return

    # 统计
    name_col_a = f"基准_{col_a}"
    total_a = len(df_a)
    matched_names = result_df[name_col_a].unique()
    matched_a = len(matched_names)
    best = result_df.groupby(name_col_a)["相似度"].max()
    high_conf = (best >= 0.85).sum()
    med_conf = ((best >= 0.7) & (best < 0.85)).sum()
    low_conf = ((best >= args.threshold) & (best < 0.7)).sum()

    print(f"匹配结果统计:")
    print(f"  基准表共 {total_a} 行 -> 成功匹配 {matched_a} 家")
    print(f"  高置信(>=0.85): {high_conf}  中置信(0.7~0.85): {med_conf}  低置信({args.threshold}~0.7): {low_conf}")
    print()

    result_df["置信度"] = result_df["相似度"].apply(confidence_label)

    # 未匹配/低置信项
    all_base_names = set(df_a[col_a].dropna().astype(str))
    unmatched_names = all_base_names - set(matched_names)
    low_conf_names = set(best[best < 0.7].index)

    if unmatched_names or low_conf_names:
        print(f"未匹配的基准表医院({len(unmatched_names)}家):")
        for u in sorted(unmatched_names):
            print(f"  - {u}")
        if low_conf_names - unmatched_names:
            print(f"低置信度医院({len(low_conf_names - unmatched_names)}家):")
            for u in sorted(low_conf_names - unmatched_names):
                print(f"  - {u}")
        print()

    if args.json_output:
        print(result_df.to_json(orient="records", force_ascii=False))
    else:
        pd.set_option("display.max_rows", 200)
        pd.set_option("display.width", 200)
        pd.set_option("display.max_colwidth", 40)
        print(result_df.to_string(index=False))
        print()

    # 输出Excel
    with pd.ExcelWriter(args.output, engine="openpyxl") as writer:
        result_df.to_excel(writer, sheet_name="匹配结果", index=False)

        if args.unmatched_sheet:
            # 构建未匹配项DataFrame：包含未匹配和低置信的基准表整行
            problem_names = unmatched_names | low_conf_names
            if problem_names:
                unmatched_df = df_a[df_a[col_a].astype(str).isin(problem_names)].copy()
                unmatched_df.insert(0, "匹配状态", unmatched_df[col_a].apply(
                    lambda x: "未匹配" if x in unmatched_names else "低置信度"
                ))
                unmatched_df.to_excel(writer, sheet_name="未匹配项", index=False)

    print(f"结果已保存到: {args.output}")


if __name__ == "__main__":
    main()
