from app.mock import data as mock
from app.schemas import Listing
from app.scraper.base import BaseScraper


class BringATrailerScraper(BaseScraper):
    source = "bring_a_trailer"
    domains = ("bringatrailer.com",)

    def fetch_listing(self, url: str) -> Listing:
        # TODO: 请求挂牌页，解析标题 / 年份 / 里程 / 当前出价或成交价 / 卖家描述 / 图片
        return mock.listing_from_url(url, source=self.source)

    def fetch_sold_listings(self, make: str, model: str, chassis: str | None = None) -> list[Listing]:
        # TODO: 遍历 BaT 车型结果页（如 W211 E350），只保留 "Sold for" 的记录，
        #       跳过 "Bid to" 流拍记录；注意限速和 robots.txt
        return mock.sold_listings(self.source, make, model, chassis)
