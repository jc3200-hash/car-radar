"""车况判定：读卖家描述，提取风险点。

有 Claude API Key 时用 LLM；否则（或调用失败时）走 rules.py 的本地规则。
"""
import logging
import re

from pydantic import BaseModel

from app import llm
from app.condition import rules
from app.schemas import ConditionReport, Listing, RiskPoint

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """你是帮美国二手车买家看车的检查顾问，熟悉老款奔驰等欧洲车。
用户会给你一台车的基本信息和卖家在拍卖网站（Bring a Trailer、Cars & Bids 等）写的英文描述。

请从描述中提取影响购买决策的车况信息，每条归入一个类别：
- rust：锈蚀、腐蚀、车辆长期所在地区的气候（是否撒盐）
- accident：事故、产权状态（clean / salvage / rebuilt）、补漆钣金
- modification：非原厂改装，特别注意会影响排放检测或可靠性的改装
- maintenance：保养记录是否完整、做过哪些关键维修
- other：故障灯、漏油、异响、里程存疑等

severity 取值：good（加分项，例如有完整记录、一手车、已处理过已知通病）、low、medium、high。

要求：
- finding 用简体中文，一句话说清结论。
- evidence 必须是描述中的英文原句，逐字引用，不要改写或翻译；描述里没有依据的内容不要写。
- questions_to_ask：描述没覆盖、但买家应该向卖家追问的关键问题（中文，最多 5 条）。
- summary：两三句中文总结这台车的车况风险。"""


class _LLMOutput(BaseModel):
    summary: str
    risk_points: list[RiskPoint]
    questions_to_ask: list[str]


def _normalize(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


class ConditionAnalyzer:
    def analyze(self, listing: Listing) -> ConditionReport:
        text = (listing.description or "").strip()
        if not text:
            return ConditionReport(summary="没有卖家描述，无法判断车况。", engine="none",
                                   questions_to_ask=list(rules.QUESTIONS.values()))

        if llm.is_available():
            try:
                return self._analyze_llm(listing, text)
            except llm.LLMError as e:
                log.warning("LLM 车况分析失败，改用本地规则：%s", e)
                report = rules.extract(text)
                report.engine_note = f"Claude 调用失败（{e}），已改用本地规则"
                return report

        report = rules.extract(text)
        report.engine_note = "未配置 ANTHROPIC_API_KEY，使用本地关键词规则"
        return report

    def _analyze_llm(self, listing: Listing, text: str) -> ConditionReport:
        car = f"{listing.year or ''} {listing.make} {listing.model} ({listing.chassis or '底盘未知'})"
        if listing.mileage:
            car += f"，{listing.mileage:,} 英里"
        out = llm.parse(SYSTEM_PROMPT, f"车辆：{car}\n\n卖家描述：\n{text}", _LLMOutput)

        # 防幻觉：evidence 必须能在原文里找到，找不到就去掉引用
        normalized = _normalize(text)
        for p in out.risk_points:
            if p.evidence and _normalize(p.evidence) not in normalized:
                p.evidence = None

        points = sorted(out.risk_points, key=lambda p: rules.SEVERITY_ORDER[p.severity])
        return ConditionReport(summary=out.summary, risk_points=points,
                               questions_to_ask=out.questions_to_ask[:5], engine="llm")

    def analyze_images(self, image_urls: list[str]) -> ConditionReport:
        """第二阶段：看图找锈蚀、漆面色差、底盘状况等。"""
        # TODO: 多模态 LLM，重点关注轮拱、门槛、千斤顶支撑点、底盘照片
        raise NotImplementedError
