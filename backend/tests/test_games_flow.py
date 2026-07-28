"""
End-to-end test of the generate -> validate -> save -> list -> favorite
flow, with the real Gemini network call replaced by a fake streaming
generator (tests must never hit the real API or require a real key).
"""
import json

import pytest

VALID_GAME_CHUNKS = [
    "<!DOCTYPE html><html><head><style>body{margin:0}</style></head>",
    "<body><canvas id='c' width='400' height='300'></canvas><script>",
    "let score = 0; function restart(){score=0;}",
    "function collide(a,b){return Math.hypot(a.x-b.x,a.y-b.y)<10;}",
    "function loop(){requestAnimationFrame(loop);} loop();",
    "</script></body></html>",
]


async def _fake_stream_gemini_response(prompt, request=None):
    for chunk in VALID_GAME_CHUNKS:
        yield chunk


async def _register_and_login(client, sample_user_payload):
    await client.post("/api/auth/register", json=sample_user_payload)
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": sample_user_payload["email"], "password": sample_user_payload["password"]},
    )
    return login_resp.json()["access_token"]


async def _collect_sse_events(client, headers, prompt):
    events = []
    async with client.stream(
        "POST", "/api/generate-game", json={"prompt": prompt}, headers=headers
    ) as response:
        assert response.status_code == 200
        buffer = ""
        async for chunk in response.aiter_text():
            buffer += chunk
            while "\n\n" in buffer:
                frame, buffer = buffer.split("\n\n", 1)
                if frame.startswith("data: "):
                    events.append(json.loads(frame[len("data: "):]))
    return events


@pytest.mark.asyncio
async def test_generate_game_saves_and_lists(client, sample_user_payload, monkeypatch):
    monkeypatch.setattr(
        "app.services.generation_orchestrator.stream_gemini_response",
        _fake_stream_gemini_response,
    )

    token = await _register_and_login(client, sample_user_payload)
    headers = {"Authorization": f"Bearer {token}"}

    events = await _collect_sse_events(
        client, headers, "A blue circle that collects stars while avoiding red enemies"
    )

    event_types = [e["type"] for e in events]
    assert "chunk" in event_types
    assert event_types[-1] == "done"

    done_event = events[-1]
    game_id = done_event["game_id"]
    assert done_event["kind"] == "Collector"

    # It must actually be persisted and retrievable
    list_resp = await client.get("/api/games", headers=headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    get_resp = await client.get(f"/api/games/{game_id}", headers=headers)
    assert get_resp.status_code == 200
    assert "<canvas" in get_resp.json()["html_code"]

    # Favoriting flow
    fav_resp = await client.post(f"/api/favorites/{game_id}", headers=headers)
    assert fav_resp.status_code == 201
    favorites_resp = await client.get("/api/favorites", headers=headers)
    assert favorites_resp.json()[0]["game_id"] == game_id

    # History flow
    history_resp = await client.get("/api/history", headers=headers)
    assert history_resp.status_code == 200
    assert history_resp.json()["total"] >= 1


@pytest.mark.asyncio
async def test_generate_game_requires_auth(client):
    resp = await client.post("/api/generate-game", json={"prompt": "a game"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_generate_game_rejects_empty_prompt(client, sample_user_payload):
    token = await _register_and_login(client, sample_user_payload)
    resp = await client.post(
        "/api/generate-game",
        json={"prompt": ""},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_invalid_generation_is_not_saved(client, sample_user_payload, monkeypatch):
    async def _fake_invalid_stream(prompt, request=None):
        yield "<!DOCTYPE html><html><body>not a real game, no canvas</body></html>"

    monkeypatch.setattr(
        "app.services.generation_orchestrator.stream_gemini_response",
        _fake_invalid_stream,
    )

    token = await _register_and_login(client, sample_user_payload)
    headers = {"Authorization": f"Bearer {token}"}
    events = await _collect_sse_events(client, headers, "not a real game")

    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "validation_failed"

    list_resp = await client.get("/api/games", headers=headers)
    assert list_resp.json()["total"] == 0
