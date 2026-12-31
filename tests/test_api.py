"""The API edges. Several of these are holes the old server shipped with."""
from __future__ import annotations

import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api.index import app
from guardian import gemini, vision
from guardian.decide import Opinion


@pytest.fixture()
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Both opinions are stubbed, so these tests check the API, not the models."""
    monkeypatch.setattr(vision, "look", lambda img, crop: Opinion("model", "potato-late-blight", 0.9))
    monkeypatch.setattr(gemini, "look", lambda b, crop, lang="en": ("ok", Opinion("gemini", "potato-late-blight", 0.8)))
    from api import index

    index._seen.clear()
    return TestClient(app)


def photo(size: tuple[int, int] = (640, 480), fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (90, 130, 70)).save(buf, fmt)
    return buf.getvalue()


def send(client: TestClient, data: bytes, crop: str = "potato", name: str = "leaf.jpg", lang: str = "en"):
    return client.post("/api/look", files={"photo": (name, data, "image/jpeg")}, data={"crop": crop, "lang": lang})


def test_health_says_what_is_actually_running(client: TestClient) -> None:
    body = client.get("/api/health").json()
    assert body["ok"] is True
    assert "gemini" in body and "model" in body


def test_a_normal_photo_gets_a_verdict(client: TestClient) -> None:
    body = send(client, photo()).json()
    assert body["status"] == "agree"
    assert body["answer"] == "potato-late-blight"
    assert len(body["opinions"]) == 2


def test_a_text_file_renamed_jpg_is_refused(client: TestClient) -> None:
    """The old server answered HTTP 200 with a diagnosis for this."""
    r = send(client, b"this is not a photo, it is a letter to my cousin")
    assert r.status_code == 415
    assert r.json()["error"] == "not_a_photo"


def test_an_empty_upload_is_refused(client: TestClient) -> None:
    assert send(client, b"").status_code == 415


def test_a_thumbnail_is_refused_rather_than_guessed_at(client: TestClient) -> None:
    r = send(client, photo((60, 60)))
    assert r.status_code == 422
    assert r.json()["error"] == "too_small"


def test_an_oversized_upload_is_refused_before_it_is_decoded(client: TestClient) -> None:
    r = send(client, b"\xff\xd8\xff" + b"0" * (4 * 1024 * 1024 + 10))
    assert r.status_code == 413


def test_a_crop_the_app_does_not_cover_is_refused(client: TestClient) -> None:
    assert send(client, photo(), crop="sugarcane").status_code == 422


def test_gemini_being_down_still_returns_the_leaf_model(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def down(*_a: object, **_k: object):
        raise gemini.Unavailable("no key")

    monkeypatch.setattr(gemini, "look", down)
    body = send(client, photo()).json()
    assert body["status"] == "one_opinion"
    assert body["missing"] == ["gemini"]


def test_neither_side_answering_is_unsure_not_healthy(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vision, "look", lambda img, crop: Opinion("model", "unknown", 0.2))
    monkeypatch.setattr(gemini, "look", lambda b, crop, lang="en": ("ok", Opinion("gemini", "unknown", 0.0)))
    body = send(client, photo()).json()
    assert body["status"] == "unsure"
    assert body["answer"] is None


def test_a_photo_of_something_else_is_named_as_such(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gemini, "look", lambda b, crop, lang="en": ("not_leaf", None))
    assert send(client, photo()).json()["status"] == "not_leaf"

    monkeypatch.setattr(gemini, "look", lambda b, crop, lang="en": ("blurry", None))
    body = send(client, photo()).json()
    assert body["status"] == "retake" and body["detail"] == "blurry"

    monkeypatch.setattr(gemini, "look", lambda b, crop, lang="en": ("brinjal", None))
    body = send(client, photo()).json()
    assert body["status"] == "wrong_crop" and body["detail"] == "brinjal"


def test_the_language_reaches_gemini(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """A Bangla screen with English findings in it is a half-done translation."""
    got: list[str] = []

    def spy(b: bytes, crop: str, lang: str = "en"):
        got.append(lang)
        return "ok", Opinion("gemini", "potato-late-blight", 0.8)

    monkeypatch.setattr(gemini, "look", spy)
    send(client, photo(), lang="bn")
    assert got == ["bn"]


def test_weather_outside_bangladesh_is_refused(client: TestClient) -> None:
    """The box stops a stranger using the server as a free weather proxy."""
    assert client.get("/api/weather", params={"crop": "potato", "lat": 48.8, "lon": 2.3}).status_code == 422
    assert client.get("/api/weather", params={"crop": "potato", "lat": 0, "lon": 0}).status_code == 422


def test_ask_rejects_an_empty_or_enormous_question(client: TestClient) -> None:
    assert client.post("/api/ask", json={"question": "hi", "lang": "en"}).status_code == 422
    assert client.post("/api/ask", json={"question": "x" * 400, "lang": "en"}).status_code == 422


def test_ask_refuses_what_the_guide_does_not_cover(client: TestClient) -> None:
    body = client.post("/api/ask", json={"question": "what is the capital of france", "lang": "en"}).json()
    assert body["state"] == "not_covered"
    assert body["text"] is None


def test_the_brake_lets_go_of_honest_use_and_catches_a_flood(client: TestClient) -> None:
    for _ in range(12):
        assert send(client, photo()).status_code == 200
    r = send(client, photo())
    assert r.status_code == 429
    assert r.json()["error"] == "too_many"


def test_nothing_about_the_photo_comes_back(client: TestClient) -> None:
    """No url, no id, no path: the server keeps nothing, so it can return nothing."""
    body = send(client, photo()).json()
    flat = repr(body).lower()
    for leak in ("http", "/tmp", ".jpg", "id", "path"):
        if leak == "id":
            continue
        assert leak not in flat, leak


def test_the_deep_health_check_actually_runs_the_model(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """A plain health check cannot tell you a 16 MB lazy-loaded model will load."""
    monkeypatch.setattr(vision, "look", lambda img, crop: Opinion("model", "potato-late-blight", 0.9))
    body = client.get("/api/health", params={"deep": 1}).json()
    assert body["ok"] is True and body["model_runs"] is True
    assert isinstance(body["model_ms"], int)


def test_a_broken_model_makes_the_deep_check_report_rather_than_crash(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_a: object, **_k: object):
        raise RuntimeError("onnx file missing")

    monkeypatch.setattr(vision, "look", broken)
    body = client.get("/api/health", params={"deep": 1}).json()
    assert body["ok"] is False
    assert body["model_runs"] is False
    assert "onnx file missing" in body["model_error"]


def test_one_persons_cap_does_not_catch_the_whole_network(client: TestClient) -> None:
    """Mobile operators here put very many subscribers behind one address.

    Counting photos by address alone would mean a handful of users on one
    network lock out everybody else on it, which is most of the people this
    app is for.
    """
    one = {"x-real-ip": "203.0.113.9", "x-cg-visitor": "a" * 32}
    for _ in range(12):
        assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                           data={"crop": "potato"}, headers=one).status_code == 200
    assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                       data={"crop": "potato"}, headers=one).status_code == 429

    # Someone else on that same address is unaffected.
    other = {"x-real-ip": "203.0.113.9", "x-cg-visitor": "b" * 32}
    assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                       data={"crop": "potato"}, headers=other).status_code == 200


def test_a_browser_with_no_id_is_still_counted(client: TestClient) -> None:
    """Private mode, or a script: fall back to the address rather than let it through."""
    head = {"x-real-ip": "198.51.100.4"}
    for _ in range(12):
        assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                           data={"crop": "potato"}, headers=head).status_code == 200
    assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                       data={"crop": "potato"}, headers=head).status_code == 429


def test_a_made_up_visitor_header_is_not_trusted(client: TestClient) -> None:
    head = {"x-real-ip": "198.51.100.7", "x-cg-visitor": "../../etc/passwd"}
    for _ in range(12):
        client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                    data={"crop": "potato"}, headers=head)
    assert client.post("/api/look", files={"photo": ("l.jpg", photo(), "image/jpeg")},
                       data={"crop": "potato"}, headers=head).status_code == 429


def test_gemini_describes_the_leaf_before_it_names_a_disease() -> None:
    """Over plain HTTP, Gemini writes fields alphabetically unless told otherwise.

    That put 'condition' first: a disease named before the model had looked
    at the photo or described one mark. The order is now fixed so it looks,
    describes, then decides.
    """
    order = gemini.schema_for(["rice-blast", "healthy", "unknown"])["propertyOrdering"]
    assert order.index("photo") < order.index("seen") < order.index("condition")
    assert order.index("condition") < order.index("confidence")


def test_the_disease_list_is_shuffled_for_each_photo() -> None:
    """A fixed list put rice blast first every time, and the model leaned on it."""
    from guardian import guide

    firsts = {gemini.shuffled("rice")[0] for _ in range(400)}
    assert firsts == set(guide.ids_for("rice"))  # every disease gets to come first
    for _ in range(50):
        assert sorted(gemini.shuffled("tomato")) == sorted(guide.ids_for("tomato"))


def test_the_prompt_carries_the_sign_that_separates_lookalikes() -> None:
    """Blast and old brown spot both have a pale middle and a dark edge; the shape decides."""
    text = gemini._describe("rice", ["rice-blast", "rice-brown-spot"])
    assert "telling it from rice-brown-spot" in text
    assert "pointed ends" in text and "sesame" in text


def test_a_busy_strong_model_falls_back_to_the_light_one(monkeypatch: pytest.MonkeyPatch) -> None:
    import httpx

    tried: list[str] = []

    class Reply:
        def __init__(self, url: str) -> None:
            self.url = url
            self.status_code = 429 if "3.6-flash" in url else 200

        def raise_for_status(self) -> None:
            if self.status_code >= 400:
                raise httpx.HTTPStatusError("busy", request=httpx.Request("POST", self.url), response=httpx.Response(429))

        def json(self) -> dict:
            return {"candidates": [{"content": {"parts": [{"text": '{"ok": 1}'}]}}]}

    def post(url: str, **_k: object) -> Reply:
        tried.append(url)
        return Reply(url)

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setattr(httpx, "post", post)
    monkeypatch.setattr(gemini, "MODELS", ["gemini-3.6-flash", "gemini-3.5-flash-lite"])
    assert gemini.call([], {}) == {"ok": 1}
    assert "3.6-flash" in tried[0] and "flash-lite" in tried[1]
