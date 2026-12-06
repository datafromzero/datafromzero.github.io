"""The cost of 1,000 requests from a load-test result and a price sheet.

    uv run python scripts/cost_per_1000.py logs/load10_stats.csv --vcpu 0.5 --gib 0.25

The result is for one instance that is kept busy for the whole run. Dollars of one second of that instance, divided by the requests it answers in a
second, times 1,000; and a charge for the requests themselves.
"""

import argparse
import csv

# Assumptions, not quotes of a contract: the default prices of Cloud Run for a service with request-based billing, active time, region Iowa (us-central1),
# read from https://cloud.google.com/run/pricing on 2026-12-05. Prices change and depend on region and billing setting: read the page on the day you decide.
DOLLARS_PER_VCPU_SECOND = 0.000024
DOLLARS_PER_GIB_SECOND = 0.0000025
DOLLARS_PER_MILLION_REQUESTS = 0.40


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("stats_csv")
    parser.add_argument("--vcpu", type=float, required=True, help="vCPUs of one instance")
    parser.add_argument("--gib", type=float, required=True, help="GiB of memory of one instance")
    parser.add_argument("--instances", type=int, default=1, help="instances that shared the load in the run")
    arguments = parser.parse_args()
    with open(arguments.stats_csv) as file:
        total = next(row for row in csv.DictReader(file) if row["Name"] == "Aggregated")
    per_second = float(total["Requests/s"]) / arguments.instances
    failures = int(total["Failure Count"])
    dollars_per_second = DOLLARS_PER_VCPU_SECOND * arguments.vcpu + DOLLARS_PER_GIB_SECOND * arguments.gib
    compute = dollars_per_second / per_second * 1000
    requests = DOLLARS_PER_MILLION_REQUESTS / 1000
    print(f"{per_second:.1f} requests a second for each of {arguments.instances} instance(s), 95th percentile {total['95%']} ms, {failures} failures")
    print(f"compute  ${compute:.6f} for 1,000 requests ({arguments.vcpu} vCPU and {arguments.gib} GiB at ${dollars_per_second:.8f} a second)")
    print(f"requests ${requests:.6f} for 1,000 requests")
    print(f"total    ${compute + requests:.6f} for 1,000 requests")


if __name__ == "__main__":
    main()
