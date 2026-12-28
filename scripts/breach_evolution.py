"""Exposure by incident date among addresses with a legislative start."""

from pathlib import Path

import pandas as pd
from utilities import clean_email_column_no_dedupe

DATA = Path(__file__).resolve().parents[1] / "data"
END = pd.Timestamp("2025-01-31")
# data/sg/sg_scrape.ipynb labels the 13th Parliament by its election year.
# Its first sitting was January 15, 2016.
SGP_OPENINGS = {
    2001: "2002-03-25",
    2006: "2006-11-02",
    2011: "2011-10-10",
    2015: "2016-01-15",
    2021: "2020-08-24",
}


def first_starts(roster):
    """One entry date per normalized address in the stage 06 roster."""
    start = pd.to_datetime(roster.leg_start_date)
    sg = roster.cc3.eq("SGP")
    openings = roster.leg_start_year[sg].map(SGP_OPENINGS)
    if openings.isna().any():
        raise ValueError("Missing Singapore opening date")
    dates = start.mask(sg, pd.to_datetime(openings))
    if roster.email.isna().any():
        raise ValueError("Missing address in the stage 06 roster")
    return dates.groupby(roster.email).min().dropna().rename("start")


def first_breaches(catalog):
    """Use the union of positive address-incident pairs from both sources."""
    hits = []
    for source in ("everypol", "scraped_pol"):
        matrix = pd.read_csv(DATA / f"{source}_hibp.csv")
        present = matrix.loc[matrix.Present, ["Filename", "Breach"]]
        hits.append(present.rename(columns={"Filename": "email"}))
    pairs = clean_email_column_no_dedupe(pd.concat(hits, ignore_index=True))
    pairs = pairs.drop_duplicates(["email", "Breach"])
    dates = pairs.Breach.map(catalog.set_index("Name").BreachDate)
    if dates.isna().any():
        raise ValueError("Missing breach date in the frozen catalog")
    return dates.groupby(pairs.email).min().rename("breach")


def cumulative(dates, days):
    """Count events through each day, including events before the window."""
    return dates.sort_values().searchsorted(days, side="right")


def series(addresses, days):
    """An address counts as breached once both entry and breach have occurred."""
    if not addresses.index.is_unique or addresses.start.isna().any():
        raise ValueError("Each address must enter the series only once")
    df = pd.DataFrame({"date": days})
    df["n_emails"] = cumulative(addresses.start, days)
    exposed = addresses.dropna(subset=["breach"])
    onset = exposed[["start", "breach"]].max(axis=1)
    df["n_breached_emails"] = cumulative(onset, days)
    df["pr"] = df.n_breached_emails / df.n_emails
    df["pr_diff"] = df.pr.diff()
    return df
