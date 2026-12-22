"""Diagnostic: occupation exposure split at the median, mean in each half, beside Table 2 of the paper
(0.045 below the median, 0.263 above; PDF p. 10). The paper's 384 occupations are the
vendor's categories (PDF p. 9), not the O*NET list, so this is a diagnostic, not a match test.
No switch is chosen by closeness to these numbers. Writes out/checks.txt."""
import importlib.util
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
spec = importlib.util.spec_from_file_location("occ", os.path.join(HERE, "01_occ_exposure.py"))
occ_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(occ_mod)

labels = pd.read_csv(os.path.join(ROOT, "inputs", "full_labelset.tsv"), sep="\t")
PAPER_LOW, PAPER_HIGH = 0.045, 0.263


def split_means(s):
    med = s.median()
    return s[s <= med].mean(), s[s > med].mean(), len(s), med


lines = ["Checks against the authors' numbers. Main output (Table 3, Employees, -0.003): cannot be run, the",
         "vendor panels are commercial. Below: diagnostic only, occupation exposure (Equation (1)) split at the median,",
         f"mean in each half, against Table 2 of the paper ({PAPER_LOW} low, {PAPER_HIGH} high). The paper's 384",
         "occupations are the vendor's categories, so a gap is expected and no switch was chosen from these pairs.",
         "Split rule: at or below the median is low. 6-digit = unweighted mean of the 8-digit codes within a SOC code.",
         "",
         "rater\tuntyped_tasks\tlevel\tn_occ\tmedian\tlow_ours\tlow_paper\thigh_ours\thigh_paper\tverdict"]
for rater in ["gpt4", "human"]:
    for untyped in ["drop", "core"]:
        o = occ_mod.occ_exposure(labels, rater=rater, untyped=untyped)
        o6 = o.assign(soc6=o["onet"].str[:7]).groupby("soc6")["alpha"].mean()
        for lev, s in [("8-digit", o.set_index("onet")["alpha"]), ("6-digit", o6)]:
            lo, hi, n, med = split_means(s)
            lines.append(f"{rater}\t{untyped}\t{lev}\t{n}\t{med:.3f}\t{lo:.3f}\t{PAPER_LOW}\t{hi:.3f}\t{PAPER_HIGH}\tdiagnostic only")
s = occ_mod.occ_exposure(labels, norm="sum").set_index("onet")["alpha"]
lo, hi, n, med = split_means(s)
lines.append(f"gpt4\tdrop\t8-digit, printed sum (no division)\t{n}\t{med:.3f}\t{lo:.3f}\t{PAPER_LOW}\t{hi:.3f}\t"
             f"{PAPER_HIGH}\tdiagnostic only: far above Table 2, consistent with the share reading of the text")
open(os.path.join(ROOT, "out", "checks.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
