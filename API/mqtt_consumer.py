import aiomqtt
import json
import asyncio
from ConnectionManager import ConnectionManager, WebSocket, WebSocketDisconnect

manager = ConnectionManager()
mqtt_client: aiomqtt.Client | None = None
latest_by_device: dict[str, dict] = {}

try:
    import aiomqtt
    AIOMQTT_OK = True
except ImportError:
    AIOMQTT_OK = False
    print("[MQTT] aiomqtt not installed — telemetry streaming unavailable.")

async def mqtt_consumer():
    if not AIOMQTT_OK:
        return
    global mqtt_client
    while True:
        try:
            print("[MQTT] connecting to broker.hivemq.com:1883 ...")
            async with aiomqtt.Client("broker.hivemq.com", 1883) as client:
                mqtt_client = client
                print("[MQTT] connected, subscribing to esp32/unit01/stm_data")
                await client.subscribe("esp32/ESP32_For_STM_Data/stm_data")
                print("[MQTT] subscribed, waiting for messages ...")
                async for msg in client.messages:
                    print(f"[MQTT] RECV topic={msg.topic} payload={msg.payload!r}")
                    try:
                        payload = json.loads(msg.payload)
                    except Exception as e:
                        print(f"[MQTT] ignoring non-JSON payload: {e}")
                        continue

                    if not isinstance(payload, dict):
                        print(f"[MQTT] ignoring non-object payload: {payload!r}")
                        continue

                    device = payload.get("device")
                    if device is None:
                        print(f"[MQTT] ignoring payload without 'device' key: {payload}")
                        continue

                    latest_by_device[device] = payload
                    print(f"[MQTT] broadcasting to {len(manager.active)} socket(s)")
                    await manager.broadcast(payload)
        except (aiomqtt.MqttError, ConnectionError) as e:
            print(f"[MQTT] {e} — retrying in 3s")
            await asyncio.sleep(3)
        except Exception as e:
            # important: don't let an unexpected error kill the task silently
            print(f"[MQTT] unexpected error: {type(e).__name__}: {e}")
            await asyncio.sleep(3)