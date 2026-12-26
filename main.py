import os
import sys

import requests
from dotenv import load_dotenv
from sqlalchemy import delete, insert, select

from database import engine, favorites

# Avast on Windows replaces HTTPS certificates. This tells Python to use the
# Windows certificate list, otherwise requests to OMDb fail.
if sys.platform == "win32":
    import truststore

    truststore.inject_into_ssl()

load_dotenv()
API_KEY = os.getenv("OMDB_API_KEY")
BASE_URL = "https://www.omdbapi.com/"


class MovieLibrary:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("API key was not found!")
        self.api_key = api_key
        self.last_error = None


    def load_favorites(self, user_id):
        query = select(favorites).where(favorites.c.user_id == user_id)
        with engine.connect() as conn:
            return conn.execute(query).mappings().all()

    def send_api_request(self, params):
        self.last_error = None
        try:
            response = requests.get(BASE_URL, params=params, timeout=10)
            data = response.json()

            if data.get("Response") == "False":
                self.last_error = data.get("Error", "Movie not found.")
                print(self.last_error)
                return None
            return data

        except requests.exceptions.Timeout:
            self.last_error = "The movie service took too long to respond."
            print(self.last_error)
        except requests.exceptions.RequestException:
            self.last_error = "Could not connect to the movie service."
            print(self.last_error)
        return None

    def search_by_title(self, title):
        params = {"apikey": self.api_key, "t": title}
        return self.send_api_request(params)

    def search_by_id(self, imdb_id):
        params = {"apikey": self.api_key, "i": imdb_id}
        return self.send_api_request(params)

    def search_by_keyword(self, keyword):
        params = {"apikey": self.api_key, "s": keyword}
        result = self.send_api_request(params)
        if result:
            return result.get("Search", [])
        else:
            return []

    def add_to_favorites(self, user_id, movie):
        for favorite in self.load_favorites(user_id):
            if favorite["imdb_id"] == movie["imdbID"]:
                return False

        query = insert(favorites).values(
            user_id=user_id,
            imdb_id=movie.get("imdbID"),
            title=movie.get("Title"),
            year=movie.get("Year"),
            rating=movie.get("imdbRating"),
            genre=movie.get("Genre"),
            poster=movie.get("Poster"),
        )
        with engine.begin() as conn:
            conn.execute(query)
        return True

    def remove_by_id(self, user_id, imdb_id):
        for movie in self.load_favorites(user_id):
            if movie["imdb_id"] == imdb_id:
                query = delete(favorites).where(
                    favorites.c.user_id == user_id,
                    favorites.c.imdb_id == imdb_id,
                )
                with engine.begin() as conn:
                    conn.execute(query)
                return movie
        return None
