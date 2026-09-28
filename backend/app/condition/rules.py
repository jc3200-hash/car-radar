"""本地规则引擎：没有 LLM 时，用关键词从卖家描述（英文）里提取风险点。

每条规则 = (类别, 严重度, 正则, 中文结论)。
同一句话里如果命中了某类别的"加分"规则（如 "no rust"），就不再报该类别的风险规则，
用来处理最常见的否定写法。
"""
import re

from app.schemas import ConditionReport, RiskPoint

Rule = tuple[str, str, str, str]

GOOD_RULES: list[Rule] = [
    ("rust", "good", r"\b(rust[- ]free|no (visible )?rust|free of rust|zero rust|never seen (snow|winter))", "卖家称无锈"),
    ("rust", "good", r"\b(california|arizona|nevada|new mexico|texas|florida)[- ](car|owned|registered|vehicle|since new)", "长期在不撒盐地区使用"),
    ("accident", "good", r"\b(no (reported )?accidents?|accident[- ]free|clean (carfax|autocheck)|clean (history|title))", "无事故记录 / 产权干净"),
    ("accident", "good", r"\b(original paint|factory paint)", "原厂漆"),
    ("modification", "good", r"\b(unmodified|bone stock|completely stock|remains stock|factory original|all original)", "保持原厂状态"),
    ("maintenance", "good", r"(?<!no )(?<!without )(?<!unknown )\b(service records?|maintenance records?|service history|receipts|documented|dealer[- ](maintained|serviced)|records? (from|since|dating))", "有保养记录"),
    ("other", "good", r"\b(one|1|single)[- ]owner", "一手车"),
    ("other", "good", r"\bno (oil )?leaks", "卖家称无漏油"),
    ("other", "good", r"\bno (warning|check engine|dash) lights?", "卖家称无故障灯"),
]

RISK_RULES: list[Rule] = [
    # 锈蚀
    ("rust", "high", r"\b(rust[- ]?through|rot(ted|ting)?\b|perforat\w*|holes? in the (floor|frame|rocker))", "有锈穿 / 结构性锈蚀"),
    ("rust", "medium", r"\b(surface rust|light rust|minor rust|some rust|rust spots?|rust\b|corrosion|oxidation|bubbl\w+)", "有锈蚀迹象"),
    ("rust", "medium", r"\b(rust belt|salted roads|new england|northeast|midwest|michigan|ohio|pennsylvania|new york)\b", "可能来自冬季撒盐地区"),
    # 事故
    ("accident", "high", r"\b(salvage|rebuilt|reconstructed|branded|flood)[- ]?(title|damage)?", "Salvage / Rebuilt 等品牌产权或水泡"),
    ("accident", "high", r"\b(frame damage|structural damage|airbags? deployed)", "结构性损伤 / 气囊弹出"),
    ("accident", "medium", r"\b(accident|collision|fender[- ]bender|damage reported|minor damage)", "有事故记录或提及事故"),
    ("accident", "medium", r"\b(repaint\w*|resprayed|refinished|paint ?work|body ?work)", "有补漆 / 钣金"),
    # 改装
    ("modification", "medium", r"\b(straight pipe|tuned|chipped|ecu (tune|flash|remap)|cat(alytic)?[- ]delete|egr delete)", "动力 / 排放相关改装，可能过不了排放检测"),
    ("modification", "low", r"\b(aftermarket|modified|modifications?|lowered|coilovers?|lowering springs|cold air intake|headers)", "有非原厂改装"),
    # 保养
    ("maintenance", "medium", r"\b(no (service )?records|records? (are )?(unknown|unavailable|lost)|unknown (service )?history)", "保养记录缺失"),
    ("maintenance", "medium", r"\b(overdue|due for|needs? (service|brakes|tires|work|attention))", "有待处理的保养项目"),
    # 其它
    ("other", "high", r"\b(check engine|cel\b|warning lights?|fault codes?|error codes?|limp mode|p0\d{3})", "有故障灯 / 故障码"),
    ("other", "high", r"\b(as[- ]is|project car|mechanic'?s special|not running|non[- ]running|does not run)", "按现状出售 / 需维修"),
    ("other", "high", r"\b(tmu|true mileage unknown|odometer (rollback|replaced|not working|discrepanc\w*)|mileage (unknown|discrepanc\w*))", "里程存疑"),
    ("other", "medium", r"\b(leak\w*|seep\w*|drip\w*)", "有漏油 / 漏液"),
    ("other", "medium", r"\b(noise|rattle|clunk\w*|knock\w*|whine|grind\w*|vibration)", "有异响 / 抖动"),
]

# 描述里完全没提到某类信息时，建议向卖家追问
QUESTIONS = {
    "rust": "描述没提到锈蚀：请卖家提供底盘、门槛、千斤顶支撑点、后轮拱的照片。",
    "accident": "描述没提到事故：要求提供 Carfax / AutoCheck 报告，并确认产权是否 clean title。",
    "maintenance": "描述没提到保养记录：询问是否有保养单据，尤其是变速箱油和火花塞的更换记录。",
}

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "good": 3}


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n+|\s+[•\-–]\s+", text)
    return [p.strip(" \t•-–") for p in parts if len(p.strip()) > 3]


# 在分号、", and/but/though"、以及 "and the/a/replacement..." 等处把一句话再切成分句，
# 避免 "no accidents, though the bumper was refinished" 这类一句话里正负信息互相遮盖
_CLAUSE_SPLIT = re.compile(
    r"\s*;\s*|,\s*(?=(?:and|but|though|although|while)\b)"
    r"|\s(?=(?:but|though|although)\s)"
    r"|\s(?=and\s+(?:the|a|an|its?|there|replacement|new)\b)")
_LEADING_CONJ = re.compile(r"^(and|but|though|although|while)\s+", re.I)


def split_clauses(text: str) -> list[str]:
    out = []
    for sentence in split_sentences(text):
        for clause in _CLAUSE_SPLIT.split(sentence):
            clause = _LEADING_CONJ.sub("", clause.strip(" ,.")).strip()
            if len(clause) > 3:
                out.append(clause)
    return out


def extract(text: str) -> ConditionReport:
    points: list[RiskPoint] = []
    seen: set[tuple[str, str]] = set()
    mentioned: set[str] = set()

    for sentence in split_clauses(text):
        lower = sentence.lower()
        good_categories = set()
        for category, severity, pattern, finding in GOOD_RULES:
            if re.search(pattern, lower):
                good_categories.add(category)
                mentioned.add(category)
                if (category, finding) not in seen:
                    seen.add((category, finding))
                    points.append(RiskPoint(category=category, severity=severity, finding=finding, evidence=sentence))
        for category, severity, pattern, finding in RISK_RULES:
            if category in good_categories:
                continue
            if re.search(pattern, lower):
                mentioned.add(category)
                if (category, finding) not in seen:
                    seen.add((category, finding))
                    points.append(RiskPoint(category=category, severity=severity, finding=finding, evidence=sentence))
                break  # 一句话只取最严重的一条风险，避免重复

    points.sort(key=lambda p: SEVERITY_ORDER[p.severity])
    return ConditionReport(
        summary=_summary(points),
        risk_points=points,
        questions_to_ask=[q for c, q in QUESTIONS.items() if c not in mentioned],
        engine="rules",
    )


def _summary(points: list[RiskPoint]) -> str:
    risks = [p for p in points if p.severity != "good"]
    goods = [p for p in points if p.severity == "good"]
    if not risks and not goods:
        return "描述中没有识别到明确的车况信息，建议向卖家索取更多细节。"
    high = sum(p.severity == "high" for p in risks)
    medium = sum(p.severity == "medium" for p in risks)
    head = f"识别到 {len(risks)} 个风险点（高 {high} / 中 {medium}），{len(goods)} 个加分项。"
    if high:
        return head + f"最需要关注：{risks[0].finding}。"
    if risks:
        return head + "没有发现高风险信号。"
    return head + "描述整体偏正面，但卖家描述不能代替 PPI（购前检查）。"
