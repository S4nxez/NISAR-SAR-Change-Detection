"""The records the checks work on, already parsed from their sources."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Circle:
    lon: float
    lat: float
    radius_m: float


@dataclass(frozen=True)
class Area:
    id: str
    circle: Circle
    hub_name: str
    hub_lon: float
    hub_lat: float
    hub_radius_m: float


@dataclass(frozen=True)
class Community:
    """A community of the area file (OpenStreetMap place)."""

    id: str
    name: str
    place: str
    lon: float
    lat: float
    # OpenStreetMap mapped a pier or port where its people reach the water
    has_access: bool = False


# CNEFE address kinds (COD_ESPECIE)
DWELLING = "1"
COLLECTIVE_DWELLING = "2"
SCHOOL = "4"


@dataclass(frozen=True)
class Address:
    """One CNEFE 2022 address: the census enumerator's GPS point of a dwelling or an establishment."""

    municipality: str
    locality: str
    kind: str
    lon: float
    lat: float
    establishment: str = ""
    # NV_GEO_COORD: 1 original census coordinate ... 6 census tract
    precision: int = 1
    # On a numbered block of a town (NUM_QUADRA other than 0); rural addresses have none
    urban: bool = False

    @property
    def is_dwelling(self) -> bool:
        return self.kind in (DWELLING, COLLECTIVE_DWELLING)


@dataclass(frozen=True)
class SettlementPart:
    """The dwellings of a settlement that share a locality name: one community of a riverbank string of them."""

    locality: str
    lon: float
    lat: float
    dwellings: int


@dataclass(frozen=True)
class Settlement:
    """A group of CNEFE dwellings no more than the link distance apart from each other."""

    lon: float
    lat: float
    dwellings: int
    municipality: str
    # Localities of its dwellings, most frequent first
    localities: tuple[str, ...]
    # The same, with where each locality's dwellings are
    parts: tuple[SettlementPart, ...] = ()
    # Share of its dwellings on town blocks
    urban_share: float = 0.0

    @property
    def name(self) -> str:
        return self.localities[0]


@dataclass(frozen=True)
class Building:
    """A building footprint detected in satellite imagery (Google Open Buildings)."""

    lon: float
    lat: float
    area_m2: float
    confidence: float


@dataclass(frozen=True)
class School:
    """A school of the INEP school census."""

    code: str
    name: str
    municipality: str
    rural: bool
    active: bool
    address: str
    infant: int = 0
    primary: int = 0  # fundamental, anos iniciais (1st-5th year)
    lower_secondary: int = 0  # fundamental, anos finais (6th-9th year)
    upper_secondary: int = 0  # ensino médio
    public_transport: int = 0  # enrolments that use public school transport
    indigenous: bool = False
    state_run: bool = False


@dataclass(frozen=True)
class LocatedSchool:
    school: School
    lon: float | None
    lat: float | None
    # How it was placed: cnefe_school, settlement, community, or unlocated
    method: str
    note: str = ""

    @property
    def located(self) -> bool:
        return self.lon is not None


@dataclass
class Sources:
    addresses: list[Address] = field(default_factory=list)
    schools: list[School] = field(default_factory=list)
