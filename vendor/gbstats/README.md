> **Vendored copy — do not edit in place.** GrowthBook's stats engine
> (`packages/stats`), copied into this repository as a self-contained third-party
> project by `vendor/vendor_gbstats.sh`.
>
> - Source: https://github.com/growthbook/growthbook/tree/73039b1b4adf3912921af5f87c50da790c9be965/packages/stats
> - Commit (SHA): `73039b1b4adf3912921af5f87c50da790c9be965`
> - Pulled: 2026-06-13
> - License: MIT (see `LICENSE` in this directory)
> - Local cleanups: removed gen_notebook.py (drops nbformat), package.json,
>   poetry.lock, dev-requirements.txt. To upgrade, re-run the vendor script with
>   a newer SHA — never hand-edit here.

# GrowthBook Stats

The stats engine for GrowthBook, the open source A/B testing platform.

## Installation

```
pip install gbstats
```

## Usage

```python
import gbstats
```
