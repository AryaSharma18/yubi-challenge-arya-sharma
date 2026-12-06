"""CLI: python -m bondengine.cli demo | price <termsheet> <settle> <yield>"""
import sys, time, os
from datetime import date
import numpy as np
from . import termsheet, pricing, schedule, batch, demand

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(HERE, "..", "..", "data", "sample_termsheet.json")

def run_price(path, settle, y):
    ts = termsheet.load(path); s = date.fromisoformat(settle); y = float(y)
    px = pricing.price_from_yield(ts, s, y)
    r = pricing.risk(ts, s, y)
    back = pricing.yield_from_price(ts, s, float(px["clean"]))
    print(f"clean={px['clean']} dirty={px['dirty']} accrued={px['accrued']}")
    print(f"mod_dur={r['modified']:.6f} convexity={r['convexity']:.6f} dv01={r['dv01']:.6f}")
    print(f"yield round-trip: {y:.8f} -> {back:.8f}")

def run_demo():
    ts = termsheet.load(SAMPLE); settle = date(2026, 12, 7)
    print("== Schedule (unadjusted -> payment date) ==")
    for u, a in schedule.payment_schedule(ts)[:4]:
        print(f"  {u} -> {a}")
    print("  ...")
    print("== Price @ 7.5% yield ==")
    run_price(SAMPLE, settle.isoformat(), "0.075")
    print("== Elasticity (sample data) ==")
    rng = np.random.default_rng(42)
    p = np.linspace(95, 105, 40); qty = 1e6 * (p / 100) ** -2.5 * np.exp(rng.normal(0, 0.05, 40))
    print(" ", demand.elasticity(p, qty))
    print("== Batch throughput ==")
    N = 1_000_000
    cr = rng.uniform(0.02, 0.1, N); y = rng.uniform(0.02, 0.12, N)
    n = rng.integers(2, 41, N); w = rng.uniform(0.05, 1.0, N)
    t0 = time.perf_counter(); batch.dirty_batch(cr, n, w, 2, y); dt = time.perf_counter() - t0
    print(f"  {N:,} bonds in {dt:.2f}s = {N/dt:,.0f} bonds/s")

if __name__ == "__main__":
    a = sys.argv[1:]
    try:
        if a and a[0] == "demo": run_demo()
        elif a and a[0] == "price" and len(a) == 4: run_price(*a[1:])
        else: print(__doc__); sys.exit(2)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr); sys.exit(1)
