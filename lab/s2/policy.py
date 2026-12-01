"""Section 2 · autoscaling policies.  YOU EDIT THIS FILE (policy_queue).

A policy is called every DECIDE_EVERY seconds with an observation and a dict it may use
as memory. It returns the number of workers it wants (the controller clamps to [MIN, MAX]).

    Obs fields:
      t            seconds since start
      waiting      tasks in the queue, not started
      running      tasks being served right now
      ready        workers that finished cold start and take work
      starting     workers still in cold start (they cost money, serve nothing)
      cpu          mean CPU utilisation of ready workers, 0..1
      cold_s       cold start of one worker, seconds (from your Section 1 result)
      capacity     tasks/s one ready worker can serve
"""
from __future__ import annotations

import math
from dataclasses import dataclass

MIN_WORKERS, MAX_WORKERS = 1, 16
DECIDE_EVERY = 5


@dataclass
class Obs:
    t: float
    waiting: int
    running: int
    ready: int
    starting: int
    cpu: float
    cold_s: float
    capacity: float


def policy_cpu(obs: Obs, mem: dict) -> int:
    """Baseline, shaped like the Kubernetes HPA: desired = ceil(current * metric / target),
    tolerance 10 %, scale-down only after the recommendation has stayed lower for 30 s."""
    target, tol, window = 0.60, 0.10, 30
    current = obs.ready + obs.starting
    ratio = obs.cpu / target
    desired = current if abs(ratio - 1) <= tol else math.ceil(current * ratio)
    hist = mem.setdefault("recs", [])
    hist.append((obs.t, desired))
    mem["recs"] = hist = [(t, d) for t, d in hist if obs.t - t <= window]
    if desired < current:
        desired = max(d for _, d in hist)
    return desired


def policy_queue(obs: Obs, mem: dict) -> int:
    """React to backlog and estimated demand, accounting for startup and cooldown."""
    capacity = max(float(obs.capacity), 1e-9)
    current = max(MIN_WORKERS, obs.ready + obs.starting)
    previous = mem.get("previous")
    rate = 0.0
    if previous is not None:
        elapsed = max(1.0, obs.t - previous["t"])
        if obs.waiting > 0:
            # Queue growth plus a conservative service estimate gives a demand
            # estimate without relying on CPU usage or a particular trace shape.
            service = min(previous["ready"], obs.ready) * capacity
            observed = max(0.0, service + (obs.waiting - previous["waiting"]) / elapsed)
            rate = 0.5 * observed + 0.5 * previous["rate"]
        else:
            rate = 0.7 * previous["rate"]
    mem["previous"] = {"t": obs.t, "ready": obs.ready, "waiting": obs.waiting, "rate": rate}

    horizon = max(float(DECIDE_EVERY), obs.cold_s)
    desired = math.ceil((rate + obs.waiting / horizon) / capacity)
    if obs.waiting > 0:
        backlog_workers = math.ceil(obs.waiting / (capacity * horizon))
        desired = max(desired, obs.ready + backlog_workers, current)
    elif obs.starting:
        desired = max(desired, current)
    desired = max(MIN_WORKERS, min(MAX_WORKERS, desired))

    window = max(2.0 * DECIDE_EVERY, obs.cold_s)
    history = [(t, n) for t, n in mem.get("recommendations", []) if obs.t - t <= window]
    history.append((obs.t, desired))
    mem["recommendations"] = history
    if desired < current:
        desired = max(desired, max(n for _, n in history), current - 1)
    return max(MIN_WORKERS, min(MAX_WORKERS, desired))


POLICIES = {"cpu": policy_cpu, "queue": policy_queue}
