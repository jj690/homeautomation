import httpx
from datetime import datetime, timezone
from dataclasses import dataclass
from model import WeatherData


async def fetch_weather(lat: float = 49.49, lon: float = 11.47, tilt: float = 80, azimuth: float = 0) -> list[WeatherData]:

    params = {
        "latitude": lat,
        "longitude": lon,
        "tilt": tilt,
        "azimuth": azimuth,
        "minutely_15": ",".join(
            [
                "global_tilted_irradiance",
                "temperature_2m",
                "shortwave_radiation",
                "direct_radiation",
                "diffuse_radiation",
            ]
        ),
        "forecast_minutely_15": 193,
        "timeformat": "unixtime",
        "timezone": "UTC",
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get("https://api.open-meteo.com/v1/forecast", params=params)
        response.raise_for_status()
        data = response.json()["minutely_15"]

    now = datetime.now(timezone.utc).timestamp()
    result: list[WeatherData] = []

    for i, ts in enumerate(data["time"]):
        if ts < now:
            continue

        result.append(
            WeatherData(
                time=datetime.fromtimestamp(ts, tz=timezone.utc),
                global_tilted_irradiance=data["global_tilted_irradiance"][i],
                temperature=data["temperature_2m"][i],
                shortwave_radiation=data["shortwave_radiation"][i],
                direct_radiation=data["direct_radiation"][i],
                diffuse_radiation=data["diffuse_radiation"][i],
            )
        )

    return result
