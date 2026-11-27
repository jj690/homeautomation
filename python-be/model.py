from dataclasses import dataclass
from datetime import datetime

@dataclass
class WeatherData:
    time: datetime
    global_tilted_irradiance: float
    temperature: float
    shortwave_radiation: float
    direct_radiation: float
    diffuse_radiation: float