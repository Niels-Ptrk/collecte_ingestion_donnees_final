import pytest
import requests
import responses

from ingest import http
from ingest.http import PermanentError, get_with_retry, retry_after_seconds

URL = "https://api.exemple/events"


@pytest.fixture(autouse=True)
def pas_d_attente(monkeypatch):
    waits = []
    monkeypatch.setattr(http.time, "sleep", waits.append)
    return waits


@responses.activate
def test_429_puis_200_attend_retry_after(pas_d_attente):
    responses.get(URL, status=429, headers={"Retry-After": "2"})
    responses.get(URL, json={"ok": True})
    assert get_with_retry(requests.Session(), URL).json() == {"ok": True}
    assert pas_d_attente == [2.0]


@responses.activate
def test_5xx_reessaye_avec_backoff(pas_d_attente):
    responses.get(URL, status=503)
    responses.get(URL, status=503)
    responses.get(URL, json={})
    get_with_retry(requests.Session(), URL)
    assert len(pas_d_attente) == 2
    assert 1 <= pas_d_attente[0] < 1.5 and 2 <= pas_d_attente[1] < 2.5


@responses.activate
def test_4xx_ne_se_reessaye_pas(pas_d_attente):
    responses.get(URL, status=401)
    with pytest.raises(PermanentError):
        get_with_retry(requests.Session(), URL)
    assert pas_d_attente == [] and len(responses.calls) == 1


@responses.activate
def test_nombre_d_essais_limite():
    for _ in range(3):
        responses.get(URL, status=500)
    with pytest.raises(requests.HTTPError):
        get_with_retry(requests.Session(), URL, max_attempts=3)
    assert len(responses.calls) == 3


@responses.activate
def test_coupure_reseau_reessayee():
    responses.get(URL, body=requests.ConnectionError("coupé"))
    responses.get(URL, json={"ok": 1})
    assert get_with_retry(requests.Session(), URL).json() == {"ok": 1}


def test_retry_after_en_date_http_passee():
    assert retry_after_seconds("Wed, 21 Oct 2015 07:28:00 GMT") == 0.0
