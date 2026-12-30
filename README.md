# Movie Library

A web app for searching movies and keeping a personal list of favorites. It is
built with Flask and gets its movie data from the [OMDb API](https://www.omdbapi.com/).

Anyone can search. Creating an account lets you save movies to a list that only
you can see.

Live demo: https://movie-library-66i5.onrender.com

The demo runs on a free plan, so the first page can take about a minute to load.

![Home page](screenshots/home.png)

| Search results | Movie page |
| --- | --- |
| ![Search results](screenshots/results.png) | ![Movie page](screenshots/movie.png) |

## Features

- Search by keyword or by exact title
- Movie page with poster, plot, genres, director, actors and IMDb rating
- Registration, login with username or email, and logout
- Personal favorites sorted by IMDb rating
- Works on desktop and mobile

## Built with

- Python and Flask
- SQLAlchemy Core with MySQL (PostgreSQL also works)
- Flask-WTF for CSRF protection
- HTML (Jinja) and plain CSS

## Running it locally

You need Python 3.11 or newer, MySQL 8 and a free
[OMDb API key](https://www.omdbapi.com/apikey.aspx).

1. Clone the project and install the packages:

   ```bash
   git clone https://github.com/Aleksa0250/Movie-library.git
   cd Movie-library
   python -m venv .venv
   .venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create the database by running `schema.sql` in MySQL.

3. Copy `.env.example` to `.env` and fill in your values:

   | Variable | Description |
   | --- | --- |
   | `OMDB_API_KEY` | Your OMDb API key |
   | `FLASK_SECRET_KEY` | A long random string that signs login sessions |
   | `DATABASE_URL` | For example `mysql+mysqlconnector://USER:PASSWORD@localhost/filmoteka` |

4. Start the app and open <http://127.0.0.1:5000>. The tables are created on the
   first run.

   ```bash
   python app.py
   ```

## Project structure

```
app.py          routes for search, movie pages and favorites
auth.py         registration, login and logout
main.py         MovieLibrary class: OMDb requests and favorites
database.py     database connection and tables
schema.sql      creates the MySQL database
templates/      HTML pages
static/         stylesheet
```

## How it works

- Passwords are stored as hashes, never as plain text.
- The user ID always comes from the session, so nobody can open or change
  another user's favorites.
- When a movie is saved, its details are loaded from OMDb again instead of being
  taken from the submitted form.
- A unique constraint in the database stops the same movie from being saved twice.

## Possible improvements

- Automated tests
- Password reset and a limit on login attempts
- More than 10 results per keyword search

## Credits

Movie data and posters come from [OMDb](https://www.omdbapi.com/).
