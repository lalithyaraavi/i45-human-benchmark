"""A safety-case argument (Goal Structuring Notation) for "at least as safe as a licensed, unimpaired human
driver", with ShadowFleet's results as the evidence.

GSN shapes: goal = claim (box), solution = evidence (ellipse), context and assumption = notes (rounded box, "A" suffix). A goal marked "to be developed" is a gap
that needs data ShadowFleet doesn't have (Waabi's fleet record and simulation results).

    python3 src/safety_case.py            # writes outputs/safety_case.dot and prints the tree
    CORRIDOR=i10 python3 src/safety_case.py
"""

import os

import pandas as pd

from corridor import HWY, LABEL, NAME, OUT, ROOT

KA = "serious or fatal (per 100M)"


def evidence(out_dir=OUT, corridor_label=LABEL):
    r = lambda f: pd.read_csv(os.path.join(out_dir, f))  # noqa: E731
    bias = r("bias_finding.csv").set_index("metric").loc[KA]
    sev = r("benchmark_severity.csv").set_index("group").loc["any crash"]
    mtp = r("miles_to_prove.csv")
    mtp = mtp[(mtp["benchmark"] == "matched + unimpaired") & (mtp["outcome"] == "serious or fatal")]
    m20 = mtp[mtp["improvement"] == 0.2].iloc[0]
    mexp = r("measured_exposure.csv")
    day_meas = mexp.loc[mexp["method"].str.startswith("measured: sun position x PennDOT"), "share"].iloc[0]
    day_qie = mexp.loc[mexp["method"].str.contains("QIE") & mexp["measure"].str.startswith("daylight"), "share"].iloc[0]
    sens = r("sensitivity.csv")
    sens = sens[(sens["outcome"] == "serious or fatal") & ~sens["assumption"].str.contains("unreported")]
    scn = r("scenario_priorities.csv")
    first = scn[scn["tier"] == "test first"]
    cmp_path = os.path.join(ROOT, "outputs", "corridor_comparison.csv")
    other = None
    if os.path.exists(cmp_path):
        c = pd.read_csv(cmp_path).set_index("metric").loc["matched (daylight, rural), serious/fatal per 100M"]
        mine = [k for k in c.index if k == corridor_label]
        rest = [k for k in c.index if k != corridor_label]
        if mine and rest:
            other = (rest[0], float(c[rest[0]]), float(c[mine[0]]))
    return {
        "hw": corridor_label, "bar": bias["B_matched_and_unimpaired"], "naive": bias["A_naive_all_conditions"],
        "crashes": int(sev["crashes"]), "miles_b": sev["truck_miles_millions"] / 1000,
        "m20_b": m20["miles_to_prove"] / 1e9, "zero_m": m20["zero_event_miles"] / 1e6,
        "day_meas": day_meas, "day_qie": day_qie,
        "sens_low": sens["low"].min(), "sens_high": sens["high"].max(),
        "n_first": len(first), "first_share": first["share_of_all_serious"].sum(),
        "top": scn.iloc[0]["collision"], "other": other,
    }


def nodes(e):
    """(id, kind, text, status) in reading order, plus edges. status: ok | open | note"""
    hw = e["hw"].split(" ")[0]
    other = (f"{e['other'][0].split(' ')[0]} gives {e['other'][1]:.2f}\n(this road: {e['other'][2]:.2f})"
             if e["other"] else "second corridor not run")
    top = {"rear end": "rear-end", "single vehicle": "single-vehicle"}.get(e["top"], e["top"])
    N = [
        ("G1", "goal", f"G1  The AV is at least as safe\nas a licensed, unimpaired\nhuman truck driver in the\n{hw} daylight, rural ODD", "top"),
        ("C1", "context", "C1  ODD: daylight, rural\nmain lanes (illustrative,\nnot Waabi's actual ODD)", "note"),
        ("C2", "context", "C2  Bar from Waabi's VSSA;\nserious/fatal crashes", "note"),
        ("G2", "goal", f"G2  The human benchmark\nis {e['bar']:.2f} serious crashes\nper 100M truck-miles", "ok"),
        ("G3", "goal", "G3  The AV's crash record\nclears that benchmark", "partial"),
        ("G4", "goal", "G4  The riskiest scenarios are\ncovered in simulation", "partial"),
        ("G21", "goal", "G2.1  Crash and mileage\ndata are correct", "ok"),
        ("G22", "goal", "G2.2  It matches the ODD\nand driver population", "ok"),
        ("G23", "goal", "G2.3  The benchmark is robust", "ok"),
        ("A1", "assumption", "A1  Truck share held at\none year; national\nunderreporting rates", "note"),
        ("E1", "solution", f"E1  {e['crashes']:,} crashes,\n{e['miles_b']:.1f}B truck-miles;\nSQL = Python", "ok"),
        ("E2", "solution", f"E2  Daylight share:\nmeasured {e['day_meas']:.0%},\nestimated {e['day_qie']:.0%}", "ok"),
        ("E3", "solution", f"E3  {other};\nassumptions: {e['sens_low']:.2f}-{e['sens_high']:.2f}\n(naive {e['naive']:.2f})", "ok"),
        ("G31", "goal", "G3.1  The pass/fail test is\nset before the data", "ok"),
        ("G32", "goal", "G3.2  Waabi's fleet\nrecord passes it", "open"),
        ("E4", "solution", f"E4  Exact Poisson test:\n{e['m20_b']:.1f}B miles for 20%\nsafer; {e['zero_m']:.0f}M at zero", "ok"),
        ("E5", "solution", "E5  Target checker,\nready for\nfleet data", "ok"),
        ("G41", "goal", f"G4.1  The riskiest scenarios\nare identified", "ok"),
        ("G42", "goal", "G4.2  Simulation shows\nsafe behaviour there", "open"),
        ("E6", "solution", f"E6  Top {e['n_first']} scenarios:\n{e['first_share']:.0%} of serious;\n#1 {top} at night", "ok"),
    ]
    E = [("G1", "C1", "ctx"), ("G1", "C2", "ctx"), ("G1", "G2", ""), ("G1", "G3", ""), ("G1", "G4", ""),
         ("G2", "G21", ""), ("G2", "G22", ""), ("G2", "G23", ""), ("G2", "A1", "ctx"),
         ("G21", "E1", ""), ("G22", "E2", ""), ("G23", "E3", ""),
         ("G3", "G31", ""), ("G3", "G32", ""), ("G31", "E4", ""), ("G32", "E5", ""),
         ("G4", "G41", ""), ("G4", "G42", ""), ("G41", "E6", "")]
    return N, E


def dot(e):
    N, E = nodes(e)
    ink, pink, green, paper = "#1d1c1a", "#ff2c6b", "#1e6b41", "#fffdf7"
    style = {
        "goal": 'shape=box, style="filled", fillcolor="white", color="{c}", penwidth=1.6',
                "solution": 'shape=ellipse, style="filled", fillcolor="#e7f1ea", color="{g}", penwidth=1.4, margin="0.04,0.04"',
        "context": 'shape=box, style="rounded,filled", fillcolor="#f5f2ea", color="#b8b2a6", penwidth=1, fontcolor="#5f5b55"',
        "assumption": 'shape=box, style="rounded,filled,dashed", fillcolor="#f5f2ea", color="#b8b2a6", penwidth=1, fontcolor="#5f5b55"',
    }
    lines = ["digraph G {", '  graph [rankdir=LR, bgcolor="transparent", nodesep=0.15, ranksep=0.3, pad=0.2];',
             f'  node [fontname="Overpass, Helvetica, Arial", fontsize=12, fontcolor="{ink}", margin="0.14,0.08"];',
             '  edge [color="#6b665f", arrowsize=0.7];']
    for nid, kind, text, status in N:
        st = style[kind].format(c=ink, g=green)
        if kind == "goal" and status == "open":
            st = f'shape=box, style="filled,dashed", fillcolor="{paper}", color="{pink}", penwidth=1.8'
            text += "\n(to be developed)"
        if kind == "goal" and status == "partial":
            st = f'shape=box, style="filled,dashed", fillcolor="white", color="{ink}", penwidth=1.6'
            text += "\n(partly supported)"
        if kind == "goal" and status == "top":
            st = f'shape=box, style="filled", fillcolor="white", color="{pink}", penwidth=2.4'
        label = text.replace('"', '\\"').replace("\n", "\\n")
        lines.append(f'  {nid} [label="{label}", {st}];')
    for a, b, kind in E:
        lines.append(f'  {a} -> {b} [{"style=dashed, arrowhead=empty" if kind == "ctx" else ""}];')
    lines.append("  { rank=same; G1; C1; C2; }")
    lines.append("}")
    return "\n".join(lines)


def text_tree(e):
    N, E = nodes(e)
    by = {n[0]: n for n in N}
    kids = {}
    for a, b, _ in E:
        kids.setdefault(a, []).append(b)
    out = []

    def walk(nid, depth):
        _, kind, text, status = by[nid]
        flag = {"open": " (to be developed)", "partial": " (partly supported)"}.get(status, "")
        out.append("  " * depth + f"- [{kind}] " + text.replace("\n", " ") + flag)
        for k in kids.get(nid, []):
            walk(k, depth + 1)
    walk("G1", 0)
    return "\n".join(out)


def main():
    e = evidence()
    d = dot(e)
    with open(os.path.join(OUT, "safety_case.dot"), "w") as f:
        f.write(d + "\n")
    print(f"{LABEL} ({HWY}, {NAME})\n" + text_tree(e))


if __name__ == "__main__":
    main()
