"""Functions that talk to the OMDb API. Used by the website and the CLI.

Every search function returns two values: (result, error).
If something goes wrong, result is None and error is a message for the user.
"""

import logging
import os
import re
import sys

import requests

if sys.platform == "win32":
    # Antivirus programs such as Avast re-sign HTTPS traffic with their own
    # certificate. Windows trusts it, but Python's built-in list does not.
    # Certificates are still checked, only against the Windows list.
    import truststore

    truststore.inject_into_ssl()

BASE_URL = "https://www.omdbapi.com/"

logger = logging.getLogger(__name__)


def is_valid_imdb_id(imdb_id):
    """An IMDb ID is "tt" followed by 7 to 10 digits, for example tt0083658."""
    return re.fullmatch(r"tt\d{7,10}", imdb_id or "") is not None


def send_request(params):
    api_key = os.getenv("OMDB_API_KEY")
    if not api_key:
        logger.error("OMDB_API_KEY is not set.")
        return None, "Movie search is not available right now."

    params["apikey"] = api_key

    # Only the error type is logged: the full error message can contain the
    # URL, and the URL contains the API key.
    try:
        response = requests.get(BASE_URL, params=params, timeout=10)
        data = response.json()
    except requests.exceptions.Timeout as error:
        logger.warning("OMDb request failed: %s", type(error).__name__)
        return None, "The movie service took too long to respond."
    except requests.exceptions.ConnectionError as error:
        logger.warning("OMDb request failed: %s", type(error).__name__)
        return None, "Could not connect to the movie service."
    except requests.exceptions.RequestException as error:
        logger.warning("OMDb request failed: %s", type(error).__name__)
        return None, "The movie service returned an invalid response."

    # 401 means a wrong API key or that the daily limit is used up.
    if response.status_code == 401:
        logger.error("OMDb rejected the API key: %s", data.get("Error"))
        return None, "Movie search is not available right now. Try again later."

    # OMDb reports "not found" inside the JSON, with status code 200.
    if data.get("Response") == "False":
        return None, data.get("Error", "Movie not found.")

    if not response.ok:
        logger.warning("OMDb returned HTTP %s", response.status_code)
        return None, "The movie service returned an error. Try again later."

    return data, None


def search_by_title(title):
    return send_request({"t": title})


def search_by_id(imdb_id):
    if not is_valid_imdb_id(imdb_id):
        return None, "That is not a valid IMDb ID."
    return send_request({"i": imdb_id})


def search_by_keyword(keyword):
    """Return (list of movies, error). The list is empty if there is an error."""
    data, error = send_request({"s": keyword})
    if error:
        return [], error
    return data.get("Search", []), None
