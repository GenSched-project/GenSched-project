# GenSched: Genetic Algorithm for Intelligent Job Shop Scheduling

**Optimizing Production Schedules Through Evolutionary Computation**

CSCI1210 – Artificial Intelligence · Project 23

> **Research question:** Can a genetic algorithm reduce the time needed to complete a set of jobs (the *makespan*) compared with a simple scheduling rule?

**Short answer: yes.** On 7 held-out Taillard instances the genetic algorithm (GA) beat the Shortest Processing Time (SPT) rule on every instance and in every run. It cut the makespan by **16.9%** on average and brought the gap to the best-known value down from **28.7%** to **6.5%**.

---

## Problem

In the job shop scheduling problem, each job is a fixed sequence of operations, and each operation must run on a specific machine for a given time. A machine can process only one operation at a time, and a job's operations must run in order. The goal is to minimise the **makespan**: the time at which the last job finishes.

## Dataset

[Taillard instances](https://github.com/tamy0612/JSPLIB) **ta01–ta10**. Each has 15 jobs × 15 machines, so 225 operations. All of them have proven optimal makespans, which serve as the best-known values (BKS).

| Split | Instances | Use |
|---|---|---|
| Tuning | ta01–ta03 | choosing GA parameters |
| Test (held out) | ta04–ta10 | final comparison |

The instance files are in [`data/`](data/). If they are missing, the notebook downloads them automatically.

## Methods

**Schedule checker.** Every schedule is validated before it is counted. The checker confirms that each operation appears exactly once, on the correct machine and with the correct duration, that each job's operations follow the prescribed order, and that no machine has overlapping operations.

**Baseline: SPT dispatching rule.** At each step the algorithm finds the earliest time a waiting operation can start. Among the operations that can start then, it picks the one with the shortest processing time; ties go to the lowest job ID. The result is deterministic.

**Genetic algorithm.**
- *Representation:* a sequence of job IDs in which each job appears 15 times. The *k*-th occurrence of job *j* stands for the *k*-th operation of job *j*, so every chromosome can be turned into a valid schedule.
- *Decoding:* operations are placed in sequence order, each at the earliest time that respects its job's order. An operation fills an idle gap on its machine when one is large enough.
- *Operators:* tournament selection (size 3), elitism (best 2), POX crossover, swap mutation.
- *Stopping:* a fixed wall-clock budget per instance.

**Experimental protocol.**
1. Tune the population size {30, 60, 100} and mutation rate {0.1, 0.3} on ta01–ta03, with 10 s per run.
2. Run both methods on held-out ta04–ta10. The GA gets **30 s per instance** and **5 random seeds**.

## Results

### Tuning (ta01–ta03)

| Population | Mutation rate | Mean gap to BKS |
|---|---|---|
| **100** | **0.1** | **5.84%** |
| 100 | 0.3 | 5.90% |
| 60 | 0.3 | 8.01% |
| 60 | 0.1 | 10.78% |
| 30 | 0.3 | 11.41% |
| 30 | 0.1 | 13.28% |

Selected configuration: population 100, mutation rate 0.1.

### Test instances (ta04–ta10)

| Instance | BKS | SPT | GA best | GA mean | GA std | GA worst | SPT gap | GA mean gap | GA best gap | Improvement vs SPT |
|---|---|---|---|---|---|---|---|---|---|---|
| ta04 | 1175 | 1708 | 1244 | 1263.2 | 13.0 | 1275 | 45.36% | 7.51% | 5.87% | 26.0% |
| ta05 | 1224 | 1618 | 1280 | 1290.6 | 8.9 | 1299 | 32.19% | 5.44% | 4.58% | 20.2% |
| ta06 | 1238 | 1522 | 1289 | 1306.6 | 15.0 | 1329 | 22.94% | 5.54% | 4.12% | 14.2% |
| ta07 | 1227 | 1434 | 1263 | 1289.2 | 17.4 | 1309 | 16.87% | 5.07% | 2.93% | 10.1% |
| ta08 | 1217 | 1457 | 1287 | 1296.2 | 8.9 | 1309 | 19.72% | 6.51% | 5.75% | 11.0% |
| ta09 | 1274 | 1622 | 1346 | 1374.2 | 23.9 | 1408 | 27.32% | 7.86% | 5.65% | 15.3% |
| ta10 | 1241 | 1697 | 1314 | 1334.0 | 14.1 | 1353 | 36.74% | 7.49% | 5.88% | 21.4% |
| **Average** | **1228** | **1579.7** | **1289.0** | **1307.7** | **14.4** | **1326.0** | **28.73%** | **6.49%** | **4.97%** | **16.9%** |

**Runtime:** SPT takes about 3 ms per instance. The GA uses its full 30 s budget, which is about 290–620 generations.

### Variation across random seeds

![GA makespan across 5 seeds vs SPT and best-known value](images/makespan_boxplot.png)

Each box shows the 5 GA runs for one instance. The red squares are SPT and the green stars are the best-known values. The spread between seeds is much smaller than the gap between the GA and SPT.

### Example schedule: machine idle time (ta04)

![Gantt charts of the SPT and GA schedules for ta04](images/gantt_ta04.png)

| Schedule | Makespan | Total machine idle time |
|---|---|---|
| SPT rule | 1708 | 14,671 |
| GA (best seed) | 1244 | 7,711 (**−47%**) |

The total processing work is fixed, so each machine's idle time falls by the same 464 time units as the makespan. SPT leaves long empty stretches, especially near the end of the schedule, while the GA packs operations more tightly.

## Conclusions

- The GA gives a shorter makespan than the SPT rule on **all 7 held-out instances and in all 35 runs**, about **17% shorter** on average.
- The GA comes within **5–8%** of the optimal makespan, while SPT is **17–45%** above it.
- The price is computation time: 30 s instead of milliseconds, which is still small for offline production planning.
- The results are stable across seeds, with a standard deviation of about 1% of the makespan.

**Limitations and future work:** the experiments cover only 15×15 instances and a small tuning grid, and pure-Python decoding limits how many generations fit in the budget. Local search on the critical path, longer budgets, or a learned dispatching policy (as in the starting paper) could close the remaining gap.

## How to run

```bash
pip install numpy pandas matplotlib jupyter
jupyter notebook GenSched.ipynb
```

A full run takes about 20 minutes (about 3 min tuning and 17.5 min testing). Lower `TIME_LIMIT` in the first code cell for a quick check. The GA stops on wall-clock time, so the number of generations, and therefore the exact makespans, can differ slightly between machines.

## Repository structure

```
GenSched.ipynb   notebook: loader, checker, SPT, GA, experiments, figures
data/            Taillard instances ta01–ta10
images/          figures used in this README
```

## Reference

Starting paper: *An actor-critic algorithm with policy gradients to solve the job shop scheduling problem using deep double recurrent agents.* European Journal of Operational Research, 2024.
