from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from gensched import RULES, check_schedule, dispatch_schedule, n_machines, parse_instance, run_ga, spt_schedule

DATA_DIR = Path(__file__).parent / "data"
BKS = {"ta01": 1231, "ta02": 1244, "ta03": 1218, "ta04": 1175, "ta05": 1224,
       "ta06": 1238, "ta07": 1227, "ta08": 1217, "ta09": 1274, "ta10": 1241}

st.set_page_config(page_title="GenSched", layout="wide")
st.title("GenSched: genetic algorithm vs dispatching rules")
st.caption("Job shop scheduling: minimise the makespan (time when the last job finishes).")

with st.sidebar:
    source = st.radio("Instance", ["Taillard benchmark", "Upload file", "Paste text"])
    text, bks = None, None
    if source == "Taillard benchmark":
        name = st.selectbox("Instance", sorted(BKS))
        text, bks = (DATA_DIR / name).read_text(), BKS[name]
    elif source == "Upload file":
        f = st.file_uploader("Taillard-format file")
        text = f.getvalue().decode() if f else None
    else:
        text = st.text_area("First line: jobs machines. Then one line per job: machine duration ...",
                            "3 3\n0 3 1 2 2 2\n0 2 2 1 1 4\n1 4 2 3 0 1", height=180)
    time_limit = st.slider("GA time budget (s)", 2, 60, 10)
    pop_size = st.slider("Population size", 20, 200, 60, step=10)
    mutation = st.slider("Mutation rate", 0.0, 1.0, 0.3, step=0.05)
    seed = st.number_input("Random seed", 0, 10_000, 1)
    run = st.button("Run", type="primary", disabled=not text)

if run:
    try:
        jobs = parse_instance(text)
    except Exception as e:
        st.error(f"Could not read the instance: {e}")
        st.stop()
    spt = spt_schedule(jobs)
    spt_cmax = check_schedule(jobs, spt)
    bar = st.progress(0.0, text="Running genetic algorithm...")
    cmax, sched, runtime, gens = run_ga(
        jobs, time_limit, int(seed), pop_size=pop_size, mutation_rate=mutation,
        progress=lambda f, best: bar.progress(f, text=f"Best makespan so far: {best}"))
    bar.empty()
    assert check_schedule(jobs, sched) == cmax
    rule_scheds = {r: dispatch_schedule(jobs, f) for r, f in RULES.items()}
    rules = {r: check_schedule(jobs, s) for r, s in rule_scheds.items()}
    st.session_state["result"] = dict(jobs=jobs, spt=spt, spt_cmax=spt_cmax, sched=sched, cmax=cmax,
                                      runtime=runtime, gens=gens, bks=bks, rules=rules, rule_scheds=rule_scheds)

result = st.session_state.get("result")
if not result:
    st.info("Choose an instance in the sidebar and press **Run**.")
    st.stop()

jobs, spt, spt_cmax = result["jobs"], result["spt"], result["spt_cmax"]
sched, cmax, runtime, gens, bks = result["sched"], result["cmax"], result["runtime"], result["gens"], result["bks"]
rules, rule_scheds = result["rules"], result["rule_scheds"]
n, m = len(jobs), n_machines(jobs)
st.write(f"**{n} jobs, {m} machines, {sum(map(len, jobs))} operations**")

c1, c2, c3 = st.columns(3)
c1.metric("SPT makespan", spt_cmax)
c2.metric("GA makespan", cmax, f"{-100 * (spt_cmax - cmax) / spt_cmax:.1f}% vs SPT", delta_color="inverse")
if bks:
    c3.metric("Best known", bks, f"GA gap {100 * (cmax - bks) / bks:.1f}%", delta_color="off")
else:
    c3.metric("Generations", gens)

def idle_percent(sched, cmax):
    return [100 * (cmax - sum(e - s for _, _, mm, s, e in sched if mm == mach)) / cmax for mach in range(m)]


def job_stats(sched, job):
    own = [(k, mach, s, e) for j, k, mach, s, e in sched if j == job]
    finish = max(e for *_, e in own)
    work = sum(e - s for _, _, s, e in own)
    return finish, work, finish - work


def gantt(sched, title, cmax, horizon, job):
    fig, (ax, axb) = plt.subplots(1, 2, figsize=(14, 0.35 * m + 2), gridspec_kw={"width_ratios": [3, 1]})
    own = sorted((k, mach, s, e) for j, k, mach, s, e in sched if j == job)
    for j, k, mach, s, e in sched:
        if j != job:
            ax.barh(mach, e - s, left=s, color="lightgray", edgecolor="white", linewidth=0.3)
    ax.plot([(s + e) / 2 for _, _, s, e in own], [mach for _, mach, _, _ in own],
            color="tab:red", alpha=0.5, linewidth=1.2, zorder=2)
    for k, mach, s, e in own:
        ax.barh(mach, e - s, left=s, color="tab:red", edgecolor="black", linewidth=0.6, zorder=3)
        ax.text((s + e) / 2, mach, str(k + 1), ha="center", va="center", fontsize=8, color="white", zorder=4)
    ax.axvline(cmax, color="black", linestyle="--")
    ax.set_yticks(range(m), [f"M{i}" for i in range(m)])
    ax.invert_yaxis()
    ax.set_xlim(0, horizon * 1.02)
    ax.set_title(title)
    ax.set_xlabel("Time")
    idle = idle_percent(sched, cmax)
    axb.barh(range(m), idle, color="tab:blue")
    axb.axvline(np.mean(idle), color="black", linestyle="--")
    axb.set_yticks(range(m), [f"M{i}" for i in range(m)])
    axb.invert_yaxis()
    axb.set_xlim(0, 100)
    axb.set_title(f"Idle time per machine, % (mean {np.mean(idle):.0f}%)")
    axb.set_xlabel("% of makespan")
    fig.tight_layout()
    return fig


def route(sched, title, job, cols=8):
    own = sorted((k, mach, s, e) for j, k, mach, s, e in sched if j == job)
    rows = -(-len(own) // cols)
    fig, ax = plt.subplots(figsize=(14, 1.9 * rows + 0.6))
    prev_end = 0
    for i, (k, mach, s, e) in enumerate(own):
        r, c = divmod(i, cols)
        x, y = c, -1.5 * r
        ax.add_patch(plt.Rectangle((x, y), 0.7, 0.8, facecolor="tab:red", edgecolor="black", linewidth=0.6))
        ax.text(x + 0.35, y + 0.56, str(k + 1), ha="center", va="center", fontsize=13, fontweight="bold", color="white")
        ax.text(x + 0.35, y + 0.24, f"M{mach}, {e - s}", ha="center", va="center", fontsize=9, color="white")
        ax.text(x + 0.35, y - 0.13, f"{s} - {e}", ha="center", va="center", fontsize=8)
        wait = s - prev_end
        if c > 0:
            ax.annotate("", xy=(x, y + 0.4), xytext=(x - 0.3, y + 0.4), arrowprops=dict(arrowstyle="->", color="gray"))
            if wait > 0:
                ax.text(x - 0.15, y + 0.47, f"wait {wait}", ha="center", va="bottom", fontsize=7, color="tab:red")
        elif wait > 0:
            ax.text(x + 0.35, y + 0.88, (f"starts after waiting {wait}" if i == 0 else f"wait {wait}"), ha="center", va="bottom", fontsize=7, color="tab:red")
        prev_end = e
    ax.set_xlim(-0.2, cols - 0.1)
    ax.set_ylim(-1.5 * (rows - 1) - 0.4, 1.2)
    ax.axis("off")
    ax.set_title(title)
    fig.tight_layout()
    return fig

def rules_chart(rules, cmax, bks):
    names = list(rules) + ["GA"]
    values = list(rules.values()) + [cmax]
    best_rule = min(rules, key=rules.get)
    colors = ["tab:red" if nm == "GA" else "dimgray" if nm == best_rule else "lightgray" for nm in names]
    fig, ax = plt.subplots(figsize=(11, 4.2))
    bars = ax.bar(names, values, color=colors, edgecolor="black", linewidth=0.5, width=0.55)
    for bar, v in zip(bars, values):
        ax.text(bar.get_x() + bar.get_width() / 2, v, str(round(v)), ha="center", va="bottom", fontsize=10)
    low = min(values + ([bks] if bks else []))
    if bks:
        ax.axhline(bks, color="black", linestyle="--", linewidth=1.2, label=f"best known {bks}")
        ax.legend(loc="upper right")
    ax.set_ylim(0.8 * low, max(values) * 1.08)
    ax.set_ylabel("Makespan")
    ax.set_title("Makespan by method (the axis does not start at zero)")
    fig.tight_layout()
    return fig


tab_main, tab_rules = st.tabs(["GA vs SPT", "Other rules (bonus)"])

with tab_main:
    job = st.selectbox("Highlight job", range(n), format_func=lambda j: f"J{j}")
    st.caption(f"J{job} is shown in red, its operations are numbered in the order they run, "
               "and the red line follows the job from machine to machine. All other jobs are grey. "
               "The bars on the right show how long each machine stays idle.")

    horizon = max(spt_cmax, cmax)
    st.pyplot(gantt(spt, f"SPT rule: makespan {spt_cmax}", spt_cmax, horizon, job))
    st.pyplot(gantt(sched, f"Genetic algorithm: makespan {cmax} ({gens} generations, {runtime:.1f}s)", cmax, horizon, job))

    st.subheader(f"Route of J{job}: every operation as an equal-size box")
    st.caption("Each box shows the operation number, the machine and the real duration (M, duration), with start and end time below. "
               "The Gantt charts above keep the real durations as widths.")
    st.pyplot(route(spt, f"SPT rule: route of J{job}", job))
    st.pyplot(route(sched, f"Genetic algorithm: route of J{job}", job))

    rows = []
    for label, s, c in [("SPT rule", spt, spt_cmax), ("Genetic algorithm", sched, cmax)]:
        finish, work, wait = job_stats(s, job)
        rows.append({"schedule": label, "makespan": c, f"J{job} finishes at": finish, f"J{job} processing time": work,
                     f"J{job} waiting time": wait, "mean machine idle, %": round(float(np.mean(idle_percent(s, c))), 1)})
    st.table(pd.DataFrame(rows).set_index("schedule"))

    with st.expander("GA schedule as a table"):
        st.dataframe(pd.DataFrame(sorted(sched, key=lambda r: (r[2], r[3])),
                                  columns=["job", "operation", "machine", "start", "end"]))

with tab_rules:
    best_rule = min(rules, key=rules.get)
    best_val = rules[best_rule]
    b1, b2, b3 = st.columns(3)
    b1.metric(f"Best simple rule ({best_rule})", best_val)
    b2.metric("GA makespan", cmax)
    b3.metric("GA vs best simple rule", f"{100 * (best_val - cmax) / best_val:.1f}% shorter")
    st.caption("Each rule picks, among the operations that can start earliest: SPT the shortest, LPT the longest, "
               "FIFO the one whose job became ready first, MWKR the one whose job has the most work remaining. "
               "GA is the run shown in the first tab.")
    st.pyplot(rules_chart(rules, cmax, bks))
    rows = []
    for name, v in list(rules.items()) + [("GA", cmax)]:
        row = {"method": name, "makespan": v,
               "GA is shorter by, %": "n/a" if name == "GA" else f"{100 * (v - cmax) / v:.1f}"}
        if bks:
            row["gap to best known, %"] = f"{100 * (v - bks) / bks:.1f}"
        rows.append(row)
    st.table(pd.DataFrame(rows).set_index("method"))

    with st.expander("Schedule of a simple rule (same highlighted job as in the first tab)"):
        rule = st.selectbox("Rule", list(rules))
        rs = rule_scheds[rule]
        st.pyplot(gantt(rs, f"{rule} rule: makespan {rules[rule]}", rules[rule], max(rules[rule], cmax), job))
        st.pyplot(route(rs, f"{rule} rule: route of J{job}", job))
