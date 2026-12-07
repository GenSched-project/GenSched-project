# GenSched: Genetic Algorithm for Intelligent Job Shop Scheduling

**Optimizing Production Schedules Through Evolutionary Computation**

CSCI1210 - Artificial Intelligence, Project 23

> **Research question:** Can a genetic algorithm reduce the time needed to complete a set of jobs (the *makespan*) compared with a simple scheduling rule?

**Short answer: yes.** On 7 held-out Taillard instances the genetic algorithm (GA) beat the Shortest Processing Time (SPT) rule on every instance and in every run (35 of 35). It reduced the makespan by **18.0%** on average and brought the mean gap to the best-known value down from **28.73%** to **5.01%**. In an additional comparison, the GA also beat the best of four simple dispatching rules on every instance.

---

## Problem

In the job shop scheduling problem, each job is a fixed sequence of operations, and each operation must run on a specific machine for a given time. A machine can process only one operation at a time, and a job's operations must run in order. The goal is to minimise the **makespan**: the time at which the last job finishes.

## Dataset

[Taillard instances](https://github.com/tamy0612/JSPLIB) **ta01-ta10**. Each has 15 jobs x 15 machines, so 225 operations. The best-known values (BKS) are the proven optimal makespans from the literature.

| Split | Instances | Use |
|---|---|---|
| Tuning | ta01-ta03 | choosing GA parameters |
| Test (held out) | ta04-ta10 | final comparison |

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
1. Tune the population size {60, 100, 150} and the mutation rate {0.1, 0.3} on ta01-ta03. Every configuration is run with 4 seeds (0-3), 10 s per run. The configuration with the lowest mean gap to the best-known value is selected.
2. Run both methods on the held-out instances ta04-ta10. The GA gets **30 s per run** and **5 random seeds** (1-5) on every instance, using the selected configuration.

## Results

### Tuning (ta01-ta03)

Mean gap to the best-known value, averaged over ta01-ta03 and over the 4 seeds.

| Population | Mutation rate | Mean gap to BKS | Std over seeds | Difference to best |
|---|---|---|---|---|
| **150** | **0.3** | **4.17%** | 0.86 | 0.00 |
| 150 | 0.1 | 4.25% | 0.42 | 0.08 |
| 100 | 0.1 | 5.44% | 1.00 | 1.27 |
| 100 | 0.3 | 5.50% | 0.60 | 1.34 |
| 60 | 0.3 | 7.59% | 0.82 | 3.42 |
| 60 | 0.1 | 8.68% | 0.94 | 4.51 |

Selected configuration: population 150, mutation rate 0.3. This is the largest population size in the grid. The difference between the two best configurations (0.08 percentage points) is smaller than the standard deviation over seeds.

### Test instances (ta04-ta10)

| Instance | BKS | SPT | GA best | GA mean | GA std | GA worst | SPT gap | GA mean gap | GA best gap | Improvement vs SPT |
|---|---|---|---|---|---|---|---|---|---|---|
| ta04 | 1175 | 1708 | 1224 | 1247.2 | 13.5 | 1259 | 45.36% | 6.14% | 4.17% | 26.98% |
| ta05 | 1224 | 1618 | 1249 | 1271.0 | 17.8 | 1293 | 32.19% | 3.84% | 2.04% | 21.45% |
| ta06 | 1238 | 1522 | 1275 | 1288.6 | 13.4 | 1311 | 22.94% | 4.09% | 2.99% | 15.34% |
| ta07 | 1227 | 1434 | 1270 | 1277.0 | 6.2 | 1285 | 16.87% | 4.07% | 3.50% | 10.95% |
| ta08 | 1217 | 1457 | 1256 | 1274.4 | 15.5 | 1295 | 19.72% | 4.72% | 3.20% | 12.53% |
| ta09 | 1274 | 1622 | 1328 | 1361.6 | 21.2 | 1385 | 27.32% | 6.88% | 4.24% | 16.05% |
| ta10 | 1241 | 1697 | 1280 | 1307.4 | 16.1 | 1321 | 36.74% | 5.35% | 3.14% | 22.96% |
| **Average** | **1228** | **1579.7** | **1268.9** | **1289.6** | **14.8** | **1307.0** | **28.73%** | **5.01%** | **3.33%** | **18.04%** |

- The GA gave a shorter makespan than SPT in 35 of 35 runs and on 7 of 7 instances.
- The mean makespan reduction is 18.0%, from 10.9% on ta07 to 27.0% on ta04.
- The standard deviation of the GA makespan across seeds ranges from 6.2 to 21.2.

**Runtime.** SPT takes 0.53 ms per instance on average. The GA uses its full 30 s budget and completes between 1,223 and 1,503 generations per run (mean 1,424).

### Variation across random seeds

![GA makespan across 5 seeds vs SPT and best-known value](images/makespan_boxplot.png)

Each box shows the 5 GA runs for one instance. The red squares are SPT and the green stars are the best-known values.

### Convergence of the GA

![Convergence of the GA](images/convergence.png)

Left: the best makespan found so far for each seed on ta04, with the SPT value and the best-known value as reference lines. Right: the mean gap to the best-known value (average over 5 seeds) for every test instance. Most of the improvement happens early in the run and then slows down.

### Example schedule: machine idle time (ta04)

![Gantt charts of the SPT and GA schedules for ta04](images/gantt_ta04.png)

| Schedule | Makespan | Total machine idle time |
|---|---|---|
| SPT rule | 1708 | 14,671 |
| GA (best seed) | 1224 | 7,411 (-49%) |

The total processing work is fixed, so each machine's idle time falls by the same 484 time units as the makespan. SPT leaves long empty stretches, especially near the end of the schedule, while the GA packs operations more tightly.

A simplified view highlights one job (J0) in red and shows the idle time of each machine as a percentage of the makespan:

![One highlighted job and idle time per machine for ta04](images/gantt_highlight_ta04.png)

| Schedule | J0 finishes at | J0 processing time | J0 waiting time | Mean machine idle time |
|---|---|---|---|---|
| SPT rule | 1160 | 807 | 353 | 57% |
| GA (best seed) | 1099 | 807 | 292 | 40% |

## Bonus

The two additions below go beyond the project requirements. They compare the GA with several dispatching rules instead of one and test the difference statistically.

### Additional dispatching rules

The same non-delay dispatching procedure as for SPT, with a different priority rule. Ties are broken by the lowest job ID.

| Rule | Picks the operation... |
|---|---|
| SPT | with the shortest processing time |
| LPT | with the longest processing time |
| FIFO | of the job that became ready earliest |
| MWKR | of the job with the most work remaining |

Makespan on the test instances:

| Instance | SPT | LPT | FIFO | MWKR | Best simple rule | GA mean | GA improvement vs best rule |
|---|---|---|---|---|---|---|---|
| ta04 | 1708 | 1800 | 1575 | 1387 | MWKR | 1247.2 | 10.08% |
| ta05 | 1618 | 1828 | 1457 | 1494 | FIFO | 1271.0 | 12.77% |
| ta06 | 1522 | 1683 | 1528 | 1369 | MWKR | 1288.6 | 5.87% |
| ta07 | 1434 | 1824 | 1497 | 1470 | SPT | 1277.0 | 10.95% |
| ta08 | 1457 | 1577 | 1496 | 1491 | SPT | 1274.4 | 12.53% |
| ta09 | 1622 | 1746 | 1642 | 1541 | MWKR | 1361.6 | 11.64% |
| ta10 | 1697 | 1778 | 1600 | 1534 | MWKR | 1307.4 | 14.77% |

Gap to the best-known value (%):

| Instance | SPT | LPT | FIFO | MWKR | GA mean |
|---|---|---|---|---|---|
| ta04 | 45.36 | 53.19 | 34.04 | 18.04 | 6.14 |
| ta05 | 32.19 | 49.35 | 19.04 | 22.06 | 3.84 |
| ta06 | 22.94 | 35.95 | 23.42 | 10.58 | 4.09 |
| ta07 | 16.87 | 48.66 | 22.00 | 19.80 | 4.07 |
| ta08 | 19.72 | 29.58 | 22.93 | 22.51 | 4.72 |
| ta09 | 27.32 | 37.05 | 28.89 | 20.96 | 6.88 |
| ta10 | 36.74 | 43.27 | 28.93 | 23.61 | 5.35 |
| **Average** | **28.73** | **42.43** | **25.61** | **19.65** | **5.01** |

The best simple rule per instance was MWKR on 4 instances, SPT on 2 and FIFO on 1. Its average gap to the best-known value is 18.40%, compared with 5.01% for the GA. The GA improves on the best simple rule by 11.2% on average.

![Dispatching rules vs genetic algorithm on the held-out instances](images/bonus_rules_vs_ga.png)

### Wilcoxon signed-rank test

One-sided test (alternative: the GA makespan is smaller), run on the 7 held-out instances using the GA mean over seeds, because runs on the same instance are not independent. With 7 instances the smallest possible p-value is 1/2^7 = 0.0078.

| Comparison | Instances | GA better on | Mean makespan reduction | W statistic | p-value (one-sided) |
|---|---|---|---|---|---|
| GA vs SPT | 7 | 7 | 290.1 | 28.0 | 0.0078 |
| GA vs best simple rule (per instance) | 7 | 7 | 164.5 | 28.0 | 0.0078 |

## Conclusions

- The GA gives a shorter makespan than the SPT rule on **all 7 held-out instances and in all 35 runs**, 18.0% shorter on average.
- The mean gap to the best-known value is **5.01%** for the GA (3.33% for the best seed), compared with **28.73%** for SPT.
- The spread between seeds (standard deviation 6.2 to 21.2) is much smaller than the gap between the GA and SPT.
- The GA also beats the best of the four simple dispatching rules on every instance (Wilcoxon p = 0.0078).
- The cost is computation time: 30 s per run instead of about half a millisecond, which is still small for offline production planning.
- Total machine idle time on ta04 drops from 14,671 (SPT) to 7,411 (GA).

**Limitations and future work:** the experiments cover only 15 x 15 instances and a small tuning grid, and the selected population size is the largest one in the grid. Pure-Python decoding limits how many generations fit in the budget. The GA stops on wall-clock time, so results depend on the CPU. Local search on the critical path, longer budgets, or a learned dispatching policy (as in the starting paper) could close the remaining gap.

## How to run

```bash
pip install numpy pandas matplotlib scipy jupyter
jupyter notebook GenSched.ipynb
```

A full run takes about 30 minutes by the time budgets in the notebook: 6 configurations x 4 seeds x 3 instances x 10 s (12 minutes) for tuning, and 7 instances x 5 seeds x 30 s (17.5 minutes) for testing. The paths `DATA_DIR` and `OUT_DIR` are set in the first code cell. Lower `TUNE_TIME` and `TIME_LIMIT` there for a quick check. Because the GA stops on wall-clock time, the number of generations, and therefore the exact makespans, can differ between machines.

## Output files

The notebook saves every table and figure to `OUT_DIR`:

| File | Content |
|---|---|
| `tuning_all_runs.csv`, `tuning_results.csv` | tuning runs and the summary table |
| `all_runs.csv`, `results_table.csv` | all 35 test runs and the results table |
| `idle_time_ta04.csv` | idle time per machine for ta04 |
| `bonus_dispatching_rules.csv`, `bonus_gap_to_best_known.csv`, `bonus_wilcoxon.csv` | bonus tables |
| `makespan_boxplot.png`, `convergence.png`, `gantt_ta04.png`, `gantt_highlight_ta04.png`, `bonus_rules_vs_ga.png` | figures |

## Repository structure

```
GenSched.ipynb   notebook: loader, checker, SPT, GA, tuning, experiments, figures, bonus
data/            Taillard instances ta01-ta10
outputs/         tables (CSV) and figures saved by the notebook
images/          figures used in this README
```

## Reference

Starting paper: *An actor-critic algorithm with policy gradients to solve the job shop scheduling problem using deep double recurrent agents.* European Journal of Operational Research, 2024.
