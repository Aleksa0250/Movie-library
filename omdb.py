"""Small client for the OMDb API, used by both the website and the CLI."""

import logging
import re
import sys

import requests

if sys.platform == "win32":
    # Antivirus programs such as Avast re-sign HTTPS traffic with their own
    # certificate. Windows trusts it, but Python's built-in list does not.
    # Certificates are still verified, only against the Windows list.
    import truststore

    truststore.inject_into_ssl()

BASE_URL = "https://www.omdbapi.com/"
TIMEOUT_SECONDS = 10
IMDB_ID_PATTERN = re.compile(r"tt\d{7,10}")

logger = logging.getLogger(__name__)


class OmdbError(Exception):
    """A request to OMDb failed. The message is safe to show to users."""


def is_valid_imdb_id(imdb_id):
    return bool(IMDB_ID_PATTERN.fullmatch(imdb_id or ""))


class OmdbClient:
    def __init__(self, api_key):
        self.api_key = api_key

    def search_by_title(self, title, year=None):
        params = {"t": title}
        if year:
            params["y"] = year
        return self._request(params)

    def search_by_id(self, imdb_id):
        if not is_valid_imdb_id(imdb_id):
            raise OmdbError("That is not a valid IMDb ID.")
        return self._request({"i": imdb_id})

    def search_by_keyword(self, keyword):
        return self._request({"s": keyword}).get("Search", [])

    def _request(self, params):
        """Return the OMDb response as a dict, or raise OmdbError."""
        if not self.api_key:
            logger.error("OMDB_API_KEY is not set.")
            raise OmdbError("Movie search is not available right now.")

        try:
            response = requests.get(
                BASE_URL,
                params={"apikey": self.api_key, **params},
                timeout=TIMEOUT_SECONDS,
            )
            data = response.json()
        # Log only the error type: the full message can contain the URL,
        # and the URL contains the API key.
        except requests.exceptions.Timeout as error:
            logger.warning("OMDb request failed: %s", type(error).__name__)
            raise OmdbError("The movie service took too long to respond.") from None
        except requests.exceptions.ConnectionError as error:
            logger.warning("OMDb request failed: %s", type(error).__name__)
            raise OmdbError("Could not connect to the movie service.") from None
        except requests.exceptions.RequestException as error:
            logger.warning("OMDb request failed: %s", type(error).__name__)
            raise OmdbError("The movie service returned an invalid response.") from None

        if response.status_code == 401:
            # Wrong API key or the daily request limit was reached.
            logger.error("OMDb rejected the API key: %s", data.get("Error"))
            raise OmdbError("Movie search is not available right now. Try again later.")
        if data.get("Response") == "False":
            raise OmdbError(data.get("Error", "Movie not found."))
        if not response.ok:
            logger.warning("OMDb returned HTTP %s", response.status_code)
            raise OmdbError("The movie service returned an error. Try again later.")
        return data
