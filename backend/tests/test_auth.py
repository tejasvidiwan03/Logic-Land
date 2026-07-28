import pytest


@pytest.mark.asyncio
async def test_register_and_login(client, sample_user_payload):
    register_resp = await client.post("/api/auth/register", json=sample_user_payload)
    assert register_resp.status_code == 201
    body = register_resp.json()
    assert body["email"] == sample_user_payload["email"]
    assert "hashed_password" not in body  # never leak the hash

    login_resp = await client.post(
        "/api/auth/login",
        json={"email": sample_user_payload["email"], "password": sample_user_payload["password"]},
    )
    assert login_resp.status_code == 200
    token_body = login_resp.json()
    assert "access_token" in token_body
    assert token_body["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_duplicate_registration_rejected(client, sample_user_payload):
    first = await client.post("/api/auth/register", json=sample_user_payload)
    assert first.status_code == 201
    second = await client.post("/api/auth/register", json=sample_user_payload)
    assert second.status_code == 409


@pytest.mark.asyncio
async def test_login_wrong_password_rejected(client, sample_user_payload):
    await client.post("/api/auth/register", json=sample_user_payload)
    resp = await client.post(
        "/api/auth/login", json={"email": sample_user_payload["email"], "password": "wrong-password"}
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_requires_auth(client):
    resp = await client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_with_valid_token(client, sample_user_payload):
    await client.post("/api/auth/register", json=sample_user_payload)
    login_resp = await client.post(
        "/api/auth/login",
        json={"email": sample_user_payload["email"], "password": sample_user_payload["password"]},
    )
    token = login_resp.json()["access_token"]
    resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == sample_user_payload["email"]
