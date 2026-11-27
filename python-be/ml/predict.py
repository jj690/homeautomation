import asyncio
import json
import os
import httpx
import websockets

from weather.fetch import fetch_weather
from model import WeatherData

HA_URL = os.environ["HA_WS_URL"]
HA_TOKEN = os.environ["HA_TOKEN"]


def predict_power(
    weather_data: WeatherData,
    peak_power: float = 800,
    inverter_limit: float = 800,
    inverter_efficiency: float = 0.96,
) -> float | None:

    irradiance = weather_data.global_tilted_irradiance

    if irradiance is None:
        return None

    power = irradiance/1000 * peak_power * inverter_efficiency

    return round(max(0.0, min(power, inverter_limit)), 2)


async def send_prediction():

    try:
        forecast = await fetch_weather()

        predictions = [
            {
                "time": entry.time.isoformat(),
                "power": predict_power(entry),
            }
            for entry in forecast
        ]

        async with websockets.connect(
            HA_URL,
            open_timeout=10,
        ) as ws:

            # Authenticate
            await asyncio.wait_for(ws.recv(), timeout=10)

            await ws.send(
                json.dumps(
                    {
                        "type": "auth",
                        "access_token": HA_TOKEN,
                    }
                )
            )

            auth = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))

            if auth["type"] != "auth_ok":
                raise RuntimeError("Authentication failed")

            # Send forecast event
            await ws.send(
                json.dumps(
                    {
                        "id": 1,
                        "type": "fire_event",
                        "event_type": "pv_forecast_updated",
                        "event_data": {
                            "forecast": predictions,
                        },
                    }
                )
            )

            result = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))

            if not result.get("success"):
                raise RuntimeError(f"Event failed: {result}")

            print(f"Sent {len(predictions)} predictions")

    except (
        websockets.exceptions.WebSocketException,
        httpx.HTTPError,
        OSError,
        TimeoutError,
        RuntimeError,
    ) as e:
        print(f"Error: {e}")
