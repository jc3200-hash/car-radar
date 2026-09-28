"""最外层调度：把一次分析请求拆给四个模块，再汇总成一个响应。"""
from app import catalog
from app.condition.analyzer import ConditionAnalyzer
from app.knowledge.store import KnowledgeBase
from app.pricing.stats import PriceEvaluator
from app.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ConditionReport,
    ConditionRequest,
    KnownIssuesReport,
    KnownIssuesRequest,
    Listing,
    PricingReport,
    PricingRequest,
    ResolvedVehicle,
)
from app.scraper.registry import SCRAPERS, get_scraper_for_url


class UnsupportedVehicle(ValueError):
    pass


def _resolve(make: str, model: str, year: int) -> ResolvedVehicle:
    vehicle = catalog.resolve(make, model, year)
    if vehicle is None:
        raise UnsupportedVehicle(f"暂不支持 {year} {make} {model}")
    return vehicle


class CarRadarAgent:
    def __init__(self) -> None:
        self.knowledge = KnowledgeBase()
        self.condition = ConditionAnalyzer()
        self.pricing = PriceEvaluator()

    def run_condition(self, req: ConditionRequest) -> ConditionReport:
        """车况面板：读卖家描述，提取风险点。"""
        vehicle = _resolve(req.make, req.model, req.year)
        listing = Listing(source="manual", make=vehicle.make, model=vehicle.model, chassis=vehicle.chassis,
                          year=vehicle.year, mileage=req.mileage, description=req.description)
        return self.condition.analyze(listing)

    def run_known_issues(self, req: KnownIssuesRequest) -> KnownIssuesReport:
        """通病面板：检索该年份适用的通病，并与卖家描述（如有）交叉比对。"""
        vehicle = _resolve(req.make, req.model, req.year)
        return self.knowledge.query_known_issues(vehicle.chassis, vehicle.model, vehicle.year, req.description)

    def run_pricing(self, req: PricingRequest) -> PricingReport:
        """价格分析面板：确定车型 → 各站点抓成交记录 → 统计出表。"""
        vehicle = _resolve(req.make, req.model, req.year)

        # TODO: 先查 SQLite 缓存，数据过期才重新抓取；抓到的结果用 scraper.save() 入库
        # TODO: 多个站点并发抓取；某个站点失败时跳过并在 sources 里标注
        listings: list[Listing] = []
        for scraper in SCRAPERS:
            listings += scraper.fetch_sold_listings(vehicle.make, vehicle.model, vehicle.chassis)

        return self.pricing.build_report(
            vehicle, listings,
            sources=[s.source for s in SCRAPERS],
            mileage=req.mileage, price=req.price,
        )

    def analyze(self, req: AnalyzeRequest) -> AnalyzeResponse:
        listing = self._resolve_listing(req)

        # TODO: 三个子任务互相独立，后续可改为 asyncio.gather 并发执行
        price = self.pricing.evaluate(listing)
        condition = self.condition.analyze(listing)
        known_issues = self.knowledge.query_known_issues(
            chassis=listing.chassis or req.chassis,
            model=listing.model,
            year=listing.year,
            description=listing.description,
        )

        # TODO: 用 LLM 做跨模块推理，例如把车况风险点与已知通病交叉比对、
        #       生成一句总结性建议（"值得看 / 谨慎 / 不建议"）
        return AnalyzeResponse(
            listing=listing,
            price=price,
            condition=condition,
            known_issues=known_issues,
            is_mock=True,
        )

    def _resolve_listing(self, req: AnalyzeRequest) -> Listing:
        """有链接就交给对应 scraper 抓取挂牌详情，否则用手动输入构造 Listing。"""
        if req.listing_url:
            scraper = get_scraper_for_url(req.listing_url)
            listing = scraper.fetch_listing(req.listing_url)
            # 用户手动填写的字段优先覆盖抓取结果
            overrides = {k: v for k, v in
                         {"year": req.year, "mileage": req.mileage, "price": req.price}.items()
                         if v is not None}
            return listing.model_copy(update=overrides)

        return Listing(
            source="manual",
            make=req.make,
            model=req.model,
            chassis=req.chassis,
            year=req.year,
            mileage=req.mileage,
            price=req.price,
            description=req.description,
        )
