import asyncio
import json
import os
import random
from datetime import datetime, timedelta
import dotenv
import websockets

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from zoneinfo import ZoneInfo
from weather.fetch import fetch_weather
from ml.predict import send_prediction

dotenv.load_dotenv()

HA_URL = os.environ["HA_WS_URL"]
HA_TOKEN = os.environ["HA_TOKEN"]


async def main():
    scheduler = AsyncIOScheduler(timezone=ZoneInfo("Europe/Berlin"))

    scheduler.add_job(send_prediction, trigger=CronTrigger(minute="*/5"), id="send_prediction", max_instances=1, coalesce=True)
    # scheduler.add_job(fetch_weather, trigger=CronTrigger(minute="*/15"), id="fetch_weather", max_instances=1, coalesce=True)
    scheduler.start()

    print("ML-Scheduler gestartet")

    await asyncio.Event().wait()


if __name__ == "__main__":
    asyncio.run(main())
