"""Ask about me (John, 14 December 2026): the rules that recognise a question about the asker or a tally, and the
answers built from stubbed rows. No database and no language model."""

import re
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app import ask, ask_own, graph, graph_ask, graph_ask_own, graph_own_posts, graph_questions, graph_search

ADA = SimpleNamespace(key="acct:ada", name="Ada Tester")
CLIMATE = {"key": "climate", "name": "Global climate coordination"}


def at(day: int) -> datetime:
    return datetime(2026, 10, day, 9, 0, tzinfo=timezone.utc)


POSTS = [
    {"id": "p3", "text": "Homes are a right under Article 25 of the UDHR.", "display_name": "Ada Tester",
     "anonymous": False, "created_at": at(18), "seed": None},
    {"id": "p2", "text": "A secret thought about the Earth Charter, principle 7d.", "display_name": None,
     "anonymous": True, "created_at": at(8), "seed": None},
    {"id": "p1", "text": "A carbon tax only works if every country joins.", "display_name": "Ada Tester",
     "anonymous": False, "created_at": at(1), "seed": None},
]


def solution(name, ties, approves, opposes, **more):
    return {"key": name.lower(), "name": name, "ties": ties, "since": at(1), "own_post_ids": [], "issues": [CLIMATE],
            "newer": 0, "newest_post_id": None, "approves": approves, "opposes": opposes, "supports": 0, "refutes": 0,
            **more}


SOLUTIONS = [solution("Carbon fee", ["propose", "approve"], 1, 0),
             solution("Carbon tax", ["approve"], 4, 3, supports=2, refutes=1, newer=2, newest_post_id="o1"),
             solution("Border charge", ["oppose"], 3, 1, refutes=1)]
OTHERS = [{"id": "o1", "text": "The tax falls hardest on the poor.", "display_name": "Ben Hart", "anonymous": False,
           "created_at": at(17), "seed": None, "edited_at": None}]


@pytest.fixture
def record(monkeypatch):
    """Ada's own rows, and the counts, as the reads would give them."""
    held = SimpleNamespace(posts=list(POSTS), solutions=list(SOLUTIONS), questions=[], found=[], asked=[],
                           issues=[{**CLIMATE, "post_ids": ["p1"]}])
    monkeypatch.setattr(graph, "driver", lambda: pytest.fail("No offline test may open a database"))
    monkeypatch.setattr(graph_own_posts, "my_posts", lambda me, limit: held.asked.append(me) or held.posts[:limit])
    monkeypatch.setattr(graph_ask_own, "own_issues", lambda me: held.issues)
    monkeypatch.setattr(graph_ask_own, "own_solutions", lambda me: held.solutions)
    monkeypatch.setattr(graph_questions, "mine", lambda me, limit: held.questions)
    monkeypatch.setattr(graph_ask, "posts_by_ids", lambda ids: [post for post in OTHERS if post["id"] in ids])
    monkeypatch.setattr(graph, "post_structure", lambda ids: {
        "p1": [{"rel": "CLAIM", "to_key": "climate", "to_name": "Global climate coordination", "homes": []}],
        "o1": [{"rel": "OPPOSE", "to_key": "carbon tax", "to_name": "Carbon tax", "homes": [CLIMATE]}]})
    by = {"approved": lambda row: (-row["approves"], row["opposes"]), "opposed": lambda row: (-row["opposes"], row["approves"])}
    wanted = {"approved": "approves", "opposed": "opposes"}
    monkeypatch.setattr(graph_ask_own, "tally", lambda which, issue_key=None, limit=10: sorted(
        [row for row in held.solutions if row[wanted[which]]], key=by[which])[:limit])
    monkeypatch.setattr(graph_ask_own, "most_discussed", lambda limit=10: [
        {"key": "climate", "name": "Global climate coordination", "posts": 15},
        {"key": "homes", "name": "Homelessness", "posts": 5}, {"key": "veto", "name": "Security Council veto", "posts": 1}])
    monkeypatch.setattr(graph_search, "search_names", lambda query: held.found)
    return held


def texts(reply):
    return [paragraph["text"] for paragraph in reply.paragraphs]


@pytest.mark.parametrize("question, facets, status", [
    ("Who am I?", ("who",), False),
    ("When I ask, who am I? You should be able to answer with my name.", ("who",), False),
    ("What is my name?", ("who",), False),
    ("What do you know about me?", ("who",), False),
    ("What does the database say about me?", ("who",), False),
    ("What have I posted?", ("posted",), False),
    ("How many statements have I written?", ("posted",), False),
    ("What have I approved?", ("approved",), False),
    ("Which solutions did I approve?", ("approved",), False),
    ("List the solutions I oppose", ("opposed",), False),
    ("What have I proposed?", ("proposed",), False),
    ("What have I approved and opposed?", ("approved", "opposed"), False),
    ("What is the status of solutions that I have approved?", ("approved",), True),
    ("How are my solutions doing?", ("proposed",), True),
    ("What are my positions?", ("approved", "opposed"), False),
    ("Which principles do I cite in my statements?", ("principles",), False),
    ("Which articles have I cited?", ("principles",), False),
])
def test_a_question_about_the_asker_is_recognised(question, facets, status):
    intent = ask_own.read(question)
    assert intent and intent.me and (intent.facets, intent.status) == (facets, status)


@pytest.mark.parametrize("question, which", [
    ("Which proposed solution has the most approval?", "approved"),
    ("Which solutions have the most approvals?", "approved"),
    ("What is the most approved solution?", "approved"),
    ("Which solution has the most support?", "approved"),
    ("Which solution is most opposed?", "opposed"),
    ("Which solution has the most opposition?", "opposed"),
    ("Which issue is most discussed?", "discussed"),
    ("What is the most discussed issue?", "discussed"),
    ("Which issue has the most posts?", "discussed"),
    ("Which issue has been discussed the most?", "discussed"),
    ("Which issue has received the most posts?", "discussed"),
])
def test_a_tally_is_recognised(question, which):
    intent = ask_own.read(question)
    assert intent and not intent.me and intent.which == which


@pytest.mark.parametrize("question", [
    "Why do people oppose these solutions?",
    "Who has approved the most solutions?",  # counts people, not solutions
    "Which person has proposed the most approved solutions?",
    "I support a carbon tax. What do others think?",
    "I oppose the veto.",
    "What should I do about climate change?",
    "What do I need to know about the veto?",
    "Why is the carbon tax the most opposed solution?",
    "What reasons do people give for the most approved solution?",
    "What do most people say about the veto?",
    "What does the UDHR say about privacy?",
    "Which language model is being used by the prototype?",
    "What time is it?",
    "Tell me more",
])
def test_every_other_question_goes_on_to_the_language_model(question, record):
    assert ask_own.read(question) is None
    assert ask_own.answer(question, [], ADA) is None


def test_who_am_i_names_the_asker_and_what_the_database_holds_of_theirs(record):
    reply = ask_own.answer("Who am I?", [], ADA)
    assert reply.status == "answered" and reply.personal
    assert record.asked == ["acct:ada"]  # read by the sign-in's key, never by anything typed
    assert texts(reply) == [
        "You are signed in as Ada Tester. You have posted 3 statements, the newest on 18 October 2026. "
        "You raised 1 issue: Global climate coordination.",
        "You have proposed 1 solution, and you approve 2 and oppose 1.",
        "Your statements and questions cite Article 25 of the Universal Declaration of Human Rights and "
        "Principle 7d of the Earth Charter."]
    kinds = [(source.kind, source.name) for source in reply.sources]
    assert ("post", "Ada Tester") in kinds and ("post", "Anonymous") in kinds  # their own anonymous post, unnamed
    assert ("issue", "Global climate coordination") in kinds and ("solution", "Carbon tax") in kinds
    assert ("document", "Universal Declaration of Human Rights") in kinds and ("document", "The Earth Charter") in kinds
    by_name = {source.name: source for source in reply.sources}
    assert by_name["Carbon tax"].page == "/solutions/carbon%20tax"
    assert by_name["Global climate coordination"].href == "/issues/climate"
    assert by_name["The Earth Charter"].href == "/about#earth-charter"
    # Sources are numbered in the order first cited, and no id of a post reaches the page as a source's id.
    assert [source.id for source in reply.sources] == [str(n) for n in range(1, len(reply.sources) + 1)]
    assert reply.paragraphs[0]["refs"][0] == 1


def test_who_am_i_with_nothing_in_the_database_still_gives_the_name(record):
    record.posts, record.solutions, record.issues = [], [], []
    reply = ask_own.answer("Who am I?", [], ADA)
    assert texts(reply) == ["You are signed in as Ada Tester. The database holds no statements, solutions or "
                            "positions of yours yet."]
    assert reply.sources == []


def test_signed_out_the_site_says_it_cannot_tell_who_is_asking(record):
    reply = ask_own.answer("Who am I?", [], None)
    assert (reply.status, reply.message, reply.personal) == ("empty", ask_own.NOT_SIGNED_IN, True)
    assert reply.message != ask.EMPTY and "sign" in reply.message.lower()
    assert record.asked == []  # nothing is read for nobody


def test_the_status_of_approved_solutions_is_where_support_stands_never_a_decision(record):
    reply = ask_own.answer("What is the status of solutions that I have approved?", [], ADA)
    assert texts(reply) == [
        "You approve 2 solutions. The database keeps no decisions, so their status is where support stands today.",
        "Carbon fee: approved by 1, opposed by 0. No evidence speaks to it yet. No one else has posted about it "
        "since your own last post or position on it.",
        "Carbon tax: approved by 4, opposed by 3. 2 pieces of evidence support it and 1 refutes it. Others have "
        "posted about it 2 times since your own last post or position on it, the newest on 17 October 2026."]
    assert [source.name for source in reply.sources] == ["Carbon fee", "Carbon tax", "Ben Hart"]
    assert not re.search(r"\b(decided|adopted|passed|rejected|won|lost)\b", " ".join(texts(reply)))


def test_what_have_i_posted_approved_opposed_and_proposed(record):
    assert texts(ask_own.answer("What have I posted?", [], ADA)) == [
        "You have posted 3 statements, the newest on 18 October 2026. You raised 1 issue: Global climate coordination."]
    assert texts(ask_own.answer("What have I opposed?", [], ADA)) == [
        "You oppose 1 solution.", "Border charge: approved by 3, opposed by 1."]
    assert texts(ask_own.answer("What have I proposed?", [], ADA))[0] == "You have proposed 1 solution."
    record.solutions = [SOLUTIONS[0]]
    assert texts(ask_own.answer("What have I opposed?", [], ADA)) == ["You do not oppose any solution yet."]
    record.posts = []
    assert texts(ask_own.answer("What have I posted?", [], ADA)) == ["You have not posted a statement yet."]


def test_tell_me_more_after_who_am_i_gives_each_solution(record):
    reply = ask_own.answer("Tell me more", ["Why oppose the veto?", "Who am I?"], ADA)
    assert reply.personal and len(reply.paragraphs) == 7
    assert texts(reply)[4].startswith("Carbon fee, which you proposed and approve: approved by 1, opposed by 0.")
    assert texts(reply)[6].startswith("Border charge, which you oppose: approved by 3, opposed by 1. 1 piece of "
                                      "evidence refutes it and none supports it.")
    # Only straight after a question about the asker; after any other question it goes on to the language model.
    assert ask_own.answer("Tell me more", ["Who am I?", "Why oppose the veto?"], ADA) is None
    assert ask_own.answer("Tell me more", ["Which solution is most opposed?"], ADA) is None


def test_a_long_list_is_cut_and_says_how_to_get_the_rest(record):
    record.solutions = [solution(f"Plan {n}", ["approve"], n, 0) for n in range(1, 8)]
    short = texts(ask_own.answer("What have I approved?", [], ADA))
    assert len(short) == 1 + ask_own.SHORT + 1
    assert short[-1] == "There are 2 more; ask “Tell me more” for a longer list."
    assert len(texts(ask_own.answer("Tell me more", ["What have I approved?"], ADA))) == 1 + 7


def test_the_articles_and_principles_cited_come_from_statements_and_questions(record):
    assert ask_own.cited(["Article 25 of the UDHR and article 3.", "Earth Charter, Article 7d", "Principle 16",
                          "The statement of purpose says so.", "Human rights matter."]) == {
        "D2": ["Article 25", "Article 3"], "D3": ["Article 7d", "Principle 16"], "D1": []}
    record.posts = [POSTS[2]]
    record.questions = [{"text": "Does a carbon tax fit Principle 6 of the Earth Charter?"}]
    assert texts(ask_own.answer("Which principles do I cite?", [], ADA)) == [
        "Your statements and questions cite Principle 6 of the Earth Charter."]
    record.questions = []
    assert texts(ask_own.answer("Which principles do I cite?", [], ADA)) == [
        "Your statements and questions cite no article or principle of the guiding documents yet."]


def test_the_most_approved_and_the_most_opposed_solution(record):
    reply = ask_own.answer("Which proposed solution has the most approval?", [], ADA)
    assert not reply.personal
    assert texts(reply) == ["Of all the solutions in the database, Carbon tax has the most approvals: approved by 4, "
                            "opposed by 3. Next come Border charge (approved by 3, opposed by 1) and Carbon fee "
                            "(approved by 1, opposed by 0)."]
    assert [(source.kind, source.name, source.page) for source in reply.sources][0] == (
        "solution", "Carbon tax", "/solutions/carbon%20tax")
    assert texts(ask_own.answer("Which solution is most opposed?", [], None)) == [
        "Of all the solutions in the database, Carbon tax has the most opposition: opposed by 3, approved by 4. "
        "Next comes Border charge (opposed by 1, approved by 3)."]


def test_solutions_that_share_the_lead_are_named_together(record):
    record.solutions = [solution("A plan", ["approve"], 3, 0), solution("B plan", ["approve"], 3, 1),
                        solution("C plan", ["approve"], 1, 0)]
    assert texts(ask_own.answer("Which solution has the most approval?", [], ADA)) == [
        "Of all the solutions in the database, 2 share the most approvals, 3 each: A plan (approved by 3, opposed by "
        "0) and B plan (approved by 3, opposed by 1). Next comes C plan (approved by 1, opposed by 0)."]
    record.solutions = []
    assert texts(ask_own.answer("Which solution has the most approval?", [], ADA)) == [
        "No solution in the database has been approved by anyone yet."]


def test_a_tally_in_johns_own_words_counts_the_whole_database(record):
    # John, 14 December 2026: "has received" went to the language model, its "received" taken for an issue's name.
    record.found = [{"label": "Solution", "key": "carbon tax", "name": "Carbon tax"}]
    whole = texts(ask_own.answer("Which proposed solution has the most approval?", [], ADA))
    for question in ("Which proposed solution has received the most approval?",
                     "Which proposed solutions have received the most approval",
                     "Which solution has gotten the most approvals?",
                     "Which solution has earned the most support so far?"):
        assert texts(ask_own.answer(question, [], ADA)) == whole, question
    # The new words leave an issue's name to be found, and a real leftover word still goes to the language model.
    record.found = [{"label": "Issue", "key": "climate", "name": "Global climate coordination"}]
    assert texts(ask_own.answer("Which solution for climate coordination has earned the most support?", [], ADA)) \
        == texts(ask_own.answer("Which solution has the most approval?", [], ADA, issue=CLIMATE))
    record.found = []
    assert ask_own.answer("Which solution has received the most approval in Europe?", [], ADA) is None


def test_a_tally_inside_an_issue_by_its_page_or_by_its_name(record):
    on_page = ask_own.answer("Which solutions have the most approvals?", [], ADA, issue=CLIMATE)
    assert texts(on_page)[0].startswith("Among the solutions proposed for Global climate coordination, Carbon tax has")
    record.found = [{"label": "Issue", "key": "climate", "name": "Global climate coordination"}]
    named = ask_own.answer("Which solution for climate coordination has the most approval?", [], ADA)
    assert texts(named) == texts(on_page)
    # Words that find no issue first: not a count the site keeps, so the language model answers as before.
    record.found = [{"label": "Solution", "key": "carbon tax", "name": "Carbon tax"}]
    assert ask_own.answer("Which solution about taxes has the most approval?", [], ADA) is None
    # On a solution's or a piece of evidence's page a tally is left to the page's own answer.
    assert ask_own.answer("Which solution has the most approval?", [], ADA, on_item=True) is None


def test_the_most_discussed_issue(record):
    reply = ask_own.answer("Which issue is most discussed?", [], ADA)
    assert texts(reply) == ["The issue with the most posts is Global climate coordination, with 15 posts. After it "
                            "come Homelessness (5 posts) and Security Council veto (1 post)."]
    assert [(source.kind, source.href) for source in reply.sources][0] == ("issue", "/issues/climate")
    assert ask_own.answer("Which issue about taxes is most discussed?", [], ADA) is None


def test_the_copy_has_no_dashes_or_forbidden_words(record):
    record.solutions = [solution(f"Plan {n}", ["propose", "approve", "oppose"], n, 1, supports=n % 2, refutes=1,
                                 newer=n % 3, newest_post_id="o1") for n in range(1, 8)]
    said = [ask_own.NOT_SIGNED_IN, ask_own.NO_DECISIONS]
    for question in ("Who am I?", "What is the status of solutions that I have approved, opposed and proposed?",
                     "What have I posted?", "Which principles do I cite?", "Which solution has the most approval?",
                     "Which solution is most opposed?", "Which issue is most discussed?"):
        said += texts(ask_own.answer(question, [], ADA)) + texts(ask_own.answer("Tell me more", [question], ADA) or
                                                                 ask_own.Reply("answered"))
    for text in said:
        assert not re.search(r"[–—]| - ", text), text
        assert not re.search(r"\b(node|edge|graph|cypher|model|extraction|entity|the record)\b", text, re.I), text
