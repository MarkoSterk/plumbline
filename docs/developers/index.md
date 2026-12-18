# Run from source

This part is for people who want to run Plumbline from its source code, change it, or build the program. To use the program, see the [user guide](../guide/install.md).

Plumbline is written in Python with [Patera](https://patera.markosterk.com) and SQLite. The interface is plain HTML, CSS and JavaScript without a build step.

## Start

You need [uv](https://docs.astral.sh/uv/) and Git. uv also gets the right Python version, 3.13 or newer.

```sh
git clone https://github.com/MarkoSterk/plumbline.git
cd plumbline
uv sync
uv run patera cli migrate:migrate
```

Then start Plumbline in the browser, at <http://localhost:4780>:

```sh
uv run patera dev
```

Or start it in its own window:

```sh
uv run patera cli desktop:run
```

Run `migrate:migrate` again after you pull new migrations. Plumbline refuses to start, and says so, when the database does not match them.

!!! tip "If it starts with wrong settings"

    Environment variables win over `.env`. If a port or name is not what you expect, look for variables that begin with `PATERA_` in your terminal, or open a new one.

## Try it with the example API

The folder `example_app` has a small shop API with products, customers, orders, a file upload and a form. It keeps everything in memory, so a restart brings back the sample data.

```sh
cd example_app
uv run patera dev
```

It runs at <http://localhost:4790> next to Plumbline. Choose **Import** in Plumbline and enter `http://localhost:4790` to get all its requests. The pictures in the user guide show this API.

## Where to go next

- [Architecture](architecture.md): how the code is organized
- [Settings](settings.md): what is in `.env` and `desktop.env`
- [Tests](testing.md)
- [Build the program](packaging.md) for Windows, macOS and Linux
- [Documentation](documentation.md): change and publish these pages
