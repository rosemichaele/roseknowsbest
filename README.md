## Rose Knows Best Django Site

This is the source for my personal website, which can be viewed live [here](https://www.roseknowsbest.com/).

It runs on Django 5.2 (LTS) and PostgreSQL, and needs Python 3.12 or newer.

## Installation

This project uses [Poetry](https://python-poetry.org/docs/) (2.x) to manage dependencies. Clone the repository and run:

```console
$ poetry install
```

Next, run PostgreSQL locally on port 5432 and create a database named `roseknowsbest`.

## Configuration

All settings that differ between environments come from environment variables. `.env.example` lists them; copy it
to `.env` (which git ignores) and load it into your shell.

| Variable | Default | Notes |
| --- | --- | --- |
| `ROSEKNOWSBEST_DEBUG` | `false` | Set to `true` for local development. |
| `ROSEKNOWSBEST_DJANGO_SECRET_KEY` | none | Required when debug is off. |
| `ROSEKNOWSBEST_ALLOWED_HOSTS` | `localhost,127.0.0.1` in debug | Comma-separated host names. |
| `ROSEKNOWSBEST_CSRF_TRUSTED_ORIGINS` | empty | Comma-separated origins, e.g. `https://www.roseknowsbest.com`. |
| `ROSEKNOWSBEST_PG_NAME` | `roseknowsbest` | |
| `ROSEKNOWSBEST_PG_USER` / `ROSEKNOWSBEST_PG_PASS` | empty | |
| `ROSEKNOWSBEST_PG_HOST` / `ROSEKNOWSBEST_PG_PORT` | `localhost` / `5432` | |
| `ROSEKNOWSBEST_STATIC_ROOT` / `ROSEKNOWSBEST_MEDIA_ROOT` | `staticfiles/` / `media/` | Where `collectstatic` writes and uploads are stored. |
| `ROSEKNOWSBEST_HSTS_SECONDS` | `3600` | Raise once HTTPS is confirmed working. |
| `ROSEKNOWSBEST_SSL_REDIRECT` | `true` | Only used when debug is off. |
| `ROSEKNOWSBEST_GA_MEASUREMENT_ID` | empty | Google Analytics 4 ID (`G-...`). Unset means no analytics script. |

Then apply the migrations and start the development server, and visit http://localhost:8000:

```console
$ poetry run python manage.py migrate
$ poetry run python manage.py runserver
```

## Running the tests

```console
$ poetry run python -Wa manage.py test --verbosity=2
```

GitHub Actions runs the system checks, a missing-migrations check and the tests against PostgreSQL on every pull
request (`.github/workflows/ci.yml`).

## Deployment

This site is hosted on Digital Ocean. Opening a pull request branch deploys the proposed changes to a test
environment, and merging an approved pull request deploys it to the production website. `requirements.txt` is exported from `poetry.lock` for hosts that install with pip;
after changing dependencies, regenerate it:

```console
$ poetry export --without-hashes -f requirements.txt -o requirements.txt
```

In production, set `ROSEKNOWSBEST_DJANGO_SECRET_KEY` and `ROSEKNOWSBEST_ALLOWED_HOSTS`, run
`python manage.py check --deploy` and `python manage.py collectstatic`, and serve the app with
`gunicorn roseknowsbest.wsgi`, with the web server serving `STATIC_ROOT` and `MEDIA_ROOT`.
