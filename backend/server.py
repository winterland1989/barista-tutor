"""
Barista Tutor - FastAPI Server

Serves the frontend and provides a token endpoint for LiveKit room access.
"""

import json
import os
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from livekit import api

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

LIVEKIT_URL = os.getenv("LIVEKIT_URL", "")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY", "")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "")

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")

app = FastAPI(title="Barista Tutor")

# Mount frontend static files
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
async def serve_index():
    """Serve the main HTML page."""
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.post("/api/token")
async def create_token(request: Request):
    """Generate a LiveKit room token for a learner session."""
    body = await request.json()
    skill_level = body.get("skill_level", "beginner")
    machine_type = body.get("machine_type", "home_brewing")

    # Create a unique room for this session
    room_name = f"barista-{uuid.uuid4().hex[:8]}"
    participant_identity = f"learner-{uuid.uuid4().hex[:6]}"

    # Room metadata carries the learner's selections to the agent
    room_metadata = json.dumps({
        "skill_level": skill_level,
        "machine_type": machine_type,
    })

    # Create room with metadata via LiveKit API
    lk_api = api.LiveKitAPI(
        url=LIVEKIT_URL,
        api_key=LIVEKIT_API_KEY,
        api_secret=LIVEKIT_API_SECRET,
    )
    try:
        await lk_api.room.create_room(
            api.CreateRoomRequest(
                name=room_name,
                metadata=room_metadata,
            )
        )
    finally:
        await lk_api.aclose()

    # Generate access token for the participant
    token = (
        api.AccessToken(api_key=LIVEKIT_API_KEY, api_secret=LIVEKIT_API_SECRET)
        .with_identity(participant_identity)
        .with_name("Learner")
        .with_grants(
            api.VideoGrants(
                room_join=True,
                room=room_name,
            )
        )
        .to_jwt()
    )

    return JSONResponse({
        "token": token,
        "url": LIVEKIT_URL,
        "room_name": room_name,
    })


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
