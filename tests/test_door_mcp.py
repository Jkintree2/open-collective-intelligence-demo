"""POST /mcp (v0.4): the door answers a standard Model Context Protocol client, as stateless JSON."""
import json
import logging
from types import SimpleNamespace

import pytest

from app import door, door_keys

KEY = "oci_" + "k" * 43
AUTH = {"authorization": f"Bearer {KEY}"}


@pytest.fixture
def mcp(member_app, switch, monkeypatch):
    switch(door_enabled=True)
    members = {door_keys.key_hash(KEY): {"key": "acct:ada", "name": "Ada Tester", "email": "ada@example.org",
                                         "write": False}}
    monkeypatch.setattr("app.graph_door.member_by_key", lambda key_hash: members.get(key_hash))
    calls = []

    def fake_call(member, name, arguments, *, site_url, request_id):
        calls.append((member, name, arguments, site_url))
        if name == "refuse":
            raise door.Refused("Please give a question in words.")
        if name == "boom":
            raise RuntimeError("secret detail")
        if name != "echo":
            raise door.UnknownTool(name)
        return "found: " + arguments.get("question", "")

    monkeypatch.setattr("app.door.call", fake_call)

    def post(body, headers=AUTH, raw=None):
        return member_app.client.post("/mcp", content=raw if raw is not None else json.dumps(body),
                                      headers={"content-type": "application/json", **headers})

    def rpc(method, params=None, id=1, headers=AUTH):
        message = {"jsonrpc": "2.0", "id": id, "method": method}
        if params is not None:
            message["params"] = params
        return post(message, headers)

    return SimpleNamespace(post=post, rpc=rpc, client=member_app.client, members=members, calls=calls)


def test_the_door_is_not_found_while_it_is_off(member_app):
    assert member_app.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                                  headers=AUTH).status_code == 404


def test_get_is_not_allowed(mcp):
    assert mcp.client.get("/mcp", headers=AUTH).status_code == 405


@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer oci_wrong"}, {"authorization": "Basic abc"}])
def test_no_key_or_a_wrong_key_is_refused_before_the_body_is_read(mcp, headers):
    answer = mcp.post(None, headers, raw="this is not JSON")
    assert answer.status_code == 401 and answer.headers["www-authenticate"] == "Bearer"


def test_a_withdrawn_key_is_refused_at_once(mcp):
    assert mcp.rpc("ping").status_code == 200
    mcp.members.clear()
    assert mcp.rpc("ping").status_code == 401


def test_the_member_cookie_opens_nothing(mcp, member_app):
    member_app.sign_in()
    assert mcp.rpc("ping", headers={}).status_code == 401


def test_another_sites_origin_is_refused(mcp):
    assert mcp.rpc("ping", headers={**AUTH, "origin": "https://evil.example"}).status_code == 403
    assert mcp.rpc("ping", headers={**AUTH, "origin": "http://testserver"}).status_code == 200
    assert mcp.rpc("ping", headers={**AUTH, "origin": "https://record.example"}).status_code == 200


def test_an_unknown_protocol_version_header_is_refused(mcp):
    assert mcp.rpc("ping", headers={**AUTH, "mcp-protocol-version": "1999-01-01"}).status_code == 400
    for version in ("2025-03-26", "2025-06-18", "2025-11-25"):
        assert mcp.rpc("ping", headers={**AUTH, "mcp-protocol-version": version}).status_code == 200


def test_a_body_that_is_not_json_is_a_parse_error(mcp):
    answer = mcp.post(None, raw="{nope")
    assert answer.status_code == 400 and answer.json()["error"]["code"] == -32700 and answer.json()["id"] is None


@pytest.mark.parametrize("body", [7, "ping", {}, {"jsonrpc": "1.0", "id": 1, "method": "ping"},
                                  {"jsonrpc": "2.0", "id": 1, "method": 5}, {"jsonrpc": "2.0", "id": [1], "method": "ping"},
                                  []])
def test_a_body_that_is_not_a_jsonrpc_message_is_an_invalid_request(mcp, body):
    answer = mcp.post(body)
    assert answer.status_code == 400 and answer.json()["error"]["code"] == -32600


def test_a_body_over_64_kb_is_too_large(mcp):
    assert mcp.post(None, raw=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping",
                                          "params": {"pad": "x" * 70000}})).status_code == 413


@pytest.mark.parametrize("message", [{"jsonrpc": "2.0", "method": "notifications/initialized"},
                                     {"jsonrpc": "2.0", "method": "notifications/cancelled", "params": {"requestId": 1}},
                                     {"jsonrpc": "2.0", "id": 4, "result": {}}])
def test_a_notification_or_a_response_gets_202_and_no_body(mcp, message):
    answer = mcp.post(message)
    assert answer.status_code == 202 and answer.content == b""


def test_initialize_answers_with_the_version_asked_for_when_it_is_served(mcp):
    for version in ("2025-03-26", "2025-06-18", "2025-11-25"):
        answer = mcp.rpc("initialize", {"protocolVersion": version, "capabilities": {},
                                        "clientInfo": {"name": "inspector", "version": "1"}})
        assert answer.status_code == 200 and answer.headers["content-type"] == "application/json"
        assert "mcp-session-id" not in answer.headers
        assert answer.json() == {"jsonrpc": "2.0", "id": 1, "result": {
            "protocolVersion": version, "capabilities": {"tools": {}},
            "serverInfo": {"name": "open-collective-intelligence", "version": "0.4"},
            "instructions": door.SERVER_INSTRUCTIONS}}


@pytest.mark.parametrize("params", [{"protocolVersion": "2030-01-01"}, {}, None, {"protocolVersion": 5}])
def test_initialize_offers_the_newest_version_for_any_other(mcp, params):
    assert mcp.rpc("initialize", params).json()["result"]["protocolVersion"] == "2025-11-25"


def test_ping_answers_an_empty_result_and_keeps_the_id(mcp):
    assert mcp.rpc("ping", id="abc").json() == {"jsonrpc": "2.0", "id": "abc", "result": {}}


def test_tools_list_gives_the_doors_tools(mcp, monkeypatch):
    monkeypatch.setattr("app.door.TOOLS", [{"name": "echo"}])
    assert mcp.rpc("tools/list").json()["result"] == {"tools": [{"name": "echo"}]}


def test_a_tool_call_returns_its_text(mcp):
    answer = mcp.rpc("tools/call", {"name": "echo", "arguments": {"question": "rents"}})
    assert answer.json()["result"] == {"content": [{"type": "text", "text": "found: rents"}], "isError": False}
    member, name, arguments, site_url = mcp.calls[0]
    assert (member.key, member.name, member.write, site_url) == ("acct:ada", "Ada Tester", False, "https://record.example")


def test_a_tool_call_with_no_arguments_gets_an_empty_set(mcp):
    assert mcp.rpc("tools/call", {"name": "echo"}).json()["result"]["content"][0]["text"] == "found: "


def test_an_unknown_tool_is_an_invalid_params_error(mcp):
    error = mcp.rpc("tools/call", {"name": "nope", "arguments": {}}).json()["error"]
    assert error == {"code": -32602, "message": "Unknown tool: nope"}


@pytest.mark.parametrize("params", [None, {}, {"name": 5}, {"name": "echo", "arguments": "rents"}, ["echo"]])
def test_a_malformed_tool_call_is_an_invalid_params_error(mcp, params):
    answer = mcp.rpc("tools/call", params)
    assert answer.status_code == 200 and answer.json()["error"]["code"] == -32602 and mcp.calls == []


def test_a_refused_tool_call_is_a_result_marked_as_an_error(mcp):
    result = mcp.rpc("tools/call", {"name": "refuse", "arguments": {}}).json()["result"]
    assert result == {"content": [{"type": "text", "text": "Please give a question in words."}], "isError": True}


def test_a_tool_that_breaks_gives_a_plain_sentence_and_never_a_500(mcp):
    answer = mcp.rpc("tools/call", {"name": "boom", "arguments": {}})
    result = answer.json()["result"]
    assert answer.status_code == 200 and result["isError"] is True
    assert "secret detail" not in answer.text and result["content"][0]["text"] == door.WENT_WRONG


def test_any_other_method_is_not_found(mcp):
    assert mcp.rpc("resources/list").json()["error"]["code"] == -32601


def test_an_array_of_messages_is_answered_in_order(mcp):
    answer = mcp.post([{"jsonrpc": "2.0", "id": 1, "method": "ping"},
                       {"jsonrpc": "2.0", "method": "notifications/initialized"},
                       {"jsonrpc": "2.0", "id": 2, "method": "nope"}, 7])
    body = answer.json()
    assert answer.status_code == 200 and [m.get("id") for m in body] == [1, 2, None]
    assert body[0]["result"] == {} and body[1]["error"]["code"] == -32601 and body[2]["error"]["code"] == -32600


def test_an_array_of_notifications_only_gets_202(mcp):
    assert mcp.post([{"jsonrpc": "2.0", "method": "notifications/initialized"}]).status_code == 202


def test_a_key_is_never_logged(mcp, caplog):
    with caplog.at_level(logging.DEBUG):
        mcp.rpc("tools/call", {"name": "echo", "arguments": {"question": "rents in my street"}})
        mcp.rpc("ping", headers={"authorization": "Bearer oci_wrongwrongwrong"})
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert KEY not in logged and door_keys.key_hash(KEY) not in logged and "oci_wrong" not in logged
    assert "rents in my street" not in logged and '"tool": "echo"' in logged


def test_the_member_a_key_names_is_never_an_administrator(mcp):
    mcp.members[door_keys.key_hash(KEY)]["admin"] = True
    mcp.rpc("tools/call", {"name": "echo", "arguments": {}})
    assert not hasattr(mcp.calls[0][0], "admin")


def test_the_real_door_refuses_a_tool_it_does_not_have():
    with pytest.raises(door.UnknownTool):
        door.call(door.DoorMember("acct:ada", "Ada Tester", False), "no_such_tool", {}, site_url="https://x.example",
                  request_id=None)


def test_a_body_nested_too_deep_to_read_is_a_parse_error_and_never_a_500(mcp):
    answer = mcp.post(None, raw="[" * 30000)
    assert answer.status_code == 400 and answer.json()["error"]["code"] == -32700


# Branch check, 12 December 2026.
@pytest.mark.parametrize("method, path", [("GET", "/mcp"), ("DELETE", "/mcp"), ("PUT", "/mcp"), ("OPTIONS", "/mcp"),
                                          ("POST", "/mcp/search"), ("GET", "/account/key"), ("GET", "/mcp/post"),
                                          ("GET", "/account/key/withdraw"), ("GET", "/account/key/write")])
def test_no_other_method_shows_the_door_while_it_is_off(member_app, switch, method, path):
    off = member_app.client.request(method, path, headers=AUTH)
    assert off.status_code == 404 and "allow" not in off.headers
    switch(door_enabled=True)
    on = member_app.client.request(method, path, headers=AUTH)
    assert on.status_code == 405 and on.headers["allow"] == ("GET" if path == "/mcp/search" else "POST")


@pytest.mark.parametrize("path, send", [("/mcp", "post"), ("/mcp/search?q=housing", "get")])
def test_a_database_that_cannot_be_read_answers_the_app_and_not_with_a_page(mcp, monkeypatch, caplog, path, send):
    def asleep(key_hash):
        raise RuntimeError("secret detail")

    monkeypatch.setattr("app.graph_door.member_by_key", asleep)
    with caplog.at_level(logging.ERROR, logger="oci"):
        answer = getattr(mcp.client, send)(path, headers=AUTH)
    assert answer.status_code == 503 and answer.headers["retry-after"] == "60" and answer.content == b""
    assert "secret detail" not in caplog.text and KEY not in caplog.text
    assert door.wrong_keys.times == []  # not a wrong key: nothing is counted against anyone


def test_a_flood_of_wrong_keys_stops_reading_the_database(mcp, monkeypatch):
    monkeypatch.setattr(door, "wrong_keys", door.WrongKeys(count=3))
    looked_up = []
    members = dict(mcp.members)
    monkeypatch.setattr("app.graph_door.member_by_key", lambda key_hash: looked_up.append(key_hash) or members.get(key_hash))
    assert mcp.rpc("ping").status_code == 200  # a key that works, before the flood
    for number in range(3):
        assert mcp.rpc("ping", headers={"authorization": f"Bearer oci_wrong{number}"}).status_code == 401
    assert len(looked_up) == 4
    refused = mcp.rpc("ping", headers={"authorization": "Bearer oci_another"})
    assert refused.status_code == 429 and refused.headers["retry-after"] == "60" and refused.content == b""
    assert mcp.client.get("/mcp/search?q=housing", headers={"authorization": "Bearer oci_another"}).status_code == 429
    assert len(looked_up) == 4  # the two refused were not looked up
    assert mcp.rpc("ping").status_code == 200  # the key that worked before still does
    assert mcp.rpc("ping", headers={}).status_code == 401  # no key is still only "no key"


def test_wrong_keys_are_forgotten_after_their_minute_and_a_withdrawn_key_is_not_remembered():
    wrong = door.WrongKeys(count=2, period=60)
    wrong.note("a", False, now=0)
    wrong.note("b", False, now=1)
    assert wrong.closed_to("c", now=2) and not wrong.closed_to("c", now=61.5)
    wrong.note("good", True)
    wrong.note("x", False, now=100)
    wrong.note("y", False, now=100)
    assert not wrong.closed_to("good", now=101)
    wrong.note("good", False, now=101)  # withdrawn since: it opens nothing now
    assert wrong.closed_to("good", now=102)


# POST /mcp/post: the door with post_statement alone, for an app that asks its questions through its search
# setting (Hanami, 12 December 2026).
def post_only(mcp, method, params=None, headers=AUTH):
    message = {"jsonrpc": "2.0", "id": 1, "method": method, **({"params": params} if params is not None else {})}
    return mcp.client.post("/mcp/post", content=json.dumps(message),
                           headers={"content-type": "application/json", **headers})


def test_the_posting_address_is_not_found_while_the_door_is_off(member_app):
    assert member_app.client.post("/mcp/post", json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                                  headers=AUTH).status_code == 404


def test_the_posting_address_lists_post_statement_alone_in_words_of_its_own(mcp):
    tools = post_only(mcp, "tools/list").json()["result"]["tools"]
    assert [tool["name"] for tool in tools] == ["post_statement"]
    whole = next(tool for tool in door.TOOLS if tool["name"] == "post_statement")
    assert tools[0]["inputSchema"] == whole["inputSchema"] and set(tools[0]) == set(whole)
    assert tools[0]["description"] == door.POST_ONLY_DESCRIPTION != whole["description"]
    assert "Never use it for a question" in tools[0]["description"] and len(json.dumps(tools)) <= 4096
    # 12 December 2026: without these words a small language model wrote evidence of its own into the form.
    assert "never add a source, a report or a reason of your own" in tools[0]["description"]
    # and with these it kept the evidence a statement does cite (6 forms in 6, the same day).
    assert "copy what the statement itself cites" in tools[0]["description"]
    # The whole door is as it was.
    assert mcp.rpc("tools/list").json()["result"]["tools"] == door.TOOLS


@pytest.mark.parametrize("name", ["search_records", "open_item", "echo"])
def test_the_posting_address_runs_no_other_tool(mcp, name):
    answer = post_only(mcp, "tools/call", {"name": name, "arguments": {"question": "rents"}}).json()
    assert answer["error"] == {"code": -32602, "message": f"Unknown tool: {name}"} and mcp.calls == []


def test_the_posting_address_hands_post_statement_to_the_same_tool(mcp, monkeypatch):
    seen = []
    monkeypatch.setattr("app.door.call", lambda member, name, arguments, **kw: seen.append((member, name, arguments))
                        or "Added to the database. https://record.example/")
    answer = post_only(mcp, "tools/call", {"name": "post_statement", "arguments": {"text": "Rents doubled."}}).json()
    assert answer["result"] == {"content": [{"type": "text", "text": "Added to the database. https://record.example/"}],
                                "isError": False}
    (member, name, arguments), = seen
    assert (member.key, member.write, name, arguments) == ("acct:ada", False, "post_statement", {"text": "Rents doubled."})


def test_the_posting_address_is_the_same_door_in_every_other_way(mcp):
    assert post_only(mcp, "ping", headers={}).status_code == 401
    assert post_only(mcp, "ping", headers={**AUTH, "origin": "https://elsewhere.example"}).status_code == 403
    assert post_only(mcp, "ping").json() == {"jsonrpc": "2.0", "id": 1, "result": {}}
    started = post_only(mcp, "initialize", {"protocolVersion": "2025-06-18"}).json()["result"]
    assert started["protocolVersion"] == "2025-06-18" and started["capabilities"] == {"tools": {}}
