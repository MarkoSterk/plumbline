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

## Versions

Readers choose a version at the top of the site. [mike](https://zensical.org/docs/compatibility/mkdocs/mike/), in the edition for Zensical, builds each one into its own folder on the branch `gh-pages`, which GitHub Pages serves at <https://plumbline.markosterk.com/>:

| Folder | Contents |
| --- | --- |
| `dev` | The documentation on `main` |
| `0.2.0` and so on | The documentation of a release, as it was at its tag |
| `latest` | A copy of the newest release. The site opens with it. |

On the [installation page](../guide/install.md), the download buttons lead to the files of the release of the version shown. The page gets the version from Zensical's macros. They are on only for pages that begin with `render_macros: true`, because elsewhere `{{name}}` stands for a variable of Plumbline.

## Publish

The workflow `.github/workflows/docs.yml` publishes by itself:

- A push to `main` that changes the documentation updates `dev`. You can also start this on GitHub, under **Actions**, **Documentation**, **Run workflow**.
- Publishing a [release](packaging.md#release-a-version) adds its version and makes it `latest`. This fails when the release has no Windows installer, because the download button would lead nowhere. The workflow **Release** adds it; if it is missing, add it to the release and run the workflow **Documentation** again.

Changes on `main` don't reach a released version. To correct one, check out its tag, change the pages and publish it again:

```sh
uv run --group docs mike deploy --push --update-aliases 0.2.0 latest
```

Leave out `--update-aliases` and `latest` when it is not the newest release. To see all versions as they are on your local `gh-pages`, run `uv run --group docs mike serve`.

These files at the top of `gh-pages` are not built, and mike leaves them alone:

- `CNAME` has the address of the site. It must match `site_url` in `zensical.toml` and the **Custom domain** in the repository settings, under **Pages**.
- `404.html` sends addresses without a version, such as `/guide/install/`, to `latest`. Plumbline 0.2.0 opens such an address in its messages, so keep it.
- `index.html` opens `latest`. It comes from `mike set-default latest`.

The versions of Zensical and mike are fixed in the `docs` group of `pyproject.toml`, so that the same pages come out on every computer.

## Pictures

The pictures are in `docs/assets/images`. They show the [example API](index.md#try-it-with-the-example-api) in a window of 1360 × 720, in the light theme and at double resolution. When the interface changes, take them again in the same way, with a separate database so that none of your own data is in them.
