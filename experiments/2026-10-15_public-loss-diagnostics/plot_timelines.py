"""H4の観測区間と記録イベントを描く。最後の観測を撃墜時刻とは扱わない。"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent
matches = json.loads((ROOT / "h4_matches.json").read_text())
traces = json.loads((ROOT / "h4_timelines.json").read_text())
fig, axes = plt.subplots(5, 2, figsize=(13, 12), sharex=True, sharey=True)
for axis, match in zip(axes.flat, matches):
    for row in [item for item in traces if item["match"] == match["match"]]:
        index = row["aircraft_index"]
        color = "#2479aa" if index in (1, 4) else "#6d7280"
        axis.plot([row["first_time"], row["last_time"]], [index, index], color=color, linewidth=3)
        axis.plot(row["last_time"], index, marker="o", markerfacecolor="white", markeredgecolor=color, markersize=4)
        axis.scatter(row["mws_times"], [index] * len(row["mws_times"]), color="#d86939", s=7, zorder=3)
        axis.scatter([event["observed_time"] for event in row["ammo_decreases"]], [index] * len(row["ammo_decreases"]), color="black", marker="|", s=90, zorder=4)
        if row["first_estimated_escort_ready_time"] is not None:
            axis.scatter([row["first_estimated_escort_ready_time"]], [index], color="#19874e", marker="^", s=35, zorder=5)
    axis.set_title(f"#{match['match']:02d} {match['own']} / {match['result']} / own survivors: {match['own_num_alives']:g}", fontsize=10, loc="left")
    axis.set_yticks([1, 2, 3, 4], ["F1 outer", "F2 central", "F3 central", "F4 outer"])
    axis.set_ylim(4.5, .5)
    axis.set_xlim(-10, 1220)
    axis.grid(axis="x", alpha=.2)
    axis.tick_params(labelsize=8)
    axis.spines[["top", "right"]].set_visible(False)
for axis in axes[-1]:
    axis.set_xlabel("Recorded simulation time (s)")
legend = [Line2D([], [], marker="o", color="#2479aa", markerfacecolor="white", label="Observed interval; circle = last sample"),
          Line2D([], [], marker=".", linestyle="", color="#d86939", label="MWS alert sample"),
          Line2D([], [], marker="|", linestyle="", color="black", markersize=10, label="Ammo decrease observed"),
          Line2D([], [], marker="^", linestyle="", color="#19874e", label="First estimated-escort gate + ammo + no MWS")]
fig.legend(handles=legend, loc="lower center", ncol=2, fontsize=9, bbox_to_anchor=(.5, .025))
fig.suptitle("H4: observed flight intervals and events in 10 Public match details", fontsize=14, y=.99)
fig.text(.5, .008, "Last sample is not a verified death/end time. Estimated escort identity and native launchability are unverified.", ha="center", fontsize=9)
fig.tight_layout(rect=(0, .08, 1, .97))
fig.savefig(ROOT / "h4_timelines.svg")
svg = ROOT / "h4_timelines.svg"
svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
fig.savefig(ROOT / "h4_timelines.png", dpi=120)
plt.close(fig)
print("Saved h4_timelines.svg and h4_timelines.png")
