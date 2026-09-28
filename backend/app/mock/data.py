"""假数据。各模块实现真实逻辑后，逐个移除对这里的引用。

注意：所有数字（成交价、维修费用等）均为示意，不代表真实市场行情。
"""
import random
from datetime import date, timedelta

from app.schemas import Comparable, Listing, PriceAssessment

# 模拟一段 Bring a Trailer 风格的卖家描述（虚构），用于车况 / 通病面板的「填入示例描述」
SAMPLE_DESCRIPTION = """This 2007 Mercedes-Benz E350 sedan is finished in Obsidian Black over Ash leather and shows 86k miles.
The car was sold new in Illinois and spent its early life in the Midwest before moving to Arizona in 2015.
The seller reports a clean Carfax with no accidents, though the front bumper cover was refinished to address rock chips.
Maintenance records from 2012 onward are included, and the balance shaft was replaced by an independent Mercedes specialist in 2019 at 61k miles.
Work in 2023 included a transmission fluid service and replacement of the front thrust arm bushings.
Some surface rust is visible on the rear subframe and exhaust hangers in the underside photos.
The intake manifold has not been replaced, and the check engine light is currently illuminated for code P2004.
Aftermarket 18" wheels were installed by the previous owner; the original wheels are not included.
The seller notes a minor oil seep from the cam magnet connectors."""


def listing_from_url(url: str, source: str) -> Listing:
    return Listing(
        source=source,
        url=url,
        title="2007 Mercedes-Benz E350 Sedan (MOCK)",
        make="Mercedes-Benz",
        model="E350",
        chassis="W211",
        year=2007,
        mileage=86_000,
        price=11_500,
        description=SAMPLE_DESCRIPTION,
    )


# 示意基准价（按年份），不是真实行情
_BASE_PRICE = {2006: 7_800, 2007: 9_200, 2008: 10_600, 2009: 12_400}
_VARIANTS = ["Sedan", "Sedan", "Sedan", "4MATIC Sedan", "4MATIC Wagon"]


def sold_listings(source: str, make: str, model: str, chassis: str | None, per_year: int = 6) -> list[Listing]:
    """为 scraper.fetch_sold_listings 生成确定性的假成交记录。"""
    rng = random.Random(f"{source}-{make}-{model}")
    out = []
    for year, base in _BASE_PRICE.items():
        for i in range(per_year):
            mileage = rng.randrange(28_000, 165_000, 1_000)
            variant = rng.choice(_VARIANTS)
            price = base - (mileage - 85_000) * 0.045
            if "Wagon" in variant:
                price *= 1.25  # 旅行版在拍卖站溢价明显（示意）
            price *= rng.uniform(0.82, 1.18)
            sold = date(2026, 9, 1) - timedelta(days=rng.randrange(0, 720))
            out.append(Listing(
                source=source,
                url=None,  # mock 记录没有真实链接
                title=f"{year} {make} {model} {variant}",
                make=make, model=model, chassis=chassis,
                year=year, mileage=mileage,
                price=int(round(max(price, 3_000), -2)),
                sold=True, sold_date=sold,
            ))
    return out


def price_assessment(listing: Listing) -> PriceAssessment:
    comps = [
        Comparable(title="2007 Mercedes-Benz E350", year=2007, mileage=72_000, sold_price=10_800,
                   sold_date=date(2026, 5, 14), source="bring_a_trailer"),
        Comparable(title="2008 Mercedes-Benz E350", year=2008, mileage=85_000, sold_price=9_600,
                   sold_date=date(2026, 3, 2), source="cars_and_bids"),
        Comparable(title="2007 Mercedes-Benz E350 4Matic", year=2007, mileage=64_000, sold_price=12_250,
                   sold_date=date(2026, 7, 21), source="bring_a_trailer"),
        Comparable(title="2008 Mercedes-Benz E350", year=2008, mileage=90_000, sold_price=8_900,
                   sold_date=date(2026, 1, 9), source="cars_and_bids"),
        Comparable(title="2007 Mercedes-Benz E350", year=2007, mileage=81_000, sold_price=10_100,
                   sold_date=date(2026, 8, 30), source="bring_a_trailer"),
    ]
    median = 10_100
    asking = listing.price
    delta = round((asking - median) / median * 100, 1) if asking else None
    if delta is None:
        verdict = "unknown"
    elif delta > 10:
        verdict = "above"
    elif delta < -10:
        verdict = "below"
    else:
        verdict = "fair"
    return PriceAssessment(
        verdict=verdict,
        asking_price=asking,
        median_price=median,
        delta_pct=delta,
        sample_size=len(comps),
        group_label="2007–2008 · 60k–90k mi",
        comparables=comps,
    )


