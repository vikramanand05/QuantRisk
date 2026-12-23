"""Paired workload benchmark. Times exclude imports, book generation and risk summary."""

import argparse
import json
import os
import platform
import statistics
import sys
import threading
import time
from pathlib import Path

import numpy as np
import psutil

from quantrisk.portfolio.book import Assumptions, generate
from quantrisk.simulation.engine import simulate_portfolio_losses
from quantrisk.simulation.risk import risk


def cpu():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        ) as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    if sys.platform.startswith("linux") and Path("/proc/cpuinfo").is_file():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.partition(":")[2].strip()
    return platform.processor() or platform.machine()


def measure(n, s, engine, threads, reps):
    p = generate(Assumptions(n=n))
    simulate_portfolio_losses(p, 256, engine=engine, threads=threads)
    process = psutil.Process()
    stop = threading.Event()
    memory = [process.memory_info().rss]

    def sample():
        while not stop.wait(0.005):
            memory.append(process.memory_info().rss)

    observer = threading.Thread(target=sample, daemon=True)
    times = []
    observer.start()
    try:
        for _ in range(reps):
            start = time.perf_counter()
            l, c, _m = simulate_portfolio_losses(p, s, engine=engine, threads=threads)
            times.append(time.perf_counter() - start)
    finally:
        stop.set()
        observer.join()
    r = risk(l, c, n, p.el.sum() * 2)
    median = statistics.median(times)
    return {
        "n": n,
        "scenarios": s,
        "engine": engine,
        "threads": threads,
        "times": times,
        "seconds": median,
        "throughput": s / median,
        "rss_mib": max(memory) / 2**20,
        "mean": r["mean"],
        "se": r["mean_se"],
        "var99": r["var99"],
        "es99": r["es99"],
        "default_rate": r["default_rate"],
        "analytical": float(p.el.sum()),
        "z": (r["mean"] - p.el.sum()) / r["mean_se"],
    }


def main(reps=3, quick=False):
    if reps < 1:
        raise ValueError("At least one timed repetition is required")
    Path("artifacts").mkdir(exist_ok=True)
    config = {
        "machine": cpu(),
        "logical": os.cpu_count(),
        "physical_cores_visible": psutil.cpu_count(logical=False),
        "visible_ram_bytes": psutil.virtual_memory().total,
        "warmup_scenarios": 256,
        "os": platform.platform(),
        "python": platform.python_version(),
        "numpy": np.__version__,
        "compiler": Path("build/compiler.txt").read_text(),
        "seed": 17,
        "portfolio_seed": 42,
        "batch": 128,
        "reps": reps,
    }
    rows = []
    for n, s in [(1000, 10000)] if quick else [(1000, 10000), (10000, 10000), (10000, 100000)]:
        for engine, t in [("numpy", 1), ("cpp", 1), ("cpp", 2), ("cpp", 4), ("cpp", 8)]:
            v = measure(n, s, engine, t, reps)
            if engine == "numpy":
                ref = v
            v["speedup"] = ref["seconds"] / v["seconds"]
            v["difference_se"] = (v["mean"] - ref["mean"]) / np.hypot(v["se"], ref["se"])
            rows.append(v)
            print(
                n,
                s,
                engine,
                t,
                *[round(v[k], 4) for k in ["seconds", "speedup", "z", "difference_se"]],
                flush=True,
            )
            Path("artifacts/" + ("quick" if quick else "benchmarks") + ".json").write_text(
                json.dumps({"config": config, "rows": rows}, indent=2)
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--reps", type=int, default=3)
    main(**vars(parser.parse_args()))
