# Movie Library (Filmoteka)

A movie search app built with Python and Flask. Anyone can search for movies
through the [OMDb API](https://www.omdbapi.com/). Registered users also get a
personal collection of favorites that only they can see.

The project started as a command-line script (`main.py`). The website was added
later, and both versions use the same OMDb client (`omdb.py`).

## Features

- Search by keyword or exact title, without an account
- Movie page with poster, genres, plot, director, actors and IMDb rating
- Registration, login (with username or email) and logout
- Personal favorites, sorted by IMDb rating, without duplicates
- Clear messages when OMDb is unavailable or nothing is found
- Responsive design for desktop and mobile

### Security

- Passwords are stored only as hashes (Werkzeug)
- Every form that changes data is protected against CSRF (Flask-WTF)
- Favorites are always loaded for the logged-in user, never by a user ID sent
  from the browser
- API keys, the secret key and the database URL come from environment variables
- In production the app refuses to start without a secret key and a database

## Tech stack

Python 3.11+, Flask (with Blueprints and sessions), SQLAlchemy Core, Flask-WTF
(CSRF protection only), pytest.
SQLite is used locally and PostgreSQL in production.

## Installation

You need Python 3.11 or newer and a free
[OMDb API key](https://www.omdbapi.com/apikey.aspx).

```bash
git clone https://github.com/Aleksa0250/Movie-library.git
cd Movie-library

python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate

pip install -r requirements-dev.txt
```

Copy `.env.example` to `.env` and fill in your values, then create the database
then start the app (the tables are created automatically):

```bash
python app.py
```

Open <http://127.0.0.1:5000> in your browser.

The terminal version starts with `python main.py`. It keeps its own favorites
in `favorite_movies.json`, separate from the website accounts.

## Environment variables

| Variable | Required | Description |
| --- | --- | --- |
| `OMDB_API_KEY` | Yes | Your OMDb API key |
| `FLASK_SECRET_KEY` | In production | Signs login sessions. Without it, a random key is created on each start and everyone is logged out |
| `DATABASE_URL` | In production | Database address. Locally it defaults to `instance/movie_library.db` (SQLite) |
| `FLASK_DEBUG` | No | `1` turns on auto-reload and detailed errors. Local use only |
| `APP_ENV` | No | Set to `production` on hosts other than Render. Render is detected automatically |

Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Database

There are two tables, `users` and `favorites`, defined in `database.py` with
SQLAlchemy Core. The database itself allows each movie only once per user.

```bash
python database.py      # create the tables that do not exist yet
```

This never deletes or changes existing tables. There are no migrations, so a
change to an existing table has to be applied by hand (`ALTER TABLE`).

### Importing favorites from the old version

Earlier versions kept one shared list in `favorite_movies.json`. To copy it into
your account, register on the website first and then run:

```bash
python import_favorites.py YOUR_USERNAME
```

The JSON file is only read, never changed, and running the command twice does
not create duplicates.

## Tests

```bash
python -m pytest
```

The tests use an in-memory database and a fake OMDb, so they need neither an
internet connection nor an API key.

## Deployment (Render + Neon)

Files on a free Render service are lost on every restart, so SQLite is not
suitable there. Free Render PostgreSQL databases expire after 30 days. The free
[Neon](https://neon.com) plan has no expiry date and needs no credit card.

1. Create a free Neon project and copy its connection string (the direct one,
   without `-pooler` in the host name).
2. In the Render service, open **Environment** and set `OMDB_API_KEY`,
   `FLASK_SECRET_KEY` and `DATABASE_URL`.
3. Set the commands:
   - Build command: `pip install -r requirements.txt && python database.py`
   - Start command: `gunicorn app:app`
4. Deploy.

Set the variables before deploying. If one is missing, the deploy fails with a
message that names it.

## Project structure

```
app.py                creates the Flask app, error pages, security headers
database.py           connection and tables
auth.py               register, login, logout, sessions
movies.py             search, movie page, favorites
omdb.py               OMDb API functions
import_favorites.py   copies the old JSON list into an account
main.py               terminal version
templates/            HTML templates
static/               stylesheet and the 500 error page
tests/                automated tests
INTERVIEW_GUIDE.md    explanation of the code (in Serbian)
```

## Known limitations

- Keyword search shows only the first 10 results from OMDb.
- The free OMDb plan has a daily request limit.
- There is no password reset, email verification or login rate limiting yet.

## Credits

Movie data and posters come from [OMDb](https://www.omdbapi.com/).
