# Helping

The most useful thing is a flame that was missed, or a mark that is not a flame. Open an issue with the number of the place (NW45, for example) or its coordinates, and the day of the picture.

To work on the code:

```sh
python -m venv .venv && . .venv/bin/activate
pip install --require-hashes -r requirements.lock
pip install --no-deps --no-build-isolation -e .
ruff format --check . && ruff check . && mypy && pytest -q
python tools/build_site.py dist && python tests/browser_smoke.py dist
```

The last command opens Chrome. To use the Chromium that Playwright downloads, set `WAHAG_BROWSER` to nothing.

A change to `wahag/heat.py` changes what counts as a flame, so the whole record has to be read again with `python tools/gather.py`, which takes half an hour on a good line, and the check by eye in [docs/method.md](docs/method.md) repeated. The record in `data/` is written by the program and never by hand.

Text on the page is in `site/text.toml`, once in English and once in Arabic. Change both. Numbers in the text are worked out by `tools/build_site.py`.
