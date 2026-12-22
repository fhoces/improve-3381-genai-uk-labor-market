"""Equation (1) of the paper: occupation exposure from the public task labels of Eloundou et al.

alpha_o = sum over tasks t of occupation o of w_t * 1[task labelled E1], with w_t = 1.0 for core and
0.5 for supplemental tasks (PDF p. 7). The text calls it a share, so the default
divides by the sum of the weights.

Usage: python3 01_occ_exposure.py [--rater gpt4|human] [--norm share|sum] [--weights coresupp|equal]
                                  [--untyped drop|core|supp] [--labels PATH] [--out PATH]
"""
import argparse
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def occ_exposure(labels, rater="gpt4", norm="share", weights="coresupp", untyped="drop"):
    col = {"gpt4": "gpt4_exposure", "human": "human_exposure_agg"}[rater]
    d = labels[["O*NET-SOC Code", "Task Type", col]].copy()
    d.columns = ["onet", "ttype", "label"]
    if untyped == "drop":
        d = d[d["ttype"].notna()]
    else:
        d["ttype"] = d["ttype"].fillna({"core": "Core", "supp": "Supplemental"}[untyped])
    if weights == "coresupp":
        d["w"] = d["ttype"].map({"Core": 1.0, "Supplemental": 0.5})
    else:
        d["w"] = 1.0
    d["e1"] = (d["label"] == "E1").astype(float)
    d["we1"] = d["w"] * d["e1"]
    g = d.groupby("onet").agg(num=("we1", "sum"), den=("w", "sum"), ntasks=("w", "size"))
    g["alpha"] = g["num"] / g["den"] if norm == "share" else g["num"]
    return g.reset_index()[["onet", "alpha", "ntasks"]]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--rater", default="gpt4", choices=["gpt4", "human"])
    p.add_argument("--norm", default="share", choices=["share", "sum"])
    p.add_argument("--weights", default="coresupp", choices=["coresupp", "equal"])
    p.add_argument("--untyped", default="drop", choices=["drop", "core", "supp"])
    p.add_argument("--labels", default=os.path.join(ROOT, "inputs", "full_labelset.tsv"))
    p.add_argument("--out", default=os.path.join(ROOT, "out", "occ_exposure.csv"))
    a = p.parse_args()
    labels = pd.read_csv(a.labels, sep="\t")
    occ = occ_exposure(labels, a.rater, a.norm, a.weights, a.untyped)
    assert occ["onet"].is_unique
    if a.norm == "share":
        assert occ["alpha"].between(0, 1).all()
    occ.to_csv(a.out, index=False)
    print(f"wrote {a.out}: {len(occ)} occupations")


if __name__ == "__main__":
    main()
