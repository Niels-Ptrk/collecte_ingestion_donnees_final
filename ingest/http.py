"""Appels HTTP des connecteurs (séance 2).

On réessaie seulement ce qui est passager (réseau, timeout, 429, 5xx), avec un délai qui double,
un peu de hasard (jitter), un nombre d'essais limité, et en écoutant Retry-After quand l'API le
donne. Un 4xx (400, 401, 404) ne se réessaie pas : c'est une PermanentError.
"""

import logging
import random
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

logger = logging.getLogger(__name__)

# (connexion, lecture) en secondes : une API muette ne bloque jamais un run (leçon du TP4)
DEFAULT_TIMEOUT = (5, 30)
MAX_DELAY = 60.0


class PermanentError(requests.HTTPError):
    """Erreur HTTP qui ne doit pas être retentée."""


def retry_after_seconds(value: str) -> float:
    """Retry-After en secondes ("30") ou en date HTTP ("Wed, 21 Oct 2026 07:28:00 GMT")."""
    try:
        return max(0.0, float(value))
    except ValueError:
        date = parsedate_to_datetime(value)
        if date.tzinfo is None:
            raise ValueError("Retry-After doit contenir un fuseau horaire")
        return max(0.0, (date - datetime.now(timezone.utc)).total_seconds())


def backoff_delay(attempt: int) -> float:
    """1, 2, 4, 8… secondes (plafonné), plus un jitter de 0 à 0,5 s."""
    return min(MAX_DELAY, 2 ** (attempt - 1)) + random.uniform(0, 0.5)


def get_with_retry(
    session: requests.Session,
    url: str,
    max_attempts: int = 5,
    *,
    params: dict | None = None,
    timeout: tuple[float, float] = DEFAULT_TIMEOUT,
) -> requests.Response:
    if max_attempts < 1:
        raise ValueError("max_attempts doit être supérieur à zéro")

    for attempt in range(1, max_attempts + 1):
        response = None
        try:
            response = session.get(url, params=params, timeout=timeout)
        except (requests.ConnectionError, requests.Timeout):
            if attempt == max_attempts:
                raise
        else:
            if response.status_code < 400:
                return response
            if response.status_code != 429 and not 500 <= response.status_code <= 599:
                raise PermanentError(
                    f"HTTP {response.status_code} : {response.text[:500]}", response=response
                )
            if attempt == max_attempts:
                response.raise_for_status()

        delay = backoff_delay(attempt)
        if response is not None and response.headers.get("Retry-After"):
            try:
                delay = min(MAX_DELAY, retry_after_seconds(response.headers["Retry-After"]))
            except (TypeError, ValueError, IndexError):
                logger.warning("En-tête Retry-After illisible : backoff normal")
        logger.warning("Nouvel essai HTTP dans %.2f s (essai %d/%d)", delay, attempt, max_attempts)
        time.sleep(delay)

    raise RuntimeError("État de retry inattendu")
