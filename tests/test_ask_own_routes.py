"""Ask about me (John, 14 December 2026), through /api/ask and the form: a question about the asker is answered
from their own account with no language model, for them alone and never kept; a tally is kept like any other
answer. No database, no language model: the reads are stubbed."""

from datetime import datetime, timezone

import pytest

from app import ask, ask_own, graph_ask, graph_ask_own, graph_own_posts, graph_questions, graph_search, routes_ask

SAME_SITE = {"sec-fetch-site": "same-origin"}
CLIMATE = {"key": "climate", "name": "Global climate coordination"}
POST = {"id": "post-secret-id", "text": "A carbon tax only works if every country joins.", "display_name": "Ada Tester",
        "anonymous": False, "created_at": datetime(2026, 10, 1, 9, 0, tzinfo=timezone.utc), "seed": None}
SOLUTION = {"key": "carbon tax", "name": "Carbon tax", "ties": ["approve"], "since": POST["created_at"],
            "own_post_ids": ["post-secret-id"], "issues": [CLIMATE], "newer": 0, "newest_post_id": None,
            "approves": 4, "opposes": 3, "supports": 0, "refutes": 0}


@pytest.fixture
def asking(member_app, switch, monkeypatch):
    graph = member_app.main.graph
    monkeypatch.setattr(graph, "issue_header", lambda key: {**CLIMATE, "parent_key": None, "parent_name": None,
                                                           "children": []} if key == "climate" else None)
    monkeypatch.setattr(graph, "post_structure", lambda ids: {
        "post-secret-id": [{"rel": "CLAIM", "to_key": "climate", "to_name": CLIMATE["name"], "homes": []}]})
    monkeypatch.setattr(graph_own_posts, "my_posts", lambda me, limit: [dict(POST)] if me == "acct:ada" else [])
    monkeypatch.setattr(graph_ask_own, "own_issues", lambda me: [{**CLIMATE, "post_ids": ["post-secret-id"]}])
    monkeypatch.setattr(graph_ask_own, "own_solutions", lambda me: [dict(SOLUTION)])
    monkeypatch.setattr(graph_ask_own, "tally", lambda which, issue_key=None, limit=10: [dict(SOLUTION)])
    monkeypatch.setattr(graph_ask, "posts_by_ids", lambda ids: [])
    monkeypatch.setattr(graph_search, "search_names", lambda query: [])
    monkeypatch.setattr(ask, "record_digest", lambda question, **kw: pytest.fail("no digest is read for these"))
    monkeypatch.setattr(ask, "issue_digest", lambda key, **kw: pytest.fail("no digest is read for these"))
    monkeypatch.setattr(ask, "answer", lambda *args, **kw: pytest.fail("the language model is never called for these"))
    monkeypatch.setattr(routes_ask, "_take", lambda key: pytest.fail("these questions are never counted"))
    member_app.kept = []
    monkeypatch.setattr(graph_questions, "keep", lambda text, issue, now, answer, person_key=None:
                        member_app.kept.append((text, issue, answer, person_key)) or "0f" * 16)
    monkeypatch.setattr(graph_questions, "keep_unanswered", lambda *args, **kw: pytest.fail("nothing is kept unanswered"))
    monkeypatch.setattr(graph_questions, "recent", lambda issue=None, limit=10: [])
    member_app.sign_in()
    switch(ask_enabled=True)  # no LLM_API_KEY: these answers need no language model
    return member_app


def post(client, body):
    return client.post("/api/ask", json=body, headers=SAME_SITE)


def test_who_am_i_is_answered_for_the_asker_alone_without_the_language_model(asking):
    response = post(asking.client, {"question": "Who am I?"})
    body = response.json()
    assert response.status_code == 200 and body["status"] == "answered" and body["personal"] is True
    assert body["paragraphs"][0]["text"].startswith("You are signed in as Ada Tester. You have posted 1 statement")
    assert body["question_id"] is None and asking.kept == []  # never kept, so never listed for anyone
    assert "post-secret-id" not in response.text and "acct:ada" not in response.text
    assert "ada@example.org" not in response.text
    kinds = {source["kind"] for source in body["sources"]}
    assert {"post", "issue", "solution"} <= kinds
    solution = next(source for source in body["sources"] if source["kind"] == "solution")
    assert solution["page"] == "/solutions/carbon%20tax" and solution["href"] == "/issues/climate"


def test_another_member_gets_their_own_account_never_someone_elses(asking):
    asking.sign_in(key="acct:ben", name="Ben Other", email="ben@example.org")
    body = post(asking.client, {"question": "What have I posted?"}).json()
    assert body["paragraphs"][0]["text"] == "You have not posted a statement yet."


def test_tell_me_more_follows_a_question_about_the_asker(asking):
    body = post(asking.client, {"question": "Tell me more", "earlier": ["Who am I?"]}).json()
    assert body["personal"] is True
    assert any(p["text"].startswith("Carbon tax, which you approve: approved by 4") for p in body["paragraphs"])


def test_on_the_passphrase_site_who_am_i_says_to_sign_in(asking, switch):
    switch(ask_enabled=True, accounts_enabled=False)
    asking.client.post("/enter", data={"passphrase": "gate words", "next": "/"}, follow_redirects=False)
    body = post(asking.client, {"question": "Who am I?"}).json()
    assert (body["status"], body["message"], body["paragraphs"]) == ("empty", ask_own.NOT_SIGNED_IN, [])
    assert body["message"] != ask.EMPTY and body["personal"] is True and asking.kept == []


def test_a_tally_is_kept_like_any_other_answer(asking, switch):
    switch(ask_enabled=True, home_enabled="on")
    body = post(asking.client, {"question": "Which proposed solution has the most approval?"}).json()
    assert body["status"] == "answered" and "personal" not in body and body["question_id"] == "0f" * 16
    assert body["paragraphs"][0]["text"] == ("Of all the solutions in the database, Carbon tax has the most "
                                             "approvals: approved by 4, opposed by 3.")
    text, issue, answer, asker = asking.kept[0]
    assert (text, issue, asker) == ("Which proposed solution has the most approval?", None, "acct:ada")
    assert answer["sources"][0]["kind"] == "solution" and "page" not in answer["sources"][0]


def test_a_tally_on_an_issue_page_is_about_that_issue(asking):
    body = post(asking.client, {"question": "Which solutions have the most approvals?", "issue": "climate"}).json()
    assert body["paragraphs"][0]["text"].startswith("Among the solutions proposed for Global climate coordination,")
    assert body["issue"] == "Global climate coordination" and asking.kept[0][1] == "climate"


def test_without_javascript_the_answer_comes_back_on_the_ask_page(asking):
    response = asking.client.post("/ask", data={"question": "Who am I?"}, headers=SAME_SITE)
    assert response.status_code == 200
    assert "You are signed in as Ada Tester." in response.text
    assert 'Issue: <a href="/issues/climate">Global climate coordination</a>.' in response.text
    assert 'Solution: <a href="/solutions/carbon%20tax">Carbon tax</a>.' in response.text
    assert "post-secret-id" not in response.text


def test_a_kept_tally_about_issues_shows_its_issue_sources_again(asking, monkeypatch):
    kept = {"paragraphs": [{"text": "The issue with the most posts is Global climate coordination, with 15 posts.",
                            "refs": [1]}], "partial": None,
            "sources": [routes_ask._kept(ask.Source("1", "issue", CLIMATE["name"], href="/issues/climate"))]}
    monkeypatch.setattr(graph_questions, "one", lambda question_id: {
        "text": "Which issue is most discussed?", "answer": kept, "asked_at": datetime(2026, 12, 14, tzinfo=timezone.utc),
        "issue_key": None, "issue_name": None, "solution_key": None, "evidence_key": None})
    response = asking.client.get("/ask/answers/" + "0f" * 16)
    assert response.status_code == 200
    assert 'Issue: <a href="/issues/climate">Global climate coordination</a>.' in response.text


def test_every_other_question_goes_on_as_before(asking):
    body = post(asking.client, {"question": "Why do people oppose the carbon tax?"}).json()
    assert body == {"message": routes_ask.NO_SERVICE}  # no key here, so the language model's own line
