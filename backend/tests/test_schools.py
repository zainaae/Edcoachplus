from helpers import bearer, make_school


def test_super_admin_creates_school(client, db, super_admin_token):
    resp = client.post("/api/schools", json={"name": "New School"}, headers=bearer(super_admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "New School"
    assert data["id"]
    assert data["status"] == "active"
    assert data["timezone"] == "Asia/Karachi"
    assert data["send_time"] == "07:00:00"


def test_school_admin_cannot_create_school(client, school_admin_token):
    resp = client.post("/api/schools", json={"name": "Nope"}, headers=bearer(school_admin_token))
    assert resp.status_code == 403


def test_super_admin_lists_all_schools(client, db, super_admin_token, school):
    other = make_school(db, name="Other School")
    resp = client.get("/api/schools", headers=bearer(super_admin_token))
    assert resp.status_code == 200
    ids = {s["id"] for s in resp.json()}
    assert school.id in ids
    assert other.id in ids


def test_school_admin_lists_only_own_school(client, db, school, school_admin_token):
    other = make_school(db, name="Other School")
    resp = client.get("/api/schools", headers=bearer(school_admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert [s["id"] for s in data] == [school.id]
    assert other.id not in {s["id"] for s in data}


def test_schools_requires_auth(client):
    assert client.get("/api/schools").status_code == 401
    assert client.post("/api/schools", json={"name": "X"}).status_code == 401
