"""价格比较：纯统计，不使用 AI。"""
import statistics
from collections.abc import Callable

from app.mock import data as mock
from app.schemas import (
    GroupStat,
    Highlight,
    Listing,
    PriceAssessment,
    PriceStats,
    PriceVerdict,
    PricingReport,
    ResolvedVehicle,
    SoldRecord,
)

# 高于/低于中位数多少算"偏高/偏低"
FAIR_BAND_PCT = 10.0
# 同年份样本少于这个数时，放宽到 ±1 年
MIN_SAMPLE = 5
# 里程分组（英里）：(下限, 上限, 标签)
MILEAGE_BUCKETS = [
    (0, 50_000, "< 50k mi"),
    (50_000, 80_000, "50k–80k mi"),
    (80_000, 110_000, "80k–110k mi"),
    (110_000, 140_000, "110k–140k mi"),
    (140_000, None, "140k+ mi"),
]


class PriceEvaluator:
    def build_report(
        self,
        vehicle: ResolvedVehicle,
        listings: list[Listing],
        sources: list[str],
        mileage: int | None = None,
        price: int | None = None,
    ) -> PricingReport:
        """价格分析面板的完整数据：统计、分组表、个例、明细。"""
        all_records = [_to_record(l) for l in listings if l.sold and l.price and l.year and l.mileage]
        records, scope_label = self._scope(all_records, vehicle.year)

        stats = _stats(records, scope_label) if records else None
        return PricingReport(
            vehicle=vehicle,
            stats=stats,
            verdict=_verdict(records, stats.median, price) if stats and price else None,
            by_year=_group(all_records, key=lambda r: str(r.year),
                           order=sorted({str(r.year) for r in all_records}),
                           target=str(vehicle.year)),
            by_mileage=_group(records, key=_mileage_label,
                              order=[b[2] for b in MILEAGE_BUCKETS],
                              target=_mileage_label_for(mileage) if mileage is not None else None),
            highlights=_highlights(records, mileage),
            records=sorted(records, key=lambda r: r.sold_date, reverse=True),
            sources=sources,
        )

    @staticmethod
    def _scope(records: list[SoldRecord], year: int) -> tuple[list[SoldRecord], str]:
        same_year = [r for r in records if r.year == year]
        if len(same_year) >= MIN_SAMPLE:
            return same_year, f"{year} 款"
        widened = [r for r in records if abs(r.year - year) <= 1]
        years = sorted({r.year for r in widened}) or [year]
        return widened, f"{years[0]}–{years[-1]} 款（{year} 款样本不足，已放宽 ±1 年）"

    def evaluate(self, listing: Listing) -> PriceAssessment:
        """单台车的价格评估（/api/analyze 使用）。"""
        # TODO: 复用 build_report 的逻辑
        return mock.price_assessment(listing)

    def find_comparables(self, listing: Listing) -> list[Listing]:
        """从 SQLite sold_listings 取同车型的成交记录。"""
        # TODO: 调用 app.db 查询，替代每次实时抓取
        raise NotImplementedError


def _to_record(l: Listing) -> SoldRecord:
    return SoldRecord(
        id=l.url or f"{l.source}:{l.title}:{l.sold_date}:{l.mileage}",
        title=l.title or f"{l.year} {l.make} {l.model}",
        year=l.year, mileage=l.mileage, sold_price=l.price,
        sold_date=l.sold_date, source=l.source, url=l.url,
    )


def _quartiles(prices: list[int]) -> tuple[int, int]:
    if len(prices) < 2:
        return prices[0], prices[0]
    q = statistics.quantiles(prices, n=4, method="inclusive")
    return round(q[0]), round(q[2])


def _stats(records: list[SoldRecord], scope_label: str) -> PriceStats:
    prices = [r.sold_price for r in records]
    p25, p75 = _quartiles(prices)
    dates = [r.sold_date for r in records]
    return PriceStats(
        scope_label=scope_label,
        sample_size=len(records),
        median=round(statistics.median(prices)),
        p25=p25, p75=p75,
        min=min(prices), max=max(prices),
        median_mileage=round(statistics.median(r.mileage for r in records)),
        date_from=min(dates), date_to=max(dates),
    )


def _verdict(records: list[SoldRecord], median: int, price: int) -> PriceVerdict:
    delta = (price - median) / median * 100
    below = sum(1 for r in records if r.sold_price < price)
    if delta > FAIR_BAND_PCT:
        verdict = "above"
    elif delta < -FAIR_BAND_PCT:
        verdict = "below"
    else:
        verdict = "fair"
    return PriceVerdict(asking_price=price, delta_pct=round(delta, 1),
                        percentile=round(below / len(records) * 100), verdict=verdict)


def _mileage_label_for(mileage: int) -> str:
    for low, high, label in MILEAGE_BUCKETS:
        if mileage >= low and (high is None or mileage < high):
            return label
    return MILEAGE_BUCKETS[-1][2]


def _mileage_label(r: SoldRecord) -> str:
    return _mileage_label_for(r.mileage)


def _group(records: list[SoldRecord], key: Callable[[SoldRecord], str],
           order: list[str], target: str | None) -> list[GroupStat]:
    groups: dict[str, list[int]] = {label: [] for label in order}
    for r in records:
        groups.setdefault(key(r), []).append(r.sold_price)
    return [
        GroupStat(label=label, count=len(prices),
                  median=round(statistics.median(prices)) if prices else None,
                  min=min(prices, default=None), max=max(prices, default=None),
                  is_target=label == target)
        for label, prices in groups.items()
    ]


def _highlights(records: list[SoldRecord], mileage: int | None) -> list[Highlight]:
    """挑出值得点开看的个例，同一台车只出现一次。"""
    if not records:
        return []
    median = statistics.median(r.sold_price for r in records)
    picks: list[tuple[str, str, SoldRecord]] = []
    if mileage is not None:
        picks.append(("closest", "里程最接近你的目标",
                      min(records, key=lambda r: abs(r.mileage - mileage))))
    else:
        picks.append(("typical", "最接近中位数的典型成交",
                      min(records, key=lambda r: abs(r.sold_price - median))))
    picks += [
        ("recent", "最近一笔成交", max(records, key=lambda r: r.sold_date)),
        ("lowest", "最低成交价，值得看为什么便宜", min(records, key=lambda r: r.sold_price)),
        ("highest", "最高成交价，值得看贵在哪里", max(records, key=lambda r: r.sold_price)),
        ("low_mileage", "里程最低", min(records, key=lambda r: r.mileage)),
    ]
    seen, out = set(), []
    for reason, label, rec in picks:
        if rec.id not in seen:
            seen.add(rec.id)
            out.append(Highlight(reason=reason, label=label, record=rec))
    return out
