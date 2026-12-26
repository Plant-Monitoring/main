import base64
import sys
from pathlib import Path
from typing import List

_API_DIR = Path(__file__).resolve().parent
for _p in (_API_DIR, _API_DIR.parent):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import uvicorn
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware

from database.plants import df_plants
from models.recommendation import recommend_plants
from schemas import UserPreferences, PlantRecommendation, DataVector, DetectBase64Request
from cnn_detection import CNN_MODEL_PATH, detect_bytes
import growth_prediction
from growth_prediction import TORCH_OK, growth_model, color_model

import asyncio
import contextlib
from contextlib import asynccontextmanager
from mqtt_consumer import mqtt_consumer, latest_by_device, manager, mqtt_client, json, WebSocket, WebSocketDisconnect

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[APP] lifespan startup — starting MQTT consumer")
    task = asyncio.create_task(mqtt_consumer())
    yield
    print("[APP] lifespan shutdown — stopping MQTT consumer")
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task

app = FastAPI(title="Plant Care Unified API", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse(url="/docs")


@app.get("/api/health")
def health():
    return {
        "success": True, "status": "ok", "version": "2.0.0",
        "models": {
            "detection": "trained" if CNN_MODEL_PATH.exists() else "fallback",
            "growth":    "loaded" if growth_model else "unavailable",
            "colour":    "loaded" if color_model else "unavailable",
        },
    }

@app.websocket("/ws/telemetry")
async def ws_telemetry(ws: WebSocket):
    await manager.connect(ws)
    # optional: send the current snapshot immediately on connect
    for dev, payload in latest_by_device.items():
        await ws.send_json(payload)
    try:
        while True:
            cmd = await ws.receive_json()
            if mqtt_client is not None:
                await mqtt_client.publish("esp32/unit01/cmd", json.dumps(cmd))
    except WebSocketDisconnect:
        manager.disconnect(ws)

@app.get("/api/latest")
def latest():
    return latest_by_device

@app.get("/recommend", include_in_schema=False)
def recommend_help():
    return {"message": "POST to /recommend with JSON body. See /docs."}


@app.post("/recommend", response_model=List[PlantRecommendation])
def get_recommendations(prefs: UserPreferences):
    output = []
    for plant_name, score in recommend_plants(prefs.dict(), top_n=5):
        row = df_plants[df_plants["name"] == plant_name].iloc[0]
        output.append(PlantRecommendation(
            name=plant_name, pet_safe=bool(row["pet_safe"]), space=row["space"],
            water=int(row["water"]), sunlight=int(row["sunlight"]),
            temperature=int(row["temperature"]), pollen_allergies=bool(row["pollen_allergies"]),
            existing_plants=row["existing_plants"], score=round(score, 4),
        ))
    return output


def _detect_or_500(read_bytes):
    try:
        return detect_bytes(read_bytes())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/detect")
async def detect(image: UploadFile = File(...)):
    data = await image.read()
    return _detect_or_500(lambda: data)


@app.post("/api/detect/base64")
def detect_b64(body: DetectBase64Request):
    s = body.image
    return _detect_or_500(lambda: base64.b64decode(s.split(",", 1)[1] if "," in s else s))


@app.post("/growth")
async def predict_growth(vector: DataVector):
    if not TORCH_OK:
        raise HTTPException(status_code=503, detail="PyTorch is not installed. Run: pip install torch")
    if growth_model is None or color_model is None:
        raise HTTPException(status_code=503,
                            detail="Growth/colour models failed to initialise. Check server logs.")
    return growth_prediction.predict(vector)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--host",   default="0.0.0.0")
    parser.add_argument("--port",   type=int, default=5000)
    parser.add_argument("--reload", action="store_true")
    args = parser.parse_args()
    print(f"Unified API  →  http://{args.host}:{args.port}  |  Docs: http://{args.host}:{args.port}/docs")
    uvicorn.run("api:app" if args.reload else app, host=args.host, port=args.port, reload=args.reload)
