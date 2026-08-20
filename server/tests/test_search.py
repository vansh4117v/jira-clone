import pytest
from tests.conftest import make_task


class TestSearch:
    def test_exact_task_key_match(self, client, user_headers, project, task):
        resp = client.get(
            f"/projects/{project.id}/search",
            params={"q": f"TSK-{task.id}"},
            cookies=user_headers,
        )
        assert resp.status_code == 200
        results = resp.json()
        assert len(results) == 1
        assert results[0]["id"] == task.id

    def test_text_search_matches_title(self, client, db, user, user_headers, project):
        t = make_task(db, project, user, "Unique Flowline Title Here")
        resp = client.get(
            f"/projects/{project.id}/search",
            params={"q": "Flowline Title"},
            cookies=user_headers,
        )
        assert resp.status_code == 200
        assert any(r["id"] == t.id for r in resp.json())

    def test_empty_query_returns_empty(self, client, user_headers, project):
        resp = client.get(f"/projects/{project.id}/search", params={"q": ""}, cookies=user_headers)
        assert resp.status_code == 200
        assert resp.json() == []

    def test_non_member_cannot_search(self, client, user2_headers, project):
        resp = client.get(f"/projects/{project.id}/search", params={"q": "anything"}, cookies=user2_headers)
        assert resp.status_code == 403
