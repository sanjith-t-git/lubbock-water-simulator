# Lubbock Water and Data Center Simulator

How would data centers change Lubbock's water supply outlook, and what could that mean for
household water costs? This tool shows scenarios and their assumptions. It takes no position on
whether data centers should be approved.

**Status:** Day 1 of 7 done (data check). No forecasts yet. See [docs/data_check.md](docs/data_check.md).

## Run it
Needs Python 3.11+ and `curl`.

```
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt -e .
.venv/bin/python scripts/download.py
.venv/bin/pytest
```

## Layout
- `scripts/download.py` fetches every source and records its URL, date and checksum in `data/raw/manifest.csv`
- `src/lubbock_water/` has unit conversions and data loaders
- `data/reference.csv` has every cited figure with its source, page and label (measured, modeled or assumed)

## License
Code is under the [MIT License](LICENSE). Data in `data/raw/` comes from the agencies listed in
`data/raw/manifest.csv` and is not covered by it.
