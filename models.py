from dataclasses import dataclass
from typing import Optional

@dataclass
class Station:
    station_code: Optional[int]
    name: str
    inn: str
    address: str

@dataclass
class Train:
    station_code: int
    train_code: int
    type_code: int
    train_name: str

@dataclass
class Staff:
    station_code: int
    person_inn: str
    full_name: str
    position_code: int
    brigade_code: Optional[int]

@dataclass
class Route:
    route_code: Optional[int]
    owner_station_code: int
    train_code: int
    departure_station: int
    arrival_station: int
    departure_time: str
    arrival_time: str
    brigade_code: int

# Другие модели...