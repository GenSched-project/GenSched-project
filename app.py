from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from gensched import check_schedule, n_machines, parse_instance, run_ga, spt_schedule

DATA_DIR = Path(__file__).parent / "data"
BKS = {"ta01": 1231, "ta02": 1244, "ta03": 1218, "ta04": 1175, "ta05": 1224,
       "ta06": 1238, "ta07": 1227, "ta08": 1217, "ta09": 1274, "ta10": 1241}

st.set_page_config(page_title="GenSched", layout="wide")
st.title("GenSched: genetic algorithm vs SPT")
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

if not run:
    st.info("Choose an instance in the sidebar and press **Run**.")
    st.stop()

try:
    jobs = parse_instance(text)
except Exception as e:
    st.error(f"Could not read the instance: {e}")
    st.stop()

n, m = len(jobs), n_machines(jobs)
st.write(f"**{n} jobs, {m} machines, {sum(map(len, jobs))} operations**")

spt = spt_schedule(jobs)
spt_cmax = check_schedule(jobs, spt)

bar = st.progress(0.0, text="Running genetic algorithm...")
cmax, sched, runtime, gens = run_ga(
    jobs, time_limit, int(seed), pop_size=pop_size, mutation_rate=mutation,
    progress=lambda f, best: bar.progress(f, text=f"Best makespan so far: {best}"))
bar.empty()
assert check_schedule(jobs, sched) == cmax

c1, c2, c3 = st.columns(3)
c1.metric("SPT makespan", spt_cmax)
c2.metric("GA makespan", cmax, f"{-100 * (spt_cmax - cmax) / spt_cmax:.1f}% vs SPT", delta_color="inverse")
if bks:
    c3.metric("Best known", bks, f"GA gap {100 * (cmax - bks) / bks:.1f}%", delta_color="off")
else:
    c3.metric("Generations", gens)


def gantt(sched, title, horizon):
    colors = plt.cm.tab20(np.linspace(0, 1, 20))
    fig, ax = plt.subplots(figsize=(11, 0.35 * m + 1.8))
    for j, k, mach, s, e in sched:
        ax.barh(mach, e - s, left=s, color=colors[j % 20], edgecolor="black", linewidth=0.3)
    ax.axvline(max(e for *_, e in sched), color="red", linestyle="--")
    ax.set_yticks(range(m), [f"M{i}" for i in range(m)])
    ax.invert_yaxis()
    ax.set_xlim(0, horizon * 1.02)
    ax.set_title(title)
    ax.set_xlabel("Time")
    fig.tight_layout()
    return fig


horizon = max(spt_cmax, cmax)
st.pyplot(gantt(spt, f"SPT rule: makespan {spt_cmax}", horizon))
st.pyplot(gantt(sched, f"Genetic algorithm: makespan {cmax} ({gens} generations, {runtime:.1f}s)", horizon))

with st.expander("GA schedule as a table"):
    st.dataframe(pd.DataFrame(sorted(sched, key=lambda r: (r[2], r[3])),
                              columns=["job", "operation", "machine", "start", "end"]))
