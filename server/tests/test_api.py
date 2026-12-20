"""接口测试：认证、启事检索、认领流程、线索留言、统计与权限（13 个用例）。

作者：李其蔓 2024214355（班级号 13002403）
"""
from conftest import auth, login, new_item, register


def test_register_login_and_me(client):
    token = register(client, "alice", "爱丽丝")
    me = client.get("/api/auth/me", headers=auth(token))
    assert me.status_code == 200
    assert me.json()["username"] == "alice" and me.json()["is_admin"] is False

    token2 = login(client, "alice", "secret123")
    assert token2
    bad = client.post("/api/auth/login", json={"username": "alice", "password": "wrong-pass"})
    assert bad.status_code == 401 and "error" in bad.json()


def test_register_validation_and_duplicate(client):
    register(client, "bob")
    dup = client.post("/api/auth/register", json={"username": "bob", "password": "secret123", "nickname": "重复"})
    assert dup.status_code == 400
    short = client.post("/api/auth/register", json={"username": "carol", "password": "123", "nickname": "短密码"})
    assert short.status_code == 400
    assert short.json()["error"] == "请求参数不合法"


def test_publish_requires_login_and_valid_category(client):
    payload = {"type": "lost", "title": "丢失钥匙", "category_id": 1}
    assert client.post("/api/items", json=payload).status_code == 401

    token = register(client, "dave")
    ok = new_item(client, token, type="lost", title="丢失钥匙")
    assert ok["status"] == "published" and ok["type"] == "lost"

    bad_cat = client.post("/api/items", json={**payload, "category_id": 99}, headers=auth(token))
    assert bad_cat.status_code == 400
    bad_type = client.post("/api/items", json={**payload, "type": "other"}, headers=auth(token))
    assert bad_type.status_code == 400


def test_search_filter_and_pagination(client):
    token = register(client, "erin")
    for i in range(5):
        new_item(client, token, type="found", title=f"拾到雨伞 {i}", location="图书馆", category_id=5)
    new_item(client, token, type="lost", title="丢失学生证", category_id=1, location="一教")

    all_resp = client.get("/api/items?page=1&page_size=3")
    assert all_resp.status_code == 200 and all_resp.json()["total"] == 6
    assert len(all_resp.json()["items"]) == 3 and all_resp.json()["pages"] == 2
    assert all_resp.json()["items"][0]["status"] == "published"

    q_resp = client.get("/api/items?q=雨伞")
    assert q_resp.json()["total"] == 5
    type_resp = client.get("/api/items?type=lost")
    assert type_resp.json()["total"] == 1 and type_resp.json()["items"][0]["title"] == "丢失学生证"
    cat_resp = client.get("/api/items?category_id=1")
    assert cat_resp.json()["total"] == 1


def test_owner_can_edit_close_reopen(client):
    owner = register(client, "frank")
    other = register(client, "grace")
    item = new_item(client, owner)

    upd = client.put(f"/api/items/{item['id']}", json={**{k: item[k] for k in ("type", "title", "description", "location")}, "category_id": 2, "happened_at": item["happened_at"]}, headers=auth(owner))
    assert upd.status_code == 200 and upd.json()["category"]["id"] == 2

    forbidden = client.put(f"/api/items/{item['id']}", json={"type": "found", "title": "改标题", "category_id": 1}, headers=auth(other))
    assert forbidden.status_code == 403

    closed = client.post(f"/api/items/{item['id']}/close", headers=auth(owner))
    assert closed.status_code == 200 and closed.json()["status"] == "closed"
    assert client.get("/api/items").json()["total"] == 0, "已下架的启事不出现在公开列表"
    reopened = client.post(f"/api/items/{item['id']}/reopen", headers=auth(owner))
    assert reopened.status_code == 200 and reopened.json()["status"] == "published"


def test_claim_application_rules(client):
    owner = register(client, "henry")
    other = register(client, "ivy")
    item = new_item(client, owner)

    assert client.post(f"/api/items/{item['id']}/claims", json={"note": "我的"}, headers=auth(owner)).status_code == 400
    assert client.post(f"/api/items/{item['id']}/claims", json={"note": "我的"}).status_code == 401

    first = client.post(f"/api/items/{item['id']}/claims", json={"note": "可能是我的"}, headers=auth(other))
    assert first.status_code == 201 and first.json()["status"] == "pending"
    again = client.post(f"/api/items/{item['id']}/claims", json={"note": "再交一次"}, headers=auth(other))
    assert again.status_code == 400

    client.post(f"/api/items/{item['id']}/close", headers=auth(owner))
    closed_apply = client.post(f"/api/items/{item['id']}/claims", json={"note": "下架后申请"}, headers=auth(other))
    assert closed_apply.status_code == 400
    assert "不接受认领" in closed_apply.json()["error"]


def test_approve_claim_marks_item_claiming_and_rejects_others(client):
    owner = register(client, "jack")
    a1 = register(client, "kate")
    a2 = register(client, "leo")
    item = new_item(client, owner)
    c1 = client.post(f"/api/items/{item['id']}/claims", json={"note": "A 的申请"}, headers=auth(a1)).json()
    c2 = client.post(f"/api/items/{item['id']}/claims", json={"note": "B 的申请"}, headers=auth(a2)).json()

    approved = client.post(f"/api/claims/{c1['id']}/approve", headers=auth(owner))
    assert approved.status_code == 200 and approved.json()["status"] == "approved"

    detail = client.get(f"/api/items/{item['id']}").json()
    assert detail["status"] == "claiming"
    claims = client.get(f"/api/items/{item['id']}/claims", headers=auth(owner)).json()["claims"]
    status = {c["id"]: c["status"] for c in claims}
    assert status[c1["id"]] == "approved" and status[c2["id"]] == "rejected"


def test_only_owner_or_admin_can_see_all_claims(client):
    owner = register(client, "mia")
    applicant = register(client, "nick")
    stranger = register(client, "olive")
    item = new_item(client, owner)
    client.post(f"/api/items/{item['id']}/claims", json={"note": "认领"}, headers=auth(applicant))

    assert client.get(f"/api/items/{item['id']}/claims", headers=auth(stranger)).status_code == 403
    assert client.get(f"/api/items/{item['id']}/claims", headers=auth(applicant)).status_code == 403
    owner_view = client.get(f"/api/items/{item['id']}/claims", headers=auth(owner))
    assert owner_view.status_code == 200 and len(owner_view.json()["claims"]) == 1

    mine = client.get("/api/claims/my", headers=auth(applicant))
    assert mine.status_code == 200 and mine.json()["claims"][0]["item_title"] == item["title"]


def test_reject_claim_keeps_item_published(client):
    owner = register(client, "peter")
    applicant = register(client, "queen")
    item = new_item(client, owner)
    claim = client.post(f"/api/items/{item['id']}/claims", json={"note": "试试"}, headers=auth(applicant)).json()

    rejected = client.post(f"/api/claims/{claim['id']}/reject", headers=auth(owner))
    assert rejected.status_code == 200 and rejected.json()["status"] == "rejected"
    assert client.get(f"/api/items/{item['id']}").json()["status"] == "published"

    again = client.post(f"/api/claims/{claim['id']}/approve", headers=auth(owner))
    assert again.status_code == 400


def test_complete_claim_flow_and_item_locked(client):
    owner = register(client, "rose")
    applicant = register(client, "sam")
    item = new_item(client, owner)
    claim = client.post(f"/api/items/{item['id']}/claims", json={"note": "来领"}, headers=auth(applicant)).json()

    assert client.post(f"/api/claims/{claim['id']}/complete", headers=auth(owner)).status_code == 400
    client.post(f"/api/claims/{claim['id']}/approve", headers=auth(owner))
    complete = client.post(f"/api/claims/{claim['id']}/complete", headers=auth(owner))
    assert complete.status_code == 200 and complete.json()["status"] == "completed"
    assert client.get(f"/api/items/{item['id']}").json()["status"] == "completed"

    assert client.post(f"/api/claims/{claim['id']}/complete", headers=auth(owner)).status_code == 400
    edit = client.put(f"/api/items/{item['id']}", json={"type": "found", "title": "已完成的启事不能改", "category_id": 1}, headers=auth(owner))
    assert edit.status_code == 400
    delete = client.delete(f"/api/items/{item['id']}", headers=auth(owner))
    assert delete.status_code == 400


def test_delete_item_rules(client):
    owner = register(client, "tina")
    other = register(client, "uma")
    item = new_item(client, owner)
    assert client.delete(f"/api/items/{item['id']}", headers=auth(other)).status_code == 403

    claim = client.post(f"/api/items/{item['id']}/claims", json={"note": "待处理"}, headers=auth(other)).json()
    client.post(f"/api/claims/{claim['id']}/reject", headers=auth(owner))
    ok = client.delete(f"/api/items/{item['id']}", headers=auth(owner))
    assert ok.status_code == 200 and client.get(f"/api/items/{item['id']}").status_code == 404
    assert client.post(f"/api/items/{item['id']}/claims", json={"note": "已删除"}, headers=auth(other)).status_code == 404


def test_clues_on_item(client):
    owner = register(client, "vic")
    user = register(client, "wendy")
    item = new_item(client, owner)

    assert client.post(f"/api/items/{item['id']}/clues", json={"content": "没有登录"}).status_code == 401
    added = client.post(f"/api/items/{item['id']}/clues", json={"content": "我好像在图书馆见过"}, headers=auth(user))
    assert added.status_code == 201 and added.json()["author"]["nickname"] == "测试用户"
    clues = client.get(f"/api/items/{item['id']}/clues").json()["clues"]
    assert len(clues) == 1 and clues[0]["content"] == "我好像在图书馆见过"

    client.post(f"/api/items/{item['id']}/close", headers=auth(owner))
    closed = client.post(f"/api/items/{item['id']}/clues", json={"content": "下架后留言"}, headers=auth(user))
    assert closed.status_code == 400


def test_stats_overview(client):
    owner = register(client, "xena")
    other = register(client, "yuri")
    a = new_item(client, owner, type="found")
    b = new_item(client, owner, type="lost", title="丢失水杯")
    claim = client.post(f"/api/items/{a['id']}/claims", json={"note": "领"}, headers=auth(other)).json()
    client.post(f"/api/claims/{claim['id']}/approve", headers=auth(owner))
    client.post(f"/api/claims/{claim['id']}/complete", headers=auth(owner))
    client.post(f"/api/items/{b['id']}/clues", json={"content": "线索"}, headers=auth(other))

    data = client.get("/api/stats/overview").json()
    assert data["items_total"] == 2
    assert data["by_status"]["completed"] == 1 and data["by_status"]["published"] == 1
    assert data["by_type"] == {"lost": 1, "found": 1}
    assert data["claims_total"] == 1 and data["clues_total"] == 1
    assert data["completion_rate"] == 50.0
    assert len(data["latest_items"]) == 2


def test_admin_category_permission(client):
    member = register(client, "zack")
    denied = client.post("/api/categories", json={"name": "运动器材"}, headers=auth(member))
    assert denied.status_code == 403 and "管理员" in denied.json()["error"]
    assert client.post("/api/categories", json={"name": "运动器材"}).status_code == 401

    admin = login(client, "admin", "admin123")
    created = client.post("/api/categories", json={"name": "运动器材"}, headers=auth(admin))
    assert created.status_code == 201 and created.json()["name"] == "运动器材"
    assert client.post("/api/categories", json={"name": "运动器材"}, headers=auth(admin)).status_code == 400
    names = [c["name"] for c in client.get("/api/categories").json()["categories"]]
    assert "运动器材" in names


def test_apply_claim_rejected_hint_by_status(client):
    owner = register(client, "amber")
    first = register(client, "blake")
    late = register(client, "casey")
    item = new_item(client, owner)
    claim = client.post(f"/api/items/{item['id']}/claims", json={"note": "先到"}, headers=auth(first)).json()
    client.post(f"/api/claims/{claim['id']}/approve", headers=auth(owner))

    resp = client.post(f"/api/items/{item['id']}/claims", json={"note": "后到"}, headers=auth(late))
    assert resp.status_code == 400 and "已有认领人" in resp.json()["error"]

    client.post(f"/api/claims/{claim['id']}/complete", headers=auth(owner))
    done = client.post(f"/api/items/{item['id']}/claims", json={"note": "再试"}, headers=auth(late))
    assert done.status_code == 400 and "已完成归还" in done.json()["error"]
