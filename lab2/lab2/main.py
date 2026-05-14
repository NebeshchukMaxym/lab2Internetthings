import json
from datetime import datetime
from typing import Set, List

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, field_validator
from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    insert,
    select,
    update,
    delete,
)

from config import (
    POSTGRES_HOST,
    POSTGRES_PORT,
    POSTGRES_USER,
    POSTGRES_PASSWORD,
    POSTGRES_DB,
)


# -----------------------------------------------------------------------------
# SQLAlchemy setup
# -----------------------------------------------------------------------------
DATABASE_URL = (
    f"postgresql+psycopg2://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

engine = create_engine(DATABASE_URL)
metadata = MetaData()

# Define the ProcessedAgentData table
processed_agent_data = Table(
    "processed_agent_data",
    metadata,
    Column("id", Integer, primary_key=True, index=True),
    Column("road_state", String),
    Column("x", Float),
    Column("y", Float),
    Column("z", Float),
    Column("latitude", Float),
    Column("longitude", Float),
    Column("timestamp", DateTime),
)


# -----------------------------------------------------------------------------
# Pydantic models
# -----------------------------------------------------------------------------
class AccelerometerData(BaseModel):
    x: float
    y: float
    z: float


class GpsData(BaseModel):
    latitude: float
    longitude: float


class AgentData(BaseModel):
    accelerometer: AccelerometerData
    gps: GpsData
    timestamp: datetime

    @field_validator("timestamp", mode="before")
    @classmethod
    def check_timestamp(cls, value):
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(value)
        except (TypeError, ValueError):
            raise ValueError(
                "Invalid timestamp format. Expected ISO 8601 format "
                "(YYYY-MM-DDTHH:MM:SSZ)."
            )


class ProcessedAgentData(BaseModel):
    road_state: str
    agent_data: AgentData


class ProcessedAgentDataInDB(BaseModel):
    id: int
    road_state: str
    x: float
    y: float
    z: float
    latitude: float
    longitude: float
    timestamp: datetime


# -----------------------------------------------------------------------------
# FastAPI app + WebSocket subscriptions
# -----------------------------------------------------------------------------
app = FastAPI()

subscriptions: Set[WebSocket] = set()


@app.websocket("/ws/")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    subscriptions.add(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        subscriptions.remove(websocket)


async def send_data_to_subscribers(data):
    """Розіслати дані всім підписаним WebSocket-клієнтам."""
    for websocket in list(subscriptions):
        try:
            await websocket.send_json(json.dumps(data, default=str))
        except Exception:
            # Якщо клієнт відвалився — прибираємо
            subscriptions.discard(websocket)


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------
def _row_to_dict(row) -> dict:
    """SQLAlchemy Row -> dict для серіалізації у відповідь."""
    return {
        "id": row.id,
        "road_state": row.road_state,
        "x": row.x,
        "y": row.y,
        "z": row.z,
        "latitude": row.latitude,
        "longitude": row.longitude,
        "timestamp": row.timestamp,
    }


# -----------------------------------------------------------------------------
# FastAPI CRUDL endpoints
# -----------------------------------------------------------------------------
@app.post("/processed_agent_data/")
async def create_processed_agent_data(data: List[ProcessedAgentData]):
    """Створення записів — приймає список ProcessedAgentData."""
    inserted = []
    with engine.begin() as conn:
        for item in data:
            stmt = (
                insert(processed_agent_data)
                .values(
                    road_state=item.road_state,
                    x=item.agent_data.accelerometer.x,
                    y=item.agent_data.accelerometer.y,
                    z=item.agent_data.accelerometer.z,
                    latitude=item.agent_data.gps.latitude,
                    longitude=item.agent_data.gps.longitude,
                    timestamp=item.agent_data.timestamp,
                )
                .returning(processed_agent_data)
            )
            row = conn.execute(stmt).one()
            inserted.append(_row_to_dict(row))

    # Розіслати підписникам через WebSocket
    await send_data_to_subscribers(inserted)
    return inserted


@app.get(
    "/processed_agent_data/{processed_agent_data_id}",
    response_model=ProcessedAgentDataInDB,
)
def read_processed_agent_data(processed_agent_data_id: int):
    """Отримати один запис за id."""
    with engine.connect() as conn:
        stmt = select(processed_agent_data).where(
            processed_agent_data.c.id == processed_agent_data_id
        )
        row = conn.execute(stmt).first()
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        return _row_to_dict(row)


@app.get(
    "/processed_agent_data/",
    response_model=list[ProcessedAgentDataInDB],
)
def list_processed_agent_data():
    """Отримати список всіх записів."""
    with engine.connect() as conn:
        stmt = select(processed_agent_data)
        rows = conn.execute(stmt).all()
        return [_row_to_dict(r) for r in rows]


@app.put(
    "/processed_agent_data/{processed_agent_data_id}",
    response_model=ProcessedAgentDataInDB,
)
def update_processed_agent_data(
    processed_agent_data_id: int,
    data: ProcessedAgentData,
):
    """Оновлення запису за id."""
    with engine.begin() as conn:
        stmt = (
            update(processed_agent_data)
            .where(processed_agent_data.c.id == processed_agent_data_id)
            .values(
                road_state=data.road_state,
                x=data.agent_data.accelerometer.x,
                y=data.agent_data.accelerometer.y,
                z=data.agent_data.accelerometer.z,
                latitude=data.agent_data.gps.latitude,
                longitude=data.agent_data.gps.longitude,
                timestamp=data.agent_data.timestamp,
            )
            .returning(processed_agent_data)
        )
        row = conn.execute(stmt).first()
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        return _row_to_dict(row)


@app.delete(
    "/processed_agent_data/{processed_agent_data_id}",
    response_model=ProcessedAgentDataInDB,
)
def delete_processed_agent_data(processed_agent_data_id: int):
    """Видалення запису за id. Повертає видалений запис."""
    with engine.begin() as conn:
        stmt = (
            delete(processed_agent_data)
            .where(processed_agent_data.c.id == processed_agent_data_id)
            .returning(processed_agent_data)
        )
        row = conn.execute(stmt).first()
        if row is None:
            raise HTTPException(status_code=404, detail="Not found")
        return _row_to_dict(row)


# -----------------------------------------------------------------------------
# Entrypoint
# -----------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
