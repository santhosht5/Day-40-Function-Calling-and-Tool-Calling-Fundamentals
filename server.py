"""
server.py - Modern FastAPI backend server for SkyRoute AI Assistant & Flight Portal.

Run via:
    python server.py
Then open your browser at:
    http://127.0.0.1:8000
"""

import os
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import uvicorn

from agent import run_agent, _run_gemini_agent, _run_openai_agent, AgentStepResult
from schemas import OPENAI_TOOLS
from tools import (
    TOOL_FUNCTIONS,
    book_ticket,
    cancel_booking,
    get_my_bookings,
    search_flights,
)

app = FastAPI(title="SkyRoute AI Portal Backend", description="Multi-Tool LLM & Flight Booking Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

STATIC_DIR = Path(__file__).parent / "static"
if not STATIC_DIR.exists():
    STATIC_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class ChatRequest(BaseModel):
    query: str
    engine: Optional[str] = "offline"
    api_key: Optional[str] = ""


class DirectBookRequest(BaseModel):
    flight_number: str
    passenger_name: str
    origin: str = "New York"
    destination: str = "Beijing"
    cabin_class: str = "Economy"
    seats: int = 1


class CancelRequest(BaseModel):
    booking_ref: str


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return HTMLResponse("<h1>SkyRoute AI Backend Running</h1>")


@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    query = req.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    engine = (req.engine or "offline").lower()
    api_key = (req.api_key or "").strip()

    if not api_key:
        if "gemini" in engine:
            api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY", "")
        elif "openai" in engine:
            api_key = os.environ.get("OPENAI_API_KEY", "")

    trace = AgentStepResult(query)

    if "gemini" in engine and api_key:
        result = _run_gemini_agent(query, trace, api_key)
    elif "openai" in engine and api_key:
        result = _run_openai_agent(query, trace, api_key)
    else:
        result = run_agent(query, force_offline=True)

    return result.to_dict()


@app.get("/api/bookings")
async def fetch_bookings():
    """Returns all current bookings and boarding passes."""
    return get_my_bookings()


@app.post("/api/bookings/book")
async def create_booking(req: DirectBookRequest):
    """Directly books a ticket."""
    return book_ticket(
        flight_number=req.flight_number,
        passenger_name=req.passenger_name,
        origin=req.origin,
        destination=req.destination,
        cabin_class=req.cabin_class,
        seats=req.seats,
    )


@app.post("/api/bookings/cancel")
async def remove_booking(req: CancelRequest):
    """Cancels a booking by PNR."""
    res = cancel_booking(req.booking_ref)
    if res.get("status") == "error":
        raise HTTPException(status_code=404, detail=res.get("error_message"))
    return res


@app.get("/api/tools")
async def list_tools():
    return {
        "count": len(OPENAI_TOOLS),
        "tools": OPENAI_TOOLS,
    }


if __name__ == "__main__":
    print("=" * 70)
    print(" ✈️  SkyRoute AI Portal & Server Starting (with Hot Reload)...")
    print(" 🌐  Open your browser at: http://127.0.0.1:8000")
    print("=" * 70)
    uvicorn.run("server:app", host="127.0.0.1", port=8000, reload=True)
