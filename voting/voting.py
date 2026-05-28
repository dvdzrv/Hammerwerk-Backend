#This is backend for song voting
from datetime import datetime
import asyncio
import fastapi
import uvicorn
import json
import random


with open("./scraper/playlist.json", "r") as f:
    songs = json.load(f)

for song in songs:
    song["duration_seconds"] = int(song["duration"].split(":")[0]) * 60 + int(song["duration"].split(":")[1])
random.shuffle(songs)

current_song = songs[0]
current_song["start_time"] = datetime.now()
songs.remove(current_song)

candidates = []
for i in range(4):
    song = random.choice(songs)
    candidates.append(song)
    candidates[i]["votes"] = 0
    songs.remove(song)

app = fastapi.FastAPI()

@app.on_event("startup")
async def startup():
    asyncio.create_task(song_timer())


async def song_timer():
    global current_song, candidates
    while True:
        print(f"Time left: {current_song['duration_seconds'] + current_song['start_time'].timestamp() - datetime.now().timestamp()}")
        if current_song["duration_seconds"] + current_song["start_time"].timestamp() < datetime.now().timestamp():
            candidates.sort(key=lambda x: x["votes"], reverse=True)
            print(candidates[0]["name"], candidates[0]["votes"])
            current_song = candidates[0]
            current_song["start_time"] = datetime.now()
            candidates = songs[:4]
            for i in range(4):
                candidates[i]["votes"] = 0
            for i in range(4):
                songs.remove(candidates[i])
        await asyncio.sleep(1)


@app.get("/currently_playing")
async def get_currently_playing(request: fastapi.Request):
    global current_song
    return current_song

@app.get("/candidates")
async def get_candidates(request: fastapi.Request):
    global candidates
    return candidates

@app.post("/vote/{song_id}")
async def vote(request: fastapi.Request, song_id: int):
    global candidates
    try:
        candidates[song_id]["votes"] += 1
    except IndexError:
        return {"error": "Song ID not found"}
    return candidates





@app.get("/api/voting/status")
async def get_status(request: fastapi.Request):
    return {
        "has_active_session": True,
        "session_id": "0",
        "current_track": current_song,
        "candidates": candidates,
        "time_remaining": round( current_song['duration_seconds'] + current_song['start_time'].timestamp() - datetime.now().timestamp() ),
        "ends_at": current_song['start_time'].timestamp() + current_song['duration_seconds'],
        "vote_counts": {}
    }

@app.get("/api/songs/random")
async def get_candidates(request: fastapi.Request):
    return {
        "candidates": [current_song],
    }


@app.post("/api/voting/start")
async def start_voting(request: fastapi.Request, current_track_id):
    return await get_status(request)





@app.post("/api/voting/vote")
async def vote(request: fastapi.Request):
    data = await request.json()
    song_id = data["track_id"]

    for candidate in candidates:
        if candidate["id"] == song_id:
            candidate["votes"] += 1
            break

    return {
        "message": "Hlas zaznamenaný",
        "voted_for": song_id,
    }










from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://localhost:5174", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
if __name__ == "__main__":
    uvicorn.run("voting:app", host="0.0.0.0", port=8000, reload=True)
