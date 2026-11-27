
import asyncio
import json
import os

import dotenv
import websockets

dotenv.load_dotenv()

HA_URL = os.environ["HA_WS_URL"]
HA_TOKEN = os.environ["HA_TOKEN"]


async def listen():
    while True:
        try:
            print("Verbinde mit Home Assistant...")

            async with websockets.connect(HA_URL) as ws:

                # Anmeldung
                await ws.recv()

                await ws.send(json.dumps({
                    "type": "auth",
                    "access_token": HA_TOKEN
                }))

                response = json.loads(await ws.recv())

                if response["type"] != "auth_ok":
                    raise RuntimeError("HA-Anmeldung fehlgeschlagen")

                print("Authentifizierung erfolgreich")

                # Zustandsänderungen abonnieren
                await ws.send(json.dumps({
                    "id": 1,
                    "type": "subscribe_events",
                    "event_type": "state_changed"
                }))

                # Nachrichten empfangen
                async for message in ws:
                    data = json.loads(message)
                    print(data)

        except (websockets.exceptions.ConnectionClosed, OSError, TimeoutError) as e:
            print(f"Verbindung unterbrochen: {e}")
            print("Neuer Versuch in 5 Sekunden...")
            await asyncio.sleep(5)


asyncio.run(listen())
