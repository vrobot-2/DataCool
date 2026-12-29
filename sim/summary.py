"""Compare md.json with measured values; write results/ranking.csv and results/ranking.png."""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).parent / "results"
md = json.loads((OUT / "md.json").read_text(encoding="utf-8"))
ref = json.loads((OUT.parent / "measured.json").read_text(encoding="utf-8"))
LIMIT = 2.3  # OCP two-phase immersion spec, dielectric constant
rows = []
for name, r in md.items():
    m = ref[name]
    # The force field has fixed charges, so the electronic part (n^2 - 1) is added from the refractive index.
    dk = r["eps_orient"] + m["n"] ** 2 - 1
    err = lambda k: round(100 * (r[k] / m[k] - 1), 1) if m.get(k) else None
    rows.append(dict(fluid=name, boils_c=m["boils_c"], pfas=m["pfas"], burns=m["burns"], dk_simulated=round(dk, 2), dk_measured=m.get("dk"),
                     dk_ok=dk <= LIMIT, density_error_pct=err("density"), hvap_error_pct=err("hvap"),
                     hvap_simulated_kj_per_kg=r["hvap_kj_per_kg"], verdict=m["verdict"]))
with open(OUT / "ranking.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
for r in rows:
    print(r)

INK, DIM, BLUE = "#1f2329", "#5d6570", "#2a78d6"
plt.rcParams.update({"font.family": "Segoe UI", "font.size": 11, "text.color": INK, "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": INK})
show = sorted(rows, key=lambda r: r["dk_simulated"], reverse=True)
fig, ax = plt.subplots(figsize=(9.6, 5.4), dpi=150)
ax.barh(range(len(show)), [r["dk_simulated"] for r in show], height=0.5, color=BLUE, label="Simulated")
known = [(i, r["dk_measured"]) for i, r in enumerate(show) if r["dk_measured"]]
ax.scatter([v for _, v in known], [i for i, _ in known], s=52, color=INK, edgecolor="white", linewidth=1.5, zorder=3, label="Measured")
for i, r in enumerate(show):
    notes = [f"{r['dk_simulated']:.1f}"] + (["PFAS"] if r["pfas"] else []) + ([r["burns"]] if r["burns"] != "unknown" else [])
    ax.text(max(r["dk_simulated"] + 0.45, (r["dk_measured"] or 0) + 0.45, LIMIT + 0.3), i, "  ".join(notes[:1]) + ("   " + ", ".join(notes[1:]) if notes[1:] else ""), va="center")
ax.axvline(LIMIT, color=INK, lw=1, ls=(0, (4, 3)))
ax.text(LIMIT + 0.2, len(show) - 0.42, "limit for a server tank: 2.3", color=DIM, va="bottom")
ax.set_yticks(range(len(show)), [r["fluid"] for r in show]); ax.set_ylim(-0.6, len(show) - 0.1); ax.set_xlim(0, 28)
ax.set_xlabel("Dielectric constant at 25 °C (lower is better)")
ax.set_title("No simulated liquid passes every test", loc="left", fontsize=15, fontweight="bold", pad=14)
ax.spines[["top", "right", "left"]].set_visible(False); ax.spines["bottom"].set_color("#c9cdd2"); ax.tick_params(length=0)
ax.legend(loc="center right", frameon=False)
fig.tight_layout(); fig.savefig(OUT / "ranking.png")
