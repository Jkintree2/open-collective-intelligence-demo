import pytest

from app.config import DEFAULT_SITE_NAME, SITE_SENTENCE, load_settings

FULL = {
    "DEMO_PASSPHRASE": "three plain words",
    "SECRET_KEY": "secret",
    "ADMIN_TOKEN": "admin",
    "NEO4J_URI": "neo4j://localhost:7687",
    "NEO4J_USERNAME": "neo4j",
    "NEO4J_PASSWORD": "localpass",
}


def test_missing_variable_stops_startup_naming_it():
    env = dict(FULL)
    del env["DEMO_PASSPHRASE"]
    with pytest.raises(SystemExit) as raised:
        load_settings(env)
    assert str(raised.value) == "DEMO_PASSPHRASE is not set"


def test_empty_variable_counts_as_missing():
    env = dict(FULL, SECRET_KEY="")
    with pytest.raises(SystemExit, match="SECRET_KEY is not set"):
        load_settings(env)


def test_defaults_apply_when_optional_variables_are_absent():
    settings = load_settings(FULL)
    assert settings.site_name == DEFAULT_SITE_NAME
    assert settings.site_sentence == SITE_SENTENCE
    assert settings.neo4j_database == "neo4j"
    assert settings.app_env == "production"
    assert settings.llm_base_url == "https://api.deepseek.com"
    assert settings.llm_model == "deepseek-v4-flash"
    assert settings.llm_api_key is None



def test_the_sentence_at_the_top_is_the_sites_own_whatever_render_holds():
    """2 November 2026: a tester's wording, which John liked, lightly adjusted. Render's SITE_SENTENCE still
    holds the old sentence and is no longer read, so the site's own sentence shows."""
    assert SITE_SENTENCE == ("Write what you think about an issue that matters to you. Your issue, your claim, "
                             "and any evidence and solution will be pulled out for you to check, then added to a "
                             "database everyone here shares.")
    settings = load_settings(dict(FULL, SITE_SENTENCE="Write what you think. We will pull out the issue."))
    assert settings.site_sentence == SITE_SENTENCE

def test_accounts_are_off_unless_switched_on():
    from app.config import load_settings
    base = {name: "x" for name in ("DEMO_PASSPHRASE", "SECRET_KEY", "ADMIN_TOKEN", "NEO4J_URI",
                                   "NEO4J_USERNAME", "NEO4J_PASSWORD")}
    base["SITE_URL"] = "https://record.example"
    assert load_settings(base).accounts_enabled is False
    for value in ("true", "TRUE", "1", "yes"):
        assert load_settings({**base, "ACCOUNTS_ENABLED": value}).accounts_enabled is True
    assert load_settings({**base, "ACCOUNTS_ENABLED": "false"}).accounts_enabled is False


def test_mail_and_link_settings(monkeypatch):
    from app.config import load_settings
    base = {name: "x" for name in ("DEMO_PASSPHRASE", "SECRET_KEY", "ADMIN_TOKEN", "NEO4J_URI",
                                   "NEO4J_USERNAME", "NEO4J_PASSWORD")}
    settings = load_settings({**base, "SITE_URL": "https://record.example/", "MAIL_FROM": "John <j@example.org>",
                              "GMAIL_CLIENT_ID": "id", "GMAIL_CLIENT_SECRET": "s", "GMAIL_REFRESH_TOKEN": "r",
                              "MAIL_CONSOLE": "1"})
    assert settings.site_url == "https://record.example" and settings.mail_from == "John <j@example.org>"
    assert (settings.gmail_client_id, settings.gmail_client_secret, settings.gmail_refresh_token) == ("id", "s", "r")
    assert settings.mail_console is True
    with pytest.raises(SystemExit, match="SITE_URL is not set"):
        load_settings({**base, "ACCOUNTS_ENABLED": "true"})


def _accounts_env(site_url, **extra):
    base = {name: "x" for name in ("DEMO_PASSPHRASE", "SECRET_KEY", "ADMIN_TOKEN", "NEO4J_URI",
                                   "NEO4J_USERNAME", "NEO4J_PASSWORD")}
    return {**base, "ACCOUNTS_ENABLED": "true", "SITE_URL": site_url, **extra}


def test_site_url_must_be_https_with_accounts_on():
    from app.config import load_settings
    assert load_settings(_accounts_env("https://record.example")).site_url == "https://record.example"
    with pytest.raises(SystemExit, match="SITE_URL must start with https://"):
        load_settings(_accounts_env("http://record.example"))
    with pytest.raises(SystemExit, match="SITE_URL must start with https://"):
        load_settings(_accounts_env("record.example"))


def test_site_url_may_be_http_on_this_machine_only_when_local():
    from app.config import load_settings
    for url in ("http://localhost:8000", "http://127.0.0.1:8000", "http://localhost", "http://127.0.0.1"):
        assert load_settings(_accounts_env(url, APP_ENV="local")).site_url == url
        with pytest.raises(SystemExit, match="SITE_URL must start with https://"):
            load_settings(_accounts_env(url))
    for url in ("http://localhost.example.org", "http://localhost.evil.example:8000", "http://127.0.0.1.evil.example"):
        with pytest.raises(SystemExit, match="SITE_URL must start with https://"):
            load_settings(_accounts_env(url, APP_ENV="local"))


def test_site_url_is_not_checked_with_accounts_off():
    from app.config import load_settings
    env = _accounts_env("http://record.example", ACCOUNTS_ENABLED="false")
    assert load_settings(env).site_url == "http://record.example"


def test_the_door_is_off_unless_set_and_never_on_without_accounts():
    assert load_settings(FULL).door_enabled is False
    assert load_settings({**FULL, "DOOR_ENABLED": "true"}).door_enabled is False
    on = {**FULL, "DOOR_ENABLED": "true", "ACCOUNTS_ENABLED": "true", "SITE_URL": "https://x.example"}
    assert load_settings(on).door_enabled is True
    assert load_settings({**on, "DOOR_ENABLED": "no"}).door_enabled is False


@pytest.mark.parametrize("field, variable", [("place_prefill_enabled", "PLACE_PREFILL_ENABLED"),
                                             ("place_reading_enabled", "PLACE_READING_ENABLED")])
def test_the_place_prefill_switches_are_off_unless_set_and_never_on_without_places(field, variable):
    # 19 December 2026 (John, "Location"): the Place row filled in for the writer, phases A and C
    # (PLACE_PREFILL_ENABLED) and phase B (PLACE_READING_ENABLED). Each needs PLACES_ENABLED.
    assert getattr(load_settings(FULL), field) is False
    assert getattr(load_settings({**FULL, variable: "true"}), field) is False
    assert getattr(load_settings({**FULL, "PLACES_ENABLED": "true"}), field) is False
    assert getattr(load_settings({**FULL, variable: "true", "PLACES_ENABLED": "true"}), field) is True
    assert getattr(load_settings({**FULL, variable: "no", "PLACES_ENABLED": "true"}), field) is False
