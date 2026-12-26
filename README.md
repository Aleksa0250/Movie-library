# Movie Library (Filmoteka)

A movie search app built with Python and Flask. Anyone can search for movies
through the [OMDb API](https://www.omdbapi.com/). Registered users also get a
personal collection of favorites that only they can see.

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

## Tech stack

Python 3.11+, Flask (with a Blueprint and sessions), SQLAlchemy Core, Flask-WTF
(CSRF protection only).
MySQL is used locally and PostgreSQL in production.

## Installation

You need Python 3.11 or newer, MySQL 8 and a free
[OMDb API key](https://www.omdbapi.com/apikey.aspx).

```bash
git clone https://github.com/Aleksa0250/Movie-library.git
cd Movie-library

python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your values. Run `schema.sql` in MySQL
Workbench to create the database, then start the app. It creates the tables by
itself:

```bash
python app.py
```

Open <http://127.0.0.1:5000> in your browser.

## Environment variables

| Variable | Description |
| --- | --- |
| `OMDB_API_KEY` | Your OMDb API key |
| `FLASK_SECRET_KEY` | Signs login sessions. Without it, a random key is created on each start and everyone is logged out |
| `DATABASE_URL` | Database address, for example `mysql+mysqlconnector://USER:PASSWORD@localhost/filmoteka` |

If the password contains special characters such as `@`, write them URL-encoded
(`@` becomes `%40`).

Generate a secret key with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Database

There are two tables, `users` and `favorites`, defined in `database.py` with
SQLAlchemy Core. The database itself allows each movie only once per user.

The app creates the tables that do not exist yet when it starts. It never deletes
or changes existing tables. There are no migrations, so a change to an existing
table has to be applied by hand (`ALTER TABLE`).

## Deployment (Render + Neon)

Render has no free MySQL, so production uses PostgreSQL. Free Render PostgreSQL
databases expire after 30 days. The free [Neon](https://neon.com) plan has no expiry date and needs no credit card.

1. Create a free Neon project and copy its connection string (the direct one,
   without `-pooler` in the host name).
2. In the Render service, open **Environment** and set `OMDB_API_KEY`,
   `FLASK_SECRET_KEY` and `DATABASE_URL`. The address must start with
   `postgresql+psycopg://` instead of `postgresql://`.
3. Set the commands:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
4. Deploy.

Set all three variables before deploying.

## Project structure

```
app.py                Flask app, search, movie page and favorites routes
main.py               MovieLibrary class: OMDb requests and favorites
auth.py               register, login and logout routes
database.py           connection and tables
schema.sql            creates the MySQL database
templates/            HTML templates
static/               stylesheet
INTERVIEW_GUIDE.md    explanation of the code (in Serbian)
```

## Known limitations

- Keyword search shows only the first 10 results from OMDb.
- The free OMDb plan has a daily request limit.
- There is no password reset, email verification or login rate limiting yet.

## Credits

Movie data and posters come from [OMDb](https://www.omdbapi.com/).
