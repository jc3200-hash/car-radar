from app.scraper.base import BaseScraper
from app.scraper.bring_a_trailer import BringATrailerScraper
from app.scraper.cars_and_bids import CarsAndBidsScraper

SCRAPERS: list[BaseScraper] = [BringATrailerScraper(), CarsAndBidsScraper()]


def get_scraper_for_url(url: str) -> BaseScraper:
    for scraper in SCRAPERS:
        if scraper.matches(url):
            return scraper
    # TODO: 不支持的站点应返回 400；mock 阶段先回退到 BaT，保证页面能跑通
    return SCRAPERS[0]
