from abc import ABC, abstractmethod

from app.schemas import Listing


class BaseScraper(ABC):
    """所有站点采集器的统一接口。"""

    source: str  # 与 Listing.source 对应
    domains: tuple[str, ...] = ()

    def matches(self, url: str) -> bool:
        return any(d in url for d in self.domains)

    @abstractmethod
    def fetch_listing(self, url: str) -> Listing:
        """抓取单个挂牌页（在售或已成交），解析成 Listing。"""

    @abstractmethod
    def fetch_sold_listings(self, make: str, model: str, chassis: str | None = None) -> list[Listing]:
        """抓取某车型的全部已成交记录，用于 pricing 统计。"""

    def save(self, listings: list[Listing]) -> int:
        """写入 SQLite sold_listings 表，返回新增条数。"""
        # TODO: 调用 app.db 的 upsert，按 url 去重
        raise NotImplementedError
