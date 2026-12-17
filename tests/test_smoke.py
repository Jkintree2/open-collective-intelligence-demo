"""scripts/smoke.py against a fake site: read-only checks after a deploy. No network."""

import httpx

from scripts.smoke import GATED, asset_version, run

STATIC = {"app.css": b"body {}", "card.js": b"// card"}


def site(static=STATIC, version=None, cookie_ok="good", gate=lambda path: "/sign-in?next=" + path,
         about=False, ask=False, head=True, my_heading="My statements", guest=None, guest_home=None):
    seen = []

    def answer(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path))
        path, cookie = request.url.path, request.headers.get("cookie", "")
        if request.method == "HEAD" and not head:
            return httpx.Response(405)
        if path == "/health":
            return httpx.Response(200, json={"ok": True, "nodes": 7})
        if path == "/sign-in":
            return httpx.Response(200, text=f'<link href="/static/app.css?v={version or asset_version(static)}">Sign in')
        if path.startswith("/static/"):
            body = static.get(path.removeprefix("/static/"))
            return httpx.Response(200, content=body) if body is not None else httpx.Response(404)
        if path == "/forgot-password":
            return httpx.Response(200, text="Forgot your password?")
        if path == "/admin":
            return httpx.Response(401, headers={"www-authenticate": 'Basic realm="admin"'})
        if path == "/about" and about:
            return httpx.Response(200, text=about if isinstance(about, str) else "<h1>About this site</h1>")
        if path == "/ask" and ask:
            if cookie == f"oci_member={cookie_ok}" or ask == "open":
                return httpx.Response(200, text='<h1 id="ask-title">Ask the database</h1>')
            return httpx.Response(303, headers={"location": "https://site.example/sign-in?next=/ask"})
        if path == "/issues" and guest is not None and not cookie:
            return httpx.Response(200, text=guest)
        if path == "/" and guest_home is not None and not cookie:
            return httpx.Response(200, text=guest_home)
        if path == "/robots.txt" and guest is not None:
            return httpx.Response(200, text="User-agent: *\nDisallow: /\n")
        if path in GATED:
            if cookie == f"oci_member={cookie_ok}":
                pages = {"/": "Recent posts", "/issues": "Issues", "/my-statements": f"<h1>{my_heading}</h1>",
                         "/account": "<h1>My account</h1>"}
                return httpx.Response(200, text=pages.get(path, ""))
            return httpx.Response(303, headers={"location": "https://site.example" + gate(path)})
        return httpx.Response(404)
    return httpx.Client(base_url="https://site.example", transport=httpx.MockTransport(answer)), seen


def names(checks):
    return [check.name for check in checks]


def failed(checks):
    return [check.name for check in checks if not check.ok]


def test_a_site_running_the_commit_passes_with_read_only_requests():
    client, seen = site()
    checks = run(client, STATIC)
    assert failed(checks) == []
    assert {method for method, _ in seen} == {"GET", "HEAD"}
    assert {path for method, path in seen if method == "HEAD"} == {"/health", "/"}
    assert len(checks) == 2 + len(STATIC) + len(GATED) + 3 + 2 + 2
    assert "/about opens signed out (switched off)" in names(checks)
    assert "/ask signed out goes to sign in (switched off)" in names(checks)


def test_the_switched_pages_pass_when_on_and_say_so():
    client, _ = site(about=True, ask=True)
    checks = run(client, STATIC, cookie="good")
    assert failed(checks) == []
    assert {"/about opens signed out (switched on)", "/ask signed out goes to sign in (switched on)",
            "/ask signed in (switched on)"} <= set(names(checks))


def test_a_switched_page_that_is_broken_or_left_open_fails():
    client, _ = site(about="Something else", ask="open")
    assert failed(run(client, STATIC)) == ["/about opens signed out (switched on)",
                                           "/ask signed out goes to sign in (switched on)"]


def test_new_scripts_in_the_commit_are_checked_like_the_others():
    static = {**STATIC, "ask.js": b"// ask"}
    client, _ = site(static={**static, "ask.js": b"// older ask"})
    assert failed(run(client, static)) == ["scripts and style are this commit's", "/static/ask.js"]


def test_a_site_on_another_commit_fails_on_the_hash_and_the_changed_file():
    client, _ = site(static={**STATIC, "card.js": b"// older card"})
    assert failed(run(client, STATIC)) == ["scripts and style are this commit's", "/static/card.js"]


def test_a_page_left_open_signed_out_fails():
    client, _ = site(gate=lambda path: "/people" if path == "/people" else "/sign-in")
    assert failed(run(client, STATIC)) == ["/people signed out goes to sign in"]


def test_the_signed_in_pages_are_checked_only_with_a_cookie():
    client, _ = site()
    names = [check.name for check in run(client, STATIC, cookie="good")]
    assert "/my-statements signed in" in names and failed(run(client, STATIC, cookie="good")) == []
    assert failed(run(client, STATIC, cookie="stale")) == [f"{path} signed in" for path in
                                                          ("/", "/issues", "/my-statements", "/account")]


def test_a_site_that_refuses_the_uptime_monitors_head_check_fails():
    client, _ = site(head=False)
    assert failed(run(client, STATIC)) == ["HEAD /health (the uptime monitors' check)",
                                           "HEAD / signed out goes to sign in"]


def test_my_statements_may_read_my_posts_when_home_is_on_for_the_smoke_account():
    """v0.3 (John, 7 November): with Home on for the account whose cookie smoke uses, the page is "My posts"."""
    client, _ = site(my_heading="My posts")
    assert failed(run(client, STATIC, cookie="good")) == []
    client, _ = site(my_heading="Something else")
    assert failed(run(client, STATIC, cookie="good")) == ["/my-statements signed in"]


GUEST_PAGE = ('<meta name="robots" content="noindex"><h1>Issues</h1>'
              "<p>You are looking around without an account. To post, approve or ask a question, write to John.</p>")


def test_the_issues_page_may_open_for_guests_with_the_band_and_noindex():
    """GUEST_VIEW_ENABLED (15 December 2026): signed out, /issues opens as a guest's page; the line says so."""
    client, _ = site(guest=GUEST_PAGE)
    checks = run(client, STATIC, guest=True)
    assert failed(checks) == []
    assert "/issues signed out opens as a guest (guest view on)" in names(checks)
    assert "/robots.txt keeps search engines out (guest view on)" in names(checks)
    assert "/issues signed out goes to sign in" not in names(checks)


def test_the_guest_view_switched_on_by_mistake_or_lost_fails():
    """Fable's review, 15 December 2026: the check says which way the switch should be, and a mismatch fails."""
    client, _ = site(guest=GUEST_PAGE)
    assert failed(run(client, STATIC)) == ["/issues signed out goes to sign in"]
    client, _ = site()
    assert failed(run(client, STATIC, guest=True)) == ["/issues signed out opens as a guest (guest view on)",
                                                        "/robots.txt keeps search engines out (guest view on)"]


def test_an_issues_page_open_signed_out_without_the_band_or_noindex_fails():
    for page in ("<h1>Issues</h1>", GUEST_PAGE.replace('<meta name="robots" content="noindex">', "")):
        client, _ = site(guest=page)
        assert failed(run(client, STATIC, guest=True)) == ["/issues signed out opens as a guest (guest view on)"]


GUEST_HOME_PAGE = (GUEST_PAGE + '<form method="post" action="/guest/home" class="write" id="compose">'
                   '<button type="button" id="post" hidden disabled></button></form>')


def test_home_may_open_for_guests_with_the_band_noindex_and_a_box_that_cannot_post():
    """GUEST_HOME_ENABLED (guests on Home, 17 December 2026): signed out, / opens as a guest's Home, by GET and HEAD."""
    client, _ = site(guest=GUEST_PAGE, guest_home=GUEST_HOME_PAGE)
    checks = run(client, STATIC, guest=True, guest_home=True)
    assert failed(checks) == []
    assert "/ signed out opens as a guest's Home (guests on Home on)" in names(checks)
    assert "HEAD / signed out opens (guests on Home on)" in names(checks)
    assert "/ signed out goes to sign in" not in names(checks) and "HEAD / signed out goes to sign in" not in names(checks)


def test_guests_on_home_switched_on_by_mistake_or_lost_fails():
    client, _ = site(guest=GUEST_PAGE, guest_home=GUEST_HOME_PAGE)
    assert failed(run(client, STATIC, guest=True)) == ["/ signed out goes to sign in",
                                                        "HEAD / signed out goes to sign in"]
    client, _ = site(guest=GUEST_PAGE)
    assert failed(run(client, STATIC, guest=True, guest_home=True)) == [
        "/ signed out opens as a guest's Home (guests on Home on)", "HEAD / signed out opens (guests on Home on)"]


def test_a_guests_home_with_a_post_button_or_without_noindex_fails():
    for page in (GUEST_HOME_PAGE.replace(" hidden disabled", ""), GUEST_HOME_PAGE.replace("/guest/home", "/home"),
                 GUEST_HOME_PAGE.replace('<meta name="robots" content="noindex">', "")):
        client, _ = site(guest=GUEST_PAGE, guest_home=page)
        assert failed(run(client, STATIC, guest=True, guest_home=True)) == [
            "/ signed out opens as a guest's Home (guests on Home on)"]
