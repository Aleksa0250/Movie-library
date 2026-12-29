import os

import requests
from dotenv import load_dotenv
from sqlalchemy import delete, insert, select

from database import engine, favorites

load_dotenv()
API_KEY = os.getenv("OMDB_API_KEY")
BASE_URL = "https://www.omdbapi.com/"


class MovieLibrary:
    def __init__(self):
        if not API_KEY:
            raise ValueError("API key was not found!")

    def load_favorites(self, user_id):
        query = select(favorites).where(favorites.c.user_id == user_id)
        with engine.connect() as conn:
            return conn.execute(query).mappings().all()

    def send_api_request(self, params):
        try:
            response = requests.get(BASE_URL, params=params, timeout=10)
            data = response.json()
        except requests.exceptions.RequestException:
            raise ValueError("Could not connect to the movie service.")

        if data.get("Response") == "False":
            raise ValueError(data.get("Error", "Movie not found."))
        return data

    def search_by_title(self, title):
        params = {"apikey": API_KEY, "t": title}
        return self.send_api_request(params)

    def search_by_id(self, imdb_id):
        params = {"apikey": API_KEY, "i": imdb_id}
        return self.send_api_request(params)

    def search_by_keyword(self, keyword):
        params = {"apikey": API_KEY, "s": keyword}
        data = self.send_api_request(params)
        return data.get("Search", [])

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
                return True
        return False
