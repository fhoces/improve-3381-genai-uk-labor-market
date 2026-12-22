"""Equation (4) (static) and Equation (3) (event study) of the paper, by a two-way within estimator:
firm fixed effects and industry-by-month fixed effects absorbed by alternating projections, errors
clustered by firm (PDF p. 11).

Exposure is divided by its standard deviation across the firms of the estimation sample (PDF p. 11,
"We standardize the exposure coefficients"); centring does not change the coefficient, because exposure
times the month mean is absorbed by the industry-by-month effects.

Usage: python3 03_did.py --panel PANEL.csv --out TABLE.csv [--model static|event] [--fe industry-month|month]
       [--correction reghdfe|none] [--share-zero drop|keep] [--outcome COLUMN]
       event model only: [--ref -1] [--tmin -15] [--tmax 30]
The static model uses every month of the panel file: its window is set in 02_firm_panel.py (--first, --last).
"""
import argparse
import numpy as np
import os
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys_path_dir = os.path.dirname(os.path.abspath(__file__))
import sys as _sys
_sys.path.insert(0, sys_path_dir)
from io_util import read_input  # noqa: E402

# "share": level, on the firm-months with at least one low-seniority person. Table 3 prints the same count for
# Low seniority and Frac. low seniority (1,267,955), below the count for Employees (1,268,013).
OUTCOMES = [("Employees", "employees", "log"), ("Low seniority", "low_seniority", "log"),
            ("High seniority", "high_seniority", "log"), ("Frac. low seniority", "frac_low_seniority", "share"),
            ("Av. comp.", "av_comp", "level")]


def demean(M, groups, tol=1e-12, maxit=10000):
    """Alternating projections: subtract group means for each grouping in turn until no change."""
    M = np.array(M, dtype=float, copy=True)
    codes = [pd.factorize(g)[0] for g in groups]
    counts = [np.bincount(c) for c in codes]
    for _ in range(maxit):
        delta = 0.0
        for c, n in zip(codes, counts):
            for j in range(M.shape[1]):
                means = np.bincount(c, weights=M[:, j]) / n
                M[:, j] -= means[c]
                delta = max(delta, np.abs(means).max())
        if delta < tol:
            return M
    raise RuntimeError("demeaning did not converge")


def n_components(g1, g2):
    """Connected components of the two groupings: the number of redundant fixed effects."""
    a, b = pd.factorize(g1)[0], pd.factorize(g2)[0]
    na, n = a.max() + 1, a.max() + b.max() + 2
    return connected_components(coo_matrix((np.ones(len(a)), (a, b + na)), shape=(n, n)), directed=False)[0]


def within_ols(y, X, groups, cluster, correction="reghdfe", nested=(True, False)):
    """OLS of y on X after absorbing the groups; sandwich errors clustered by `cluster`.
    correction 'none': no small-sample factor. 'reghdfe': G/(G-1) * (N-1)/(N-K), where K counts the
    regressors and the levels of the groupings not nested in the clusters (the firm effects are)."""
    Z = demean(np.column_stack([y, X]), groups)
    yt, Xt = Z[:, 0], Z[:, 1:]
    XtX_inv = np.linalg.inv(Xt.T @ Xt)
    b = XtX_inv @ Xt.T @ yt
    e = yt - Xt @ b
    cl = pd.factorize(cluster)[0]
    G = cl.max() + 1
    S = np.zeros((G, Xt.shape[1]))
    np.add.at(S, cl, Xt * e[:, None])
    V = XtX_inv @ (S.T @ S) @ XtX_inv
    N = len(yt)
    K = Xt.shape[1] + sum(len(np.unique(g)) - 1 for g, nest in zip(groups, nested) if not nest)
    if correction == "reghdfe":
        V *= G / (G - 1) * (N - 1) / (N - K)
    ss_res = (e ** 2).sum()
    ss_tot = ((y - y.mean()) ** 2).sum()
    k_all = Xt.shape[1] + sum(len(np.unique(g)) for g in groups) - n_components(*groups)
    r2 = 1 - ss_res / ss_tot
    adj = 1 - (1 - r2) * (N - 1) / (N - k_all)
    return b, np.sqrt(np.diag(V)), N, adj


def prepare(panel, fe):
    p = panel.copy()
    firm_sd = p.drop_duplicates("firm_id")["exposure"].std(ddof=1)
    p["exposure_std"] = p["exposure"] / firm_sd
    fe2 = p["industry"].astype(str) + "|" + p["month"].astype(str) if fe == "industry-month" else p["month"].astype(str)
    return p, fe2


def outcome(p, col, kind, share_zero="drop"):
    yv = p[col].astype(float)
    if kind == "log":
        yv = np.log(yv.where(yv > 0))  # log of zero dropped
    elif kind == "share" and share_zero == "drop":
        yv = yv.where(p["low_seniority"] > 0)
    return yv


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--panel", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--model", default="static", choices=["static", "event"])
    a.add_argument("--fe", default="industry-month", choices=["industry-month", "month"])
    a.add_argument("--correction", default="reghdfe", choices=["reghdfe", "none"])
    a.add_argument("--share-zero", default="drop", choices=["drop", "keep"],
                   help="firm-months with no low-seniority person in the Frac. low seniority column")
    a.add_argument("--ref", type=int, default=None, help="event model only, default -1")
    a.add_argument("--tmin", type=int, default=None, help="event model only, default -15")
    a.add_argument("--tmax", type=int, default=None, help="event model only, default 30")
    a.add_argument("--outcome", default=None, help="one panel column only (default: the five of Table 3)")
    a.add_argument("--quiet", action="store_true")
    o = a.parse_args()
    if o.model == "static" and any(v is not None for v in (o.ref, o.tmin, o.tmax)):
        a.error("--ref, --tmin and --tmax belong to the event model; set the static window in 02_firm_panel.py")
    o.ref, o.tmin, o.tmax = (d if v is None else v for v, d in ((o.ref, -1), (o.tmin, -15), (o.tmax, 30)))

    panel = read_input(o.panel, dtype={"firm_id": str, "industry": str, "month": str})
    p, fe2 = prepare(panel, o.fe)
    outs = [t for t in OUTCOMES if o.outcome in (None, t[1])]
    rows = []
    for label, col, kind in outs:
        yv = outcome(p, col, kind, o.share_zero)
        if o.model == "static":
            X = (p["exposure_std"] * p["post"]).to_frame("LLM exposure x Post")
        else:
            taus = [t for t in range(o.tmin, o.tmax + 1) if t != o.ref]
            X = pd.DataFrame({f"tau{t}": p["exposure_std"] * (p["event_time"] == t) for t in taus})
        ok = yv.notna() & p["event_time"].between(o.tmin, o.tmax) if o.model == "event" else yv.notna()
        b, se, N, adj = within_ols(yv[ok].values, X[ok].values, [p.loc[ok, "firm_id"].values, fe2[ok].values],
                                   p.loc[ok, "firm_id"].values, o.correction)
        for name, bb, ss in zip(X.columns, b, se):
            rows.append({"outcome": label, "term": name, "coef": bb, "se": ss, "observations": N, "adj_r2": adj})
    pd.DataFrame(rows).to_csv(o.out, index=False)
    if not o.quiet:
        print(f"wrote {o.out}")


if __name__ == "__main__":
    main()
