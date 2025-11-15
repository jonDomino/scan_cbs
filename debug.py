"""
test_cbs_workers.py

Purpose:
    Determine the maximum safe number of parallel workers
    for CBS scraping before:
        - Your PC slows down
        - CBS starts throttling or rejecting requests

This script only performs GET requests (lightweight).
It does NOT parse PBP or scrape aggressively.

Usage:
    python test_cbs_workers.py
"""

import requests
import time
import random
import concurrent.futures
from statistics import mean


# -------------------------------------------------------------
# Settings
# -------------------------------------------------------------
HEADERS = {"User-Agent": "Mozilla/5.0"}

# A known CBS page — safe to test repeatedly
TEST_URL = "https://www.cbssports.com/college-basketball/scoreboard/"


# -------------------------------------------------------------
# Single HTTP request with jitter
# -------------------------------------------------------------
def fetch_once(url):
    """
    Fetch the page once and measure elapsed time.
    Adds minor jitter to avoid detection as a bot swarm.
    Returns: elapsed_seconds
    """
    # jitter 50–200 ms
    time.sleep(0.05 + random.random() * 0.15)

    start = time.perf_counter()
    r = requests.get(url, headers=HEADERS, timeout=10)
    elapsed = time.perf_counter() - start

    # If CBS ever returns not-200, print a warning
    if r.status_code != 200:
        print(f"[WARN] Non-200 status: {r.status_code}")

    return elapsed


# -------------------------------------------------------------
# Sweep across multiple worker sizes
# -------------------------------------------------------------
def sweep_workers(url, worker_counts):
    """
    Runs the fetch test for a list of worker counts.
    Prints average, min, and max latency for each batch.

    worker_counts example: [1,2,4,6,8,12,16,24]
    """
    print(f"\n=== CBS Parallel Load Test ===")
    print(f"Testing URL: {url}\n")

    results_summary = []

    for n in worker_counts:
        print(f"\n======================================")
        print(f" Testing {n} workers ")
        print(f"======================================")

        times = []

        with concurrent.futures.ThreadPoolExecutor(max_workers=n) as executor:
            futures = [executor.submit(fetch_once, url) for _ in range(n)]

            for f in concurrent.futures.as_completed(futures):
                try:
                    t = f.result()
                    times.append(t)
                except Exception as e:
                    print(f"[ERROR worker] {e}")

        if times:
            avg_t = mean(times)
            print(f"  Completed {len(times)} requests")
            print(f"  Avg: {avg_t:.3f}s | Min: {min(times):.3f}s | Max: {max(times):.3f}s")
            results_summary.append((n, avg_t))
        else:
            print("  No results")

    print("\n\n=== Summary: Avg Latency by Worker Count ===")
    for (wc, avg_t) in results_summary:
        print(f"  {wc} workers → {avg_t:.3f}s avg")

    print("\nUse the above performance curve to pick your safe max worker count.")


# -------------------------------------------------------------
# Main
# -------------------------------------------------------------
if __name__ == "__main__":
    # Worker counts to sweep
    worker_counts = [1, 2, 4, 6, 8, 12, 16, 24]

    sweep_workers(TEST_URL, worker_counts)
