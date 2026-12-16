# Documentation

These pages are Markdown files in `docs/`, built with [Zensical](https://zensical.org). The user guide is in `docs/guide` and this part in `docs/developers`. The navigation and the theme are in `zensical.toml`.

## Preview

```sh
uv run --group docs zensical serve
```

Open <http://localhost:8000>. The page reloads when you save a file.

Before you commit, check that all links work:

```sh
uv run --group docs zensical build --clean --strict
```

The result is in `site/`, which Git ignores. A new page also needs a line under `nav` in `zensical.toml`.

## Publish

The workflow `.github/workflows/docs.yml` builds the pages and publishes them at <https://markosterk.github.io/plumbline/>. It runs when a push to `main` changes the documentation. You can also start it on GitHub, under **Actions**, **Documentation**, **Run workflow**.

GitHub needs one setting for this, once: in the repository, open **Settings**, **Pages**, and under **Build and deployment** set the **Source** to **GitHub Actions**. Without it, the workflow fails.

The version of Zensical is fixed in the `docs` group of `pyproject.toml`, so that the same pages come out on every computer.

## Pictures

The pictures are in `docs/assets/images`. They show the [example API](index.md#try-it-with-the-example-api) in a window of 1360 × 720, in the light theme and at double resolution. When the interface changes, take them again in the same way, with a separate database so that none of your own data is in them.
