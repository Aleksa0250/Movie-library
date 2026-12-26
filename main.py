"""Terminal version of Movie Library. Favorites are kept in a local JSON file."""

import json
import os

from dotenv import load_dotenv

from omdb import OmdbClient, OmdbError

load_dotenv()
FAVORITES_FILE = "favorite_movies.json"
API_KEY = os.getenv("OMDB_API_KEY")


class MovieLibrary:
    def __init__(self, api_key):
        if not api_key:
            raise ValueError("API key was not found!")
        self.omdb = OmdbClient(api_key)
        self.favorites = self.load_favorites()

    def load_favorites(self):
        if not os.path.exists(FAVORITES_FILE):
            return []
        try:
            with open(FAVORITES_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except ValueError:
            # Starting with an empty list would overwrite the file on next save.
            raise ValueError(
                f"{FAVORITES_FILE} is damaged. Fix or rename it, then try again."
            ) from None

    def save_favorites(self):
        with open(FAVORITES_FILE, "w", encoding="utf-8") as file:
            json.dump(self.favorites, file, ensure_ascii=False, indent=2)

    # Displays information about a specific movie
    def display_movie(self, movie):
        print("\n" + "=" * 45)
        print(f"{movie.get('Title')} ({movie.get('Year')})")
        print("=" * 45)
        print(f"Genre:       {movie.get('Genre')}")
        print(f"Director:    {movie.get('Director')}")
        print(f"Actors:      {movie.get('Actors')}")
        print(f"IMDb rating: {movie.get('imdbRating')} / 10")
        print(f"Runtime:     {movie.get('Runtime')}")
        print(f"Plot:        {movie.get('Plot')}")
        print("=" * 45)

    # Displays a list of movies found by keyword
    def display_search_results(self, movies):
        if not movies:
            print("\nNo results found for this search.\n")
            return

        print(f"\nFound {len(movies)} results:")
        for i, movie in enumerate(movies, 1):
            print(f"{i}. {movie['Title']} ({movie['Year']})")

    def add_to_favorites(self, movie):
        for favorite in self.favorites:
            if favorite["imdbID"] == movie["imdbID"]:
                print("This movie is already in your favorites.")
                return False

        self.favorites.append({
            "imdbID": movie.get("imdbID"),
            "title": movie.get("Title"),
            "year": movie.get("Year"),
            "rating": movie.get("imdbRating"),
            "genre": movie.get("Genre"),
            "poster": movie.get("Poster")
        })

        self.save_favorites()
        print(f"'{movie.get('Title')}' was added to your favorites.")
        return True

    def display_favorites(self):
        if not self.favorites:
            print("\nYour favorites list is empty.\n")
            return

        def rating_value(movie):
            if movie["rating"] in (None, "N/A"):
                return 0
            return float(movie["rating"])

        self.favorites.sort(key=rating_value, reverse=True)

        print("\n--- Favorite Movies ---")
        for i, movie in enumerate(self.favorites, 1):
            print(
                f"{i}. {movie['title']} ({movie['year']}) "
                f"— rating {movie['rating']} — {movie['genre']}"
            )

    def remove_from_favorites(self, title):
        for movie in self.favorites:
            if movie["title"].lower() == title.lower():
                self.favorites.remove(movie)
                self.save_favorites()
                print(f"'{title}' was removed from your favorites.")
                return

        print("Movie with that title was not found.")


def main():
    print("Welcome to Movie Library!\n")

    try:
        app = MovieLibrary(API_KEY)
    except ValueError as e:
        print(e)
        return

    while True:
        print("""
1. Search for a movie by exact title
2. Search for movies by keyword
3. Show favorite movies
4. Remove a movie from favorites
5. Exit
""")
        choice = input("Your choice: ").strip()

        if choice == "1":
            title = input("Enter the exact movie title: ").strip()
            if not title:
                print("Title cannot be empty.")
                continue

            try:
                movie = app.omdb.search_by_title(title)
            except OmdbError as error:
                print(error)
                continue

            app.display_movie(movie)
            if input("Add to favorites? (y/n): ").strip().lower() == "y":
                app.add_to_favorites(movie)

        elif choice == "2":
            keyword = input("Enter part of the title or a keyword: ").strip()
            if not keyword:
                print("Keyword cannot be empty.")
                continue

            try:
                app.display_search_results(app.omdb.search_by_keyword(keyword))
            except OmdbError as error:
                print(error)

        elif choice == "3":
            app.display_favorites()

        elif choice == "4":
            title = input("Enter the exact movie title to remove: ").strip()
            app.remove_from_favorites(title)

        elif choice == "5":
            print("\nGoodbye!")
            break

        else:
            print("Invalid option, please try again.\n")


if __name__ == "__main__":
    main()
