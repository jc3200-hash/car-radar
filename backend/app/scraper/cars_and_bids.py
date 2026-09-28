from app.mock import data as mock
from app.schemas import Listing
from app.scraper.base import BaseScraper


class CarsAndBidsScraper(BaseScraper):
    source = "cars_and_bids"
    domains = ("carsandbids.com",)

    def fetch_listing(self, url: str) -> Listing:
        # TODO: 请求挂牌页，解析 Quick Facts / Highlights / Known Flaws / Service History 等段落
        return mock.listing_from_url(url, source=self.source)

    def fetch_sold_listings(self, make: str, model: str, chassis: str | None = None) -> list[Listing]:
        # TODO: 抓取 Past Auctions 中该车型的已成交记录
        return mock.sold_listings(self.source, make, model, chassis, per_year=4)
