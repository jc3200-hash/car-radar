"""前后端共享的数据结构（对应 REST API 的请求 / 响应体）。

前端 src/mock/analysis.js 里的假数据与这里的结构保持一致。
"""
from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field

Severity = Literal["low", "medium", "high"]


# ---------- 请求 ----------
class AnalyzeRequest(BaseModel):
    """两种输入方式二选一：挂牌链接，或手动填写年份/里程/价格。"""

    listing_url: Optional[str] = None
    make: str = "Mercedes-Benz"
    model: str = "E350"
    chassis: str = "W211"
    year: Optional[int] = Field(None, ge=1950, le=2100)
    mileage: Optional[int] = Field(None, ge=0)
    price: Optional[int] = Field(None, ge=0)
    description: Optional[str] = None  # 手动输入时可粘贴卖家描述


# ---------- 采集 ----------
class Listing(BaseModel):
    """一条车辆挂牌 / 成交记录。"""

    source: Literal["bring_a_trailer", "cars_and_bids", "manual"]
    url: Optional[str] = None
    title: Optional[str] = None
    make: str
    model: str
    chassis: Optional[str] = None
    year: Optional[int] = None
    mileage: Optional[int] = None
    price: Optional[int] = None  # 挂牌价或成交价（USD）
    sold: bool = False
    sold_date: Optional[date] = None
    description: Optional[str] = None
    image_urls: list[str] = []


# ---------- 价格 ----------
class Comparable(BaseModel):
    title: str
    year: int
    mileage: int
    sold_price: int
    sold_date: date
    source: str
    url: Optional[str] = None


class PriceAssessment(BaseModel):
    verdict: Literal["below", "fair", "above", "unknown"]
    asking_price: Optional[int]
    median_price: Optional[int]
    delta_pct: Optional[float]  # (asking - median) / median * 100
    sample_size: int
    group_label: str  # 例如 "2007–2008 · 60k–90k mi"
    comparables: list[Comparable] = []


# ---------- 车况 ----------
# 分析引擎：llm = Claude；rules = 本地规则（未配置 API Key 或 LLM 调用失败时）；none = 没有描述可分析
Engine = Literal["llm", "rules", "none"]


class RiskPoint(BaseModel):
    category: Literal["rust", "accident", "modification", "maintenance", "other"]
    severity: Literal["good", "low", "medium", "high"]  # good = 加分项
    finding: str                                         # 中文结论
    evidence: Optional[str] = None                       # 卖家描述原句（英文原文）


class ConditionRequest(BaseModel):
    make: str
    model: str
    year: int
    mileage: Optional[int] = Field(None, ge=0)
    description: str = Field(..., max_length=20_000)


class ConditionReport(BaseModel):
    summary: str
    risk_points: list[RiskPoint] = []
    questions_to_ask: list[str] = []  # 描述没覆盖到、建议向卖家追问的问题
    engine: Engine = "rules"
    engine_note: Optional[str] = None


# ---------- 通病 ----------
class KnownIssue(BaseModel):
    id: str
    title: str
    component: str
    severity: Severity
    years_affected: str
    description: str
    symptoms: list[str] = []
    check_tips: list[str] = []
    typical_repair_cost: Optional[str] = None
    # 与卖家描述交叉比对的结果
    status: Literal["addressed", "mentioned", "unknown"] = "unknown"
    evidence: Optional[str] = None


class KnownIssuesRequest(BaseModel):
    make: str
    model: str
    year: int
    description: Optional[str] = Field(None, max_length=20_000)


class KnownIssuesReport(BaseModel):
    chassis: str
    model: str
    year: Optional[int]
    summary: str = ""
    issues: list[KnownIssue] = []
    engine: Engine = "rules"
    engine_note: Optional[str] = None


# ---------- 支持的车型目录 ----------
class VehicleOption(BaseModel):
    make: str
    model: str
    chassis: str
    years: list[int]


class ResolvedVehicle(BaseModel):
    """由 make + model + year 唯一确定的一台车型。"""

    make: str
    model: str
    year: int
    chassis: str
    generation: str  # 例如 "W211 改款 (2007–2009)"


# ---------- 价格分析面板 ----------
class PricingRequest(BaseModel):
    make: str
    model: str
    year: int
    mileage: Optional[int] = Field(None, ge=0)  # 可选：用户关注的里程
    price: Optional[int] = Field(None, ge=0)    # 可选：用户看到的挂牌价 / 心理价位


class SoldRecord(BaseModel):
    """价格表里的一行：一条已成交记录。"""

    id: str
    title: str
    year: int
    mileage: int
    sold_price: int
    sold_date: date
    source: str
    url: Optional[str] = None


class PriceStats(BaseModel):
    scope_label: str        # 统计口径，例如 "2009 款" 或 "2008–2010 款（样本不足，已放宽）"
    sample_size: int
    median: int
    p25: int
    p75: int
    min: int
    max: int
    median_mileage: int
    date_from: date
    date_to: date


class GroupStat(BaseModel):
    label: str
    count: int
    median: Optional[int] = None
    min: Optional[int] = None
    max: Optional[int] = None
    is_target: bool = False  # 是否为用户所选的那一组


class PriceVerdict(BaseModel):
    asking_price: int
    delta_pct: float        # 相对中位数的偏差
    percentile: int         # 比多少 % 的成交价高
    verdict: Literal["below", "fair", "above"]


class Highlight(BaseModel):
    reason: Literal["closest", "typical", "lowest", "highest", "recent", "low_mileage"]
    label: str
    record: SoldRecord


class PricingReport(BaseModel):
    vehicle: ResolvedVehicle
    stats: Optional[PriceStats]        # 没有任何成交样本时为 None
    verdict: Optional[PriceVerdict]    # 用户填写了价格才有
    by_year: list[GroupStat]
    by_mileage: list[GroupStat]
    highlights: list[Highlight]        # "你可能想咨询的个例"
    records: list[SoldRecord]          # 统计口径内的全部成交
    sources: list[str]
    is_mock: bool = True


# ---------- 汇总响应 ----------
class AnalyzeResponse(BaseModel):
    listing: Listing
    price: PriceAssessment
    condition: ConditionReport
    known_issues: KnownIssuesReport
    is_mock: bool = True
