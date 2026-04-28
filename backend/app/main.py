from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import client_ws, exports, twilio
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title="Real-Time Japanese to English Call Assistant")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(twilio.router)
app.include_router(client_ws.router)
app.include_router(exports.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
