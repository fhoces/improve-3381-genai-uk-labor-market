"""Execution test of the chain on MADE-UP files. Writes only "passed" or "failed" per check to
test/RESULT.txt; prints no number; deletes the made-up files and their outputs at the end.
The made-up files carry the first line "MADE UP, FOR EXECUTION ONLY". They are not a stand-in for the
vendor data, and nothing computed on them is a result."""
import os
import shutil
import subprocess
import sys
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CODE = os.path.join(ROOT, "code")
TMP = os.path.join(HERE, "tmp")
MARK = "MADE UP, FOR EXECUTION ONLY\n"
sys.path.insert(0, CODE)
import importlib.util  # noqa: E402
spec = importlib.util.spec_from_file_location("did", os.path.join(CODE, "03_did.py"))
did = importlib.util.module_from_spec(spec)
spec.loader.exec_module(did)

rng = np.random.default_rng(20261218)
BETA = -0.03  # planted, made up
results = []


def check(name, ok):
    results.append(f"{name}: {'passed' if ok else 'failed'}")


def write(df, name):
    path = os.path.join(TMP, name)
    with open(path, "w") as f:
        f.write(MARK)
        df.to_csv(f, index=False)
    return path


def build_fixture():
    months = pd.period_range("2021-01", "2025-06", freq="M")
    T = len(months)
    oct22 = list(months).index(pd.Period("2022-10", "M"))
    post = np.array([m >= pd.Period("2022-11", "M") for m in months])
    occ = pd.DataFrame({"onet": [f"00-00{i:02d}.00" for i in range(10)],
                        "alpha": [0.02, 0.04, 0.06, 0.08, 0.10, 0.25, 0.35, 0.45, 0.55, 0.65]})
    low_codes, high_codes = list(occ["onet"][:5]), list(occ["onet"][5:])
    alpha = dict(zip(occ["onet"], occ["alpha"]))
    inds = [f"IND{j}" for j in range(6)]
    d = {j: np.cumsum(rng.normal(0, 0.01, T)) for j in inds}
    firms = []
    for i in range(240):
        firms.append(("main", f"F{i:04d}"))
    for i in range(15):
        firms.append(("small", f"S{i:04d}"))
    for i in range(15):
        firms.append(("exit", f"X{i:04d}"))
    frows, spells, truth = [], [], {}
    expo = {}
    plan = {}
    for kind, fid in firms:
        ind = inds[rng.integers(len(inds))]
        a = np.log(rng.uniform(30, 80)) if kind == "small" else np.log(rng.uniform(140, 400))
        p_high = rng.uniform(0.1, 0.9)
        K = 1200
        codes = np.where(rng.random(K) < p_high, rng.choice(high_codes, K), rng.choice(low_codes, K))
        codes = np.where(rng.random(K) < 0.03, "00-9999.00", codes)  # occupation with no score
        dup = rng.random(K) < 0.05
        dup_codes = rng.choice(high_codes + low_codes, K)
        eps = rng.normal(0, 0.01, T)
        n_pre = np.round(np.exp(a + d[ind] + eps)).astype(int)
        n_oct = n_pre[oct22]
        # exposure on 30 October 2022: people k < n_oct, equal share of one per occupation held
        num = den = 0.0
        for k in range(n_oct):
            held = [codes[k]] + ([dup_codes[k]] if dup[k] else [])
            held = list(dict.fromkeys(held))
            sc = [c for c in held if c in alpha]
            if not sc:
                continue
            for c in sc:
                num += alpha[c] / len(sc)
            den += 1.0
        expo[fid] = num / den
        plan[fid] = dict(kind=kind, ind=ind, a=a, eps=eps, codes=codes, dup=dup, dup_codes=dup_codes,
                         sen=rng.integers(1, 8, K), sal=rng.uniform(20000, 120000, K), n_oct=n_oct)
        frows.append({"firm_id": fid, "industry": ind})
    kept = [f for f, v in plan.items() if v["kind"] == "main"]
    sd = np.std([expo[f] for f in kept], ddof=1)
    for fid, v in plan.items():
        n = np.round(np.exp(v["a"] + d[v["ind"]] + BETA * expo[fid] / sd * post + v["eps"])).astype(int)
        if v["kind"] == "exit":
            n[oct22 + 1 + rng.integers(3, 20):] = 0
        truth[fid] = n
        for k in range(int(n.max())):
            active = k < n
            t = 0
            while t < T:
                if not active[t]:
                    t += 1
                    continue
                s = t
                while t < T and active[t]:
                    t += 1
                start = months[s].start_time if s > 0 else pd.Timestamp("2019-05-01")
                end = "" if t == T else months[t - 1].end_time.strftime("%Y-%m-%d")
                base = {"person_id": f"{fid}_{k}", "firm_id": fid, "seniority": v["sen"][k], "salary": v["sal"][k],
                        "start_date": start.strftime("%Y-%m-%d"), "end_date": end}
                spells.append({**base, "position_id": f"{fid}_{k}_{s}", "onet_code": v["codes"][k]})
                if v["dup"][k] and v["dup_codes"][k] != v["codes"][k]:
                    spells.append({**base, "position_id": f"{fid}_{k}_{s}b", "onet_code": v["dup_codes"][k]})
    cols = ["person_id", "position_id", "firm_id", "onet_code", "seniority", "salary", "start_date", "end_date"]
    return (pd.DataFrame(spells)[cols], pd.DataFrame(frows), occ, truth, expo, kept, months)


def run(args):
    r = subprocess.run([sys.executable, "-I"] + args + ["--quiet"], capture_output=True, text=True, cwd=CODE)
    return r.returncode == 0


def main():
    os.makedirs(TMP, exist_ok=True)
    try:
        spells, firms, occ, truth, expo, kept, months = build_fixture()
        sp, fp, op = write(spells, "spells.csv"), write(firms, "firms.csv"), write(occ, "occ.csv")
        panel_path = os.path.join(TMP, "panel.csv")
        ok = run(["02_firm_panel.py", "--spells", sp, "--firms", fp, "--occ", op, "--out", panel_path])
        check("02_firm_panel.py finishes", ok)
        panel = pd.read_csv(panel_path, dtype={"firm_id": str, "month": str})
        check("sample rules keep exactly the planted firms (small and exiting firms dropped)",
              set(panel["firm_id"]) == set(kept))
        check("panel balanced, 47 months per firm (August 2021 to June 2025)",
              (panel.groupby("firm_id")["month"].nunique() == 47).all() and len(panel) == 47 * len(kept))
        mi = {str(m): i for i, m in enumerate(months)}
        exp_n = np.array([truth[f][mi[m]] for f, m in zip(panel["firm_id"], panel["month"])])
        check("headcount equals the planted unique people per firm-month (duplicate positions counted once)",
              (panel["employees"].values == exp_n).all())
        e = panel.drop_duplicates("firm_id").set_index("firm_id")["exposure"]
        check("firm exposure on 30 October 2022 equals the planted composition (Equation (2))",
              all(abs(e[f] - expo[f]) < 1e-12 for f in kept))

        tab = os.path.join(TMP, "table.csv")
        ok = run(["03_did.py", "--panel", panel_path, "--out", tab])
        check("03_did.py static model finishes for the five outcomes of Table 3", ok)
        t = pd.read_csv(tab)
        r = t[t["outcome"] == "Employees"].iloc[0]
        check("planted effect inside the 95 percent interval (Employees)",
              r["coef"] - 1.96 * r["se"] <= BETA <= r["coef"] + 1.96 * r["se"])
        check("observation count equals firms times months", int(r["observations"]) == len(panel))

        ev = os.path.join(TMP, "event.csv")
        ok = run(["03_did.py", "--panel", panel_path, "--out", ev, "--model", "event", "--outcome", "employees"])
        check("03_did.py event study finishes", ok)
        tv = pd.read_csv(ev)
        tau = tv["term"].str.replace("tau", "").astype(int)
        check("event study has 45 coefficients (event time -15 to 30, -1 left out)", len(tv) == 45)
        check("mean of the post coefficients within 20 percent of the planted effect",
              abs(tv.loc[tau >= 0, "coef"].mean() - BETA) < 0.2 * abs(BETA))

        # within estimator against dummy-variable OLS in statsmodels, on an unbalanced panel
        import statsmodels.formula.api as smf
        p, fe2 = did.prepare(panel, "industry-month")
        sub = p.sample(frac=0.9, random_state=7).copy()
        sub = sub[sub["firm_id"].isin(sub["firm_id"].unique()[:80])].copy()
        sub["y"] = np.log(sub["employees"])
        sub["x"] = sub["exposure_std"] * sub["post"]
        sub["indm"] = sub["industry"] + "|" + sub["month"]
        b, se, N, adj = did.within_ols(sub["y"].values, sub[["x"]].values,
                                     [sub["firm_id"].values, sub["indm"].values], sub["firm_id"].values, "none")
        m = smf.ols("y ~ x + C(firm_id) + C(indm)", data=sub).fit(
            cov_type="cluster", cov_kwds={"groups": pd.factorize(sub["firm_id"])[0], "use_correction": False})
        check("panel used for the estimator test is unbalanced", sub.groupby("firm_id").size().nunique() > 1)
        check("within estimator equals dummy-variable OLS: coefficient",
              abs(b[0] - m.params["x"]) < 1e-8 * max(1, abs(m.params["x"])))
        check("within estimator equals dummy-variable OLS: firm-clustered standard error",
              abs(se[0] / m.bse["x"] - 1) < 1e-6)
        check("adjusted R-squared equals dummy-variable OLS", abs(adj - m.rsquared_adj) < 1e-9)

        # added 2026-12-21: sample of the share column, inputs that must stop, the active-spell switch
        z = panel.copy()
        z.loc[z.index[::500], ["low_seniority", "frac_low_seniority"]] = 0
        zp = write(z, "panel_zero.csv")
        ok = run(["03_did.py", "--panel", zp, "--out", tab])
        n = pd.read_csv(tab).set_index("outcome")["observations"]
        check("share column drops the firm-months with no low-seniority person, as Table 3's counts do",
              ok and n["Frac. low seniority"] == n["Low seniority"] == n["Employees"] - (z["low_seniority"] == 0).sum())
        twice = write(pd.concat([firms, firms.iloc[:3]]), "firms_twice.csv")
        check("02 stops when a firm has two rows in firms.csv",
              not run(["02_firm_panel.py", "--spells", sp, "--firms", twice, "--occ", op, "--out", tab]))
        check("03 stops when an event-study switch is given to the static model",
              not run(["03_did.py", "--panel", panel_path, "--out", tab, "--tmin", "-15"]))
        mid = spells.copy()
        mid.loc[mid["start_date"] == "2023-03-01", "start_date"] = "2023-03-15"
        mp, heads = write(mid, "spells_mid.csv"), {}
        for how in ("overlap", "first-day"):
            out = os.path.join(TMP, "panel_mid.csv")
            run(["02_firm_panel.py", "--spells", mp, "--firms", fp, "--occ", op, "--out", out, "--active", how])
            q = pd.read_csv(out)
            heads[how] = q[q["month"] == "2023-03"]["employees"].sum()
        check("switch --active: people who start in mid-month count under overlap and not under first-day",
              heads["first-day"] < heads["overlap"])
    except Exception as exc:  # noqa: BLE001
        check(f"test run raised {type(exc).__name__}", False)
    finally:
        shutil.rmtree(TMP, ignore_errors=True)
    with open(os.path.join(HERE, "RESULT.txt"), "w") as f:
        f.write("Execution test on made-up files. Only passed or failed is recorded.\n")
        f.write("\n".join(results) + "\n")
    print("\n".join(results))


if __name__ == "__main__":
    main()
