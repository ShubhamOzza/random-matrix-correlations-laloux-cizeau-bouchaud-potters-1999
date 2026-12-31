"""Today's S&P 500 list, daily adjusted closes from yfinance, and the windows the analysis uses.

Prices are cached in data/ (not committed). results.json records the hash of the constituent list and the date of
the price download, so a rerun on another day can be told apart.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import urllib.request

import numpy as np
import pandas as pd

from .config import ROOT

DATA = ROOT / "data"


def constituents(cfg: dict, refresh: bool = False) -> pd.DataFrame:
    """Symbol, name and GICS sector of today's index members."""
    path = DATA / "constituents.csv"
    if refresh or not path.exists():
        DATA.mkdir(exist_ok=True)
        req = urllib.request.Request(cfg["data"]["universe_url"], headers={"User-Agent": "Mozilla/5.0"})
        path.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    df = pd.read_csv(path)
    df["ticker"] = df["Symbol"].str.replace(".", "-", regex=False)
    return df[["ticker", "Security", "GICS Sector"]].rename(columns={"Security": "name", "GICS Sector": "sector"})


def prices(cfg: dict, refresh: bool = False) -> pd.DataFrame:
    """Daily adjusted closes, one column per ticker, cached as data/prices.csv.gz."""
    path = DATA / "prices.csv.gz"
    if refresh or not path.exists():
        import yfinance as yf
        tickers = constituents(cfg)["ticker"].tolist()
        parts = []
        for i in range(0, len(tickers), 100):
            px = yf.download(tickers[i:i + 100], start=cfg["data"]["start"], auto_adjust=True,
                             progress=False, threads=True)["Close"]
            parts.append(px)
        out = pd.concat(parts, axis=1).sort_index()
        out.index.name = "date"
        out.to_csv(path, compression="gzip")
        (DATA / "download.json").write_text(json.dumps({"downloaded": dt.date.today().isoformat()}))
    px = pd.read_csv(path, index_col=0, parse_dates=True)
    return px.dropna(how="all")


def log_returns(px: pd.DataFrame) -> pd.DataFrame:
    return np.log(px).diff().iloc[1:]


def info(cfg: dict) -> dict:
    meta = json.loads((DATA / "download.json").read_text()) if (DATA / "download.json").exists() else {}
    raw = (DATA / "constituents.csv").read_bytes()
    return {"constituents_sha256": hashlib.sha256(raw).hexdigest(), "n_constituents": len(pd.read_csv(io.BytesIO(raw))),
            "downloaded": meta.get("downloaded")}


def clean_columns(r: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Keep stocks with no missing day and no daily log move larger than the data-error bar."""
    ok = r.notna().all() & (r.abs().max() <= cfg["data"]["max_daily_abs_return"])
    return r.loc[:, ok]


def last_full_month_end(index: pd.DatetimeIndex) -> pd.Timestamp:
    last = index[-1]
    month_end = last + pd.offsets.MonthEnd(0)
    if last.normalize() < month_end.normalize():          # the last month in the data is not finished
        return (last - pd.offsets.MonthBegin(1)) - pd.Timedelta(days=1)
    return last


def window(r: pd.DataFrame, end: str, T: int, N: int, cfg: dict, rng: np.random.Generator) -> pd.DataFrame:
    """The T trading days ending on `end` (or the last full month for "latest"), N stocks drawn at random
    from those with complete, clean data; all of them if fewer than N qualify."""
    stop = last_full_month_end(r.index) if end == "latest" else pd.Timestamp(end)
    block = clean_columns(r.loc[:stop].iloc[-T:], cfg)
    cols = sorted(block.columns)
    if len(cols) > N:
        cols = sorted(rng.choice(cols, size=N, replace=False).tolist())
    return block[cols]
