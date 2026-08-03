from helpers import bearer, unique_phone


def test_super_admin_creates_teacher(client, db, super_admin_token, school):
    phone = unique_phone()
    resp = client.post(
        "/api/teachers",
        json={"name": "Teacher A", "phone": phone, "school_id": school.id},
        headers=bearer(super_admin_token),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Teacher A"
    assert data["phone"] == phone
    assert data["school_id"] == school.id
    assert data["status"] == "active"


def test_duplicate_phone_rejected(client, db, super_admin_token, school):
    phone = unique_phone()
    payload = {"name": "Teacher One", "phone": phone, "school_id": school.id}
    assert client.post("/api/teachers", json=payload, headers=bearer(super_admin_token)).status_code == 200
    resp = client.post(
        "/api/teachers",
        json={"name": "Teacher Two", "phone": phone, "school_id": school.id},
        headers=bearer(super_admin_token),
    )
    assert resp.status_code == 400


def test_school_admin_creates_teacher_for_own_school(client, db, school, school_admin_token):
    resp = client.post(
        "/api/teachers",
        json={"name": "Teacher B", "phone": unique_phone(), "school_id": school.id},
        headers=bearer(school_admin_token),
    )
    assert resp.status_code == 200
    assert resp.json()["school_id"] == school.id


def test_school_admin_cannot_create_for_other_school(client, db, super_admin_token, school, school_admin_token):
    other_id = client.post("/api/schools", json={"name": "Other School"}, headers=bearer(super_admin_token)).json()["id"]
    resp = client.post(
        "/api/teachers",
        json={"name": "Teacher C", "phone": unique_phone(), "school_id": other_id},
        headers=bearer(school_admin_token),
    )
    assert resp.status_code == 403


def test_school_admin_lists_only_own_schools_teachers(client, db, super_admin_token, school, school_admin_token):
    other_id = client.post("/api/schools", json={"name": "Other School"}, headers=bearer(super_admin_token)).json()["id"]
    assert client.post(
        "/api/teachers",
        json={"name": "Own Teacher", "phone": unique_phone(), "school_id": school.id},
        headers=bearer(school_admin_token),
    ).status_code == 200
    assert client.post(
        "/api/teachers",
        json={"name": "Other Teacher", "phone": unique_phone(), "school_id": other_id},
        headers=bearer(super_admin_token),
    ).status_code == 200

    resp = client.get("/api/teachers", headers=bearer(school_admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert [t["school_id"] for t in data] == [school.id]


def test_super_admin_filters_teachers_by_school(client, db, super_admin_token, school):
    other = client.post("/api/schools", json={"name": "Other School"}, headers=bearer(super_admin_token)).json()
    schools = [school.id, other["id"]]
    for sid in schools:
        assert client.post(
            "/api/teachers",
            json={"name": f"Teacher {sid}", "phone": unique_phone(), "school_id": sid},
            headers=bearer(super_admin_token),
        ).status_code == 200

    resp = client.get(f"/api/teachers?school_id={school.id}", headers=bearer(super_admin_token))
    assert resp.status_code == 200
    data = resp.json()
    assert data
    assert all(t["school_id"] == school.id for t in data)


def test_teachers_requires_auth(client):
    assert client.get("/api/teachers").status_code == 401
    assert client.post("/api/teachers", json={"name": "X", "phone": "1", "school_id": 1}).status_code == 401
