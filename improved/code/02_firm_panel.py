"""Firm-month panel from vendor profile spells, firm exposure on 30 October 2022 (Equation (2)), and the
sample rules of the paper (PDF pp. 6-7).

Inputs (layout in out/layout.md):
  spells.csv  person_id, position_id, firm_id, onet_code, seniority (1 to 7), salary, start_date, end_date
              (dates YYYY-MM-DD; an empty end_date means the spell is ongoing)
  firms.csv   firm_id, industry
  occ_exposure.csv from 01_occ_exposure.py (onet, alpha)

Usage: python3 02_firm_panel.py --spells S --firms F --occ O --out PANEL.csv
       [--first 2021-08] [--last 2025-06] [--min-size 100] [--size-date 2022-10-30]
       [--active overlap|first-day] [--survive all-months|none]
"""
import argparse
import sys
import numpy as np
import os
import pandas as pd

sys_path_dir = os.path.dirname(os.path.abspath(__file__))
import sys as _sys
_sys.path.insert(0, sys_path_dir)
from io_util import read_input  # noqa: E402

TREAT_MONTH = pd.Period("2022-11", "M")
EXPOSURE_DATE = pd.Timestamp("2022-10-30")


def read_spells(path):
    s = read_input(path, dtype={"person_id": str, "position_id": str, "firm_id": str, "onet_code": str})
    s["start_date"] = pd.to_datetime(s["start_date"])
    s["end_date"] = pd.to_datetime(s["end_date"])  # NaT = ongoing
    return s


def firm_exposure(spells, occ, date=EXPOSURE_DATE):
    """Equation (2): employment-weighted mean of alpha over the people at the firm on the date.
    A person with several positions at one firm on the date gives each occupation an equal share of one."""
    on = spells[(spells["start_date"] <= date) & (spells["end_date"].isna() | (spells["end_date"] >= date))]
    on = on.merge(occ[["onet", "alpha"]], left_on="onet_code", right_on="onet", how="left")
    size = on.groupby("firm_id")["person_id"].nunique().rename("size_on_date")
    scored = on[on["alpha"].notna()].drop_duplicates(["firm_id", "person_id", "onet_code"]).copy()
    scored["w"] = 1.0 / scored.groupby(["firm_id", "person_id"])["onet_code"].transform("size")
    g = scored.groupby("firm_id").apply(lambda d: np.average(d["alpha"], weights=d["w"]), include_groups=False)
    out = pd.concat([size, g.rename("exposure")], axis=1).reset_index().rename(columns={"index": "firm_id"})
    return out


def monthly_panel(spells, first, last, active="overlap"):
    months = pd.period_range(first, last, freq="M")
    rows = []
    for m in months:
        m0, m1 = m.start_time, m.end_time.normalize()
        if active == "overlap":
            on = spells[(spells["start_date"] <= m1) & (spells["end_date"].isna() | (spells["end_date"] >= m0))]
        else:  # active on the first day of the month
            on = spells[(spells["start_date"] <= m0) & (spells["end_date"].isna() | (spells["end_date"] >= m0))]
        if on.empty:
            continue
        jun = on[on["seniority"].between(1, 3)]
        sen = on[on["seniority"].between(4, 7)]
        g = pd.DataFrame({
            "employees": on.groupby("firm_id")["person_id"].nunique(),
            "low_seniority": jun.groupby("firm_id")["person_id"].nunique(),
            "high_seniority": sen.groupby("firm_id")["person_id"].nunique(),
            "av_comp": on.groupby("firm_id")["salary"].mean(),
        })
        g[["low_seniority", "high_seniority"]] = g[["low_seniority", "high_seniority"]].fillna(0)
        g["month"] = str(m)
        rows.append(g.reset_index().rename(columns={"index": "firm_id"}))
    p = pd.concat(rows, ignore_index=True)
    p["frac_low_seniority"] = p["low_seniority"] / p["employees"]
    return p, months


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--spells", required=True)
    a.add_argument("--firms", required=True)
    a.add_argument("--occ", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--first", default="2021-08")
    a.add_argument("--last", default="2025-06")
    a.add_argument("--min-size", type=int, default=100)
    a.add_argument("--size-date", default="2022-10-30")
    a.add_argument("--active", default="overlap", choices=["overlap", "first-day"])
    a.add_argument("--survive", default="all-months", choices=["all-months", "none"])
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()

    spells = read_spells(o.spells)
    firms = read_input(o.firms, dtype={"firm_id": str, "industry": str})
    occ = read_input(o.occ, dtype={"onet": str})
    if firms["firm_id"].duplicated().any():
        sys.exit("stop: firms.csv has more than one row for a firm; its firm-months would be counted twice")
    if occ["onet"].duplicated().any():
        sys.exit("stop: the exposure file has more than one row for an occupation")
    if not spells["onet_code"].isin(occ["onet"]).any():
        sys.exit("stop: no onet_code of spells.csv is in the exposure file (codes need 8 digits, as in 11-1011.00)")

    expo = firm_exposure(spells, occ, pd.Timestamp(o.size_date))
    panel, months = monthly_panel(spells, o.first, o.last, o.active)

    keep = expo[(expo["size_on_date"] >= o.min_size) & expo["exposure"].notna()]["firm_id"]
    n_all, n_size = len(expo), int((expo["size_on_date"] >= o.min_size).sum())
    panel = panel[panel["firm_id"].isin(keep)]
    if o.survive == "all-months":
        n = panel.groupby("firm_id")["month"].nunique()
        panel = panel[panel["firm_id"].isin(n[n == len(months)].index)]
    panel = panel.merge(expo, on="firm_id").merge(firms, on="firm_id", how="left")
    if panel["industry"].isna().any():
        sys.exit("stop: firms with no industry in firms.csv")

    per_firm = panel.groupby("firm_id")["month"].nunique()
    balanced = (per_firm == len(months)).all()
    if o.survive == "all-months":
        assert balanced, "panel not balanced under the survival rule"
    mp = pd.PeriodIndex(panel["month"], freq="M")
    panel["event_time"] = [(m - TREAT_MONTH).n for m in mp]
    panel["post"] = (panel["event_time"] >= 0).astype(int)
    panel.to_csv(o.out, index=False)
    if not o.quiet:
        blank = spells[["onet_code", "seniority", "salary"]].isna().sum()
        print(f"spells: {len(spells)}; occupation without a score: {(~spells['onet_code'].isin(occ['onet'])).sum()} "
              f"(kept in headcounts, left out of exposure); seniority empty: {blank['seniority']} "
              f"(in neither group); salary empty: {blank['salary']} (left out of the mean)")
        print(f"firms on {o.size_date}: {n_all}; with {o.min_size} or more people: {n_size}; "
              f"of these with an exposure score: {len(keep)}; after the survival rule: {panel['firm_id'].nunique()}")
        print(f"wrote {o.out}: {panel['firm_id'].nunique()} firms, {len(panel)} firm-months, "
              f"{len(months)} months, balanced={balanced}")


if __name__ == "__main__":
    main()
