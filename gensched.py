"""Core job-shop scheduling code: parsing, SPT rule, genetic algorithm, schedule checker."""
import random
import time

# A job is a list of (machine, duration) pairs; a schedule is a list of
# (job, op_index, machine, start, end) tuples.


def parse_instance(text):
    """Parse Taillard/JSPLIB text: first line 'n m', then n lines of 'machine duration' pairs."""
    lines = [l for l in text.splitlines() if l.strip() and not l.startswith("#")]
    n, m = map(int, lines[0].split()[:2])
    if len(lines) - 1 < n:
        raise ValueError(f"expected {n} job lines, found {len(lines) - 1}")
    jobs = []
    for i, line in enumerate(lines[1:n + 1]):
        v = list(map(int, line.split()))
        if len(v) != 2 * m:
            raise ValueError(f"job {i}: expected {2 * m} numbers, found {len(v)}")
        jobs.append([(v[2 * k], v[2 * k + 1]) for k in range(m)])
    validate(jobs)
    return jobs


def validate(jobs):
    if not jobs or any(not job for job in jobs):
        raise ValueError("instance must contain at least one job with at least one operation")
    for j, job in enumerate(jobs):
        for k, (mach, p) in enumerate(job):
            if mach < 0 or p <= 0:
                raise ValueError(f"job {j} op {k}: machine must be >= 0 and duration > 0")


def n_machines(jobs):
    return max(mach for job in jobs for mach, _ in job) + 1


def check_schedule(jobs, schedule):
    total = sum(len(job) for job in jobs)
    assert len(schedule) == total, "wrong number of operations"
    ops = {(j, k): (mach, s, e) for j, k, mach, s, e in schedule}
    assert len(ops) == total, "an operation is scheduled twice"
    for j, job in enumerate(jobs):
        for k in range(len(job)):
            mach, s, e = ops[(j, k)]
            assert (mach, e - s) == job[k], f"job {j} op {k}: wrong machine or duration"
            assert s >= 0
            if k > 0:
                assert s >= ops[(j, k - 1)][2], f"job {j} op {k}: starts before previous op ends"
    for mach in range(n_machines(jobs)):
        busy = sorted((s, e) for _, _, mm, s, e in schedule if mm == mach)
        for (s1, e1), (s2, e2) in zip(busy, busy[1:]):
            assert s2 >= e1, f"machine {mach}: overlapping operations"
    return max(e for *_, e in schedule)


def spt_schedule(jobs):
    n, m = len(jobs), n_machines(jobs)
    total = sum(len(job) for job in jobs)
    next_op, job_ready, mach_ready = [0] * n, [0] * n, [0] * m
    schedule = []
    while len(schedule) < total:
        starts = {j: max(job_ready[j], mach_ready[jobs[j][next_op[j]][0]])
                  for j in range(n) if next_op[j] < len(jobs[j])}
        t = min(starts.values())
        j = min((j for j, s in starts.items() if s == t), key=lambda j: (jobs[j][next_op[j]][1], j))
        mach, p = jobs[j][next_op[j]]
        schedule.append((j, next_op[j], mach, t, t + p))
        job_ready[j] = mach_ready[mach] = t + p
        next_op[j] += 1
    return schedule


RULES = {
    "SPT": lambda jobs, j, next_op, job_ready: (jobs[j][next_op[j]][1], j),
    "LPT": lambda jobs, j, next_op, job_ready: (-jobs[j][next_op[j]][1], j),
    "FIFO": lambda jobs, j, next_op, job_ready: (job_ready[j], j),
    "MWKR": lambda jobs, j, next_op, job_ready: (-sum(p for _, p in jobs[j][next_op[j]:]), j),
}


def dispatch_schedule(jobs, rule):
    n, m = len(jobs), n_machines(jobs)
    total = sum(len(job) for job in jobs)
    next_op, job_ready, mach_ready = [0] * n, [0] * n, [0] * m
    schedule = []
    while len(schedule) < total:
        starts = {j: max(job_ready[j], mach_ready[jobs[j][next_op[j]][0]])
                  for j in range(n) if next_op[j] < len(jobs[j])}
        t = min(starts.values())
        j = min((j for j, s in starts.items() if s == t), key=lambda j: rule(jobs, j, next_op, job_ready))
        mach, p = jobs[j][next_op[j]]
        schedule.append((j, next_op[j], mach, t, t + p))
        job_ready[j] = mach_ready[mach] = t + p
        next_op[j] += 1
    return schedule


def decode(jobs, seq):
    n, m = len(jobs), n_machines(jobs)
    next_op, job_ready = [0] * n, [0] * n
    mach_busy = [[] for _ in range(m)]
    schedule = []
    for j in seq:
        k = next_op[j]
        mach, p = jobs[j][k]
        busy = mach_busy[mach]
        prev_end = 0
        for i, (s, e) in enumerate(busy):       # first idle gap that is large enough
            start = max(job_ready[j], prev_end)
            if start + p <= s:
                busy.insert(i, (start, start + p))
                break
            prev_end = e
        else:
            start = max(job_ready[j], prev_end)
            busy.append((start, start + p))
        schedule.append((j, k, mach, start, start + p))
        job_ready[j] = start + p
        next_op[j] += 1
    return max(job_ready), schedule


def run_ga(jobs, time_limit, seed=0, pop_size=50, mutation_rate=0.2, tournament=3, elite=2,
           progress=None):
    """Returns (makespan, schedule, runtime_s, generations). `progress(frac, best)` is optional."""
    rng = random.Random(seed)
    n = len(jobs)
    pop_size = max(pop_size, tournament, elite + 1)
    t0 = time.perf_counter()
    genes = [j for j in range(n) for _ in jobs[j]]
    pop = [rng.sample(genes, len(genes)) for _ in range(pop_size)]
    fit = [decode(jobs, s)[0] for s in pop]
    generations = 0
    while time.perf_counter() - t0 < time_limit:
        order = sorted(range(pop_size), key=fit.__getitem__)
        new_pop, new_fit = [pop[i] for i in order[:elite]], [fit[i] for i in order[:elite]]
        while len(new_pop) < pop_size:
            p1 = pop[min(rng.sample(range(pop_size), tournament), key=fit.__getitem__)]
            p2 = pop[min(rng.sample(range(pop_size), tournament), key=fit.__getitem__)]
            keep = set(rng.sample(range(n), n // 2))                  # POX crossover
            fill = iter([g for g in p2 if g not in keep])
            child = [g if g in keep else next(fill) for g in p1]
            if len(child) > 1 and rng.random() < mutation_rate:       # swap mutation
                a, b = rng.sample(range(len(child)), 2)
                child[a], child[b] = child[b], child[a]
            new_pop.append(child)
            new_fit.append(decode(jobs, child)[0])
        pop, fit = new_pop, new_fit
        generations += 1
        if progress:
            progress(min((time.perf_counter() - t0) / time_limit, 1.0), min(fit))
    best = min(range(pop_size), key=fit.__getitem__)
    makespan, schedule = decode(jobs, pop[best])
    return makespan, schedule, time.perf_counter() - t0, generations
