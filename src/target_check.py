"""Check an AV fleet's crash record against a human safety target.

Give it driverless miles and the number of crashes (for one severity level), plus the human benchmark rate
and how much safer the AV has to be. It returns:

  - the AV's crash rate with an exact 95% interval
  - the one-sided exact Poisson p-value for "the AV is no better than the target"
  - the 95% upper confidence bound on the AV's rate, and whether it sits below the target
  - the probability the AV's true rate is below the target (Jeffreys prior, Gamma(k + 0.5, miles))
  - if the target isn't met yet: how many more miles with no further events it would take
  - a verdict in plain words

    python3 src/target_check.py 25000000 1 --outcome serious     # 25M miles, 1 serious crash
"""

import argparse
import os
from dataclasses import dataclass, asdict

from scipy import stats

from corridor import OUT

ALPHA = 0.05


@dataclass
class Result:
    miles: float
    events: int
    target_rate: float          # per mile
    av_rate: float              # per mile
    av_rate_low: float
    av_rate_high: float         # one-sided 95% upper bound
    expected_at_target: float   # events a fleet exactly at the target would have in these miles
    p_value: float              # H0: AV rate >= target
    prob_below_target: float
    more_miles_if_no_events: float
    verdict: str


def check(miles, events, bench_rate, improvement=0.0, alpha=ALPHA):
    """bench_rate per mile. improvement=0.2 means the AV must be 20% below the benchmark."""
    if miles <= 0 or events < 0:
        raise ValueError("miles must be > 0 and events >= 0")
    target = bench_rate * (1 - improvement)
    k = int(events)
    low = 0.0 if k == 0 else stats.chi2.ppf(alpha / 2, 2 * k) / 2 / miles
    high = stats.chi2.ppf(1 - alpha, 2 * k + 2) / 2 / miles          # one-sided upper bound
    lam = target * miles
    p = stats.poisson.cdf(k, lam)                                     # P(X <= k | AV exactly at target)
    prob_below = stats.gamma.cdf(target, a=k + 0.5, scale=1 / miles)
    more = max(0.0, stats.chi2.ppf(1 - alpha, 2 * k + 2) / 2 / target - miles)

    lower_one_sided = 0.0 if k == 0 else stats.chi2.ppf(alpha, 2 * k) / 2 / miles
    if high < target:
        verdict = "meets the target at 95% confidence"
    elif lower_one_sided > target:
        verdict = "worse than the target at 95% confidence"
    elif k / miles < target:
        verdict = "trending better than the target, not proven yet"
    else:
        verdict = "no evidence it beats the target"
    return Result(miles, k, target, k / miles, low, high, lam, p, prob_below, more, verdict)


def benchmark_rates():
    """Human benchmark rates per mile for this corridor, from day 4's outputs."""
    mtp = os.path.join(OUT, "miles_to_prove.csv")
    import pandas as pd
    m = pd.read_csv(mtp)
    m = m[m["improvement"] == m["improvement"].iloc[0]]
    return {(b, o): r for b, o, r in zip(m["benchmark"], m["outcome"], m["rate_per_mile"])}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("miles", type=float)
    ap.add_argument("events", type=int)
    ap.add_argument("--outcome", choices=["serious", "any"], default="serious")
    ap.add_argument("--benchmark", default="matched + unimpaired")
    ap.add_argument("--improvement", type=float, default=0.0)
    a = ap.parse_args()
    outcome = "serious or fatal" if a.outcome == "serious" else "any crash"
    rate = benchmark_rates()[(a.benchmark, outcome)]
    r = check(a.miles, a.events, rate, a.improvement)
    for k, v in asdict(r).items():
        print(f"{k:>24}: {v}")


if __name__ == "__main__":
    main()
