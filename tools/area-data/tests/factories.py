"""Small builders for the records the tests need. Coordinates are around (0, 0): 0.001 degrees is about 111 m."""

from area_data.model import DWELLING, SCHOOL, Address, Area, Circle, Community, School

AREA = Area(id="test", circle=Circle(0.0, 0.0, 20_000), hub_name="Hub", hub_lon=0.0, hub_lat=0.0, hub_radius_m=1_000)


def dwellings(lon: float, lat: float, locality: str, count: int, municipality: str = "1") -> list[Address]:
    """`count` houses 20 m apart along a line starting at (lon, lat)."""
    return [Address(municipality, locality, DWELLING, lon + i * 0.00018, lat) for i in range(count)]


def school_point(lon: float, lat: float, locality: str, name: str, municipality: str = "1") -> Address:
    return Address(municipality, locality, SCHOOL, lon, lat, establishment=name)


def community(name: str, lon: float, lat: float, cid: str | None = None) -> Community:
    return Community(cid or f"osm-{name}", name, "hamlet", lon, lat)


def school(name: str, address: str, municipality: str = "1", **kwargs) -> School:
    defaults = {"code": name, "rural": True, "active": True, "primary": 10}
    return School(name=name, municipality=municipality, address=address, **{**defaults, **kwargs})
