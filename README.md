# heath

Track work hours by project in the terminal.

## Install with uv

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git.
The commands below select Python 3.14 because the current CLI uses syntax
that Python 3.13 cannot parse. uv can download the interpreter if needed.

```sh
uv tool install --python 3.14 git+https://github.com/jonatanskogsfors/heath.git
heath --version
heath --help
```

If your shell cannot find `heath`, run `uv tool dir --bin` and check that the
directory it prints is on your `PATH`.

For a one-off run without adding `heath` to your `PATH`, use `uvx`.

```sh
uvx --python 3.14 --from git+https://github.com/jonatanskogsfors/heath.git heath --help
```

## Run from a checkout

From the repository root, use the dependencies in `uv.lock` without installing
development tools or activating a virtual environment.

```sh
uv run --locked --no-dev --python 3.14 heath --help
```
