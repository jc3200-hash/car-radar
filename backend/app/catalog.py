"""支持的车型目录：把 make + model + year 映射到底盘代号。

只面向美国市场车型命名（例如 E350，而不是欧版 E280/E300）。
"""
from app.schemas import ResolvedVehicle, VehicleOption

SUPPORTED: list[VehicleOption] = [
    VehicleOption(make="Mercedes-Benz", model="E350", chassis="W211", years=[2006, 2007, 2008, 2009]),
    # TODO: 扩展更多车型，例如 W210 E320、E39 540i 等
]


def _generation(chassis: str, year: int) -> str:
    # TODO: 其它车型的前期/改款划分，后续挪到数据表里维护
    if chassis == "W211":
        return "W211 前期 (2003–2006)" if year <= 2006 else "W211 改款 (2007–2009)"
    return chassis


def resolve(make: str, model: str, year: int) -> ResolvedVehicle | None:
    for v in SUPPORTED:
        if v.make.lower() == make.lower() and v.model.lower() == model.lower() and year in v.years:
            return ResolvedVehicle(make=v.make, model=v.model, year=year,
                                   chassis=v.chassis, generation=_generation(v.chassis, year))
    return None
