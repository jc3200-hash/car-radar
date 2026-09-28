from fastapi import APIRouter, HTTPException

from app import catalog, llm
from app.agent.orchestrator import CarRadarAgent, UnsupportedVehicle
from app.mock.data import SAMPLE_DESCRIPTION
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ConditionReport,
    ConditionRequest,
    KnownIssuesReport,
    KnownIssuesRequest,
    PricingReport,
    PricingRequest,
    VehicleOption,
)

router = APIRouter()
agent = CarRadarAgent()


@router.get("/health")
def health():
    return {"status": "ok", "llm": llm.is_available()}


@router.get("/vehicles", response_model=list[VehicleOption])
def vehicles() -> list[VehicleOption]:
    """前端下拉框用：支持的 make / model / 年份。"""
    return catalog.SUPPORTED


@router.get("/sample-description")
def sample_description():
    """车况面板的「填入示例描述」按钮用。"""
    return {"description": SAMPLE_DESCRIPTION}


@router.post("/pricing", response_model=PricingReport)
def pricing(req: PricingRequest) -> PricingReport:
    """① 价格分析：成交统计 + 分组表 + 值得咨询的个例。"""
    try:
        return agent.run_pricing(req)
    except UnsupportedVehicle as e:
        raise HTTPException(400, str(e))


@router.post("/condition", response_model=ConditionReport)
def condition(req: ConditionRequest) -> ConditionReport:
    """② 车况风险：从卖家描述提取风险点、加分项、建议追问的问题。"""
    try:
        return agent.run_condition(req)
    except UnsupportedVehicle as e:
        raise HTTPException(400, str(e))


@router.post("/known-issues", response_model=KnownIssuesReport)
def known_issues(req: KnownIssuesRequest) -> KnownIssuesReport:
    """③ 已知通病：知识库检索 + 与卖家描述交叉比对。"""
    try:
        return agent.run_known_issues(req)
    except UnsupportedVehicle as e:
        raise HTTPException(400, str(e))


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    """单台车一次性分析（挂牌链接入口，等数据采集做完后使用）。"""
    if not req.listing_url and req.year is None:
        raise HTTPException(400, "请提供 listing_url，或至少填写 year")
    return agent.analyze(req)


# TODO: POST /api/scrape  —— 手动触发一次成交数据采集（后台任务）
