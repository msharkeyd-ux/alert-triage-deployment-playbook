# Alert Triage Deployment Playbook

A worked example of how I'd take a crypto compliance client from a noisy alert queue to a tuned, defensible one: the analysis, the recommendation, the client brief, and the 90-day rollout.

**Start here:** [the client brief](output/client_tuning_brief.md). It is the deliverable. The code exists to prove its numbers are real.

## The client story

**The client:** Harborline Exchange, a fictional mid-size US crypto exchange.

**The problem:** their rules fire on single thresholds (any exposure above 0%, large withdrawals, high velocity). Every alert gets the same 20-minute review. Fewer than 1 in 10 alerts is a real case, so analysts spend most of the day clearing market-maker settlements, wallet rebalances, and customers moving their own money.

**What I did:**
1. Scored every alert on observable signals, with a plain-English reason for every point.
2. Built three tuning options, from conservative to aggressive, on October data only.
3. Recommended the option with the smallest queue that met the client's agreed floor of 95% of real cases kept.
4. Froze the settings and ran November, which the model had never seen.
5. Reported every real case it missed, with the fix for each.

## Results

**Three options, tuned on October:**

| Option | Alerts to review | Queue reduction | Real cases kept |
| :--- | ---: | ---: | ---: |
| A. Conservative | 750 | 37.5% | 97.4% |
| **B. Balanced (recommended)** | **645** | **46.2%** | **95.7%** |
| C. Aggressive | 317 | 73.6% | 88.7% |

**Option B on November (holdout):**
- Analyst hours fall from about 400 to about 246, a 38% cut, including weekly QA sampling.
- 94.2% of real cases stay in the queue (98 of 104).
- 6 real cases were missed, mostly account takeovers on established accounts. The brief explains each one and the fix.

Recall landed just under the 95% floor on the holdout month. The brief says so up front instead of hiding it, and makes it the first check in the parallel run. That is the honest result, and it is the conversation a client actually needs to have.

## What's in the repo

| File | What it is |
| :--- | :--- |
| [`output/client_tuning_brief.md`](output/client_tuning_brief.md) | The client deliverable: bottom line, options, holdout results, misses, guardrails, rollout, decisions needed |
| [`docs/deployment_playbook.md`](docs/deployment_playbook.md) | The 90-day playbook: discovery questions, data checklist, calibration workshop agenda, parallel run, Day 90 review |
| `output/option_comparison_october.csv` | The three options side by side |
| `output/triage_queue_november.csv` | Every November alert with its tier, score, and reasons |
| `output/missed_cases.csv` | Every real case the recommended option missed |
| `make_sample_alerts.py` | Generates the synthetic alert data |
| `triage_engine.py` | Scores, compares options, runs the holdout, writes the brief |

## How the evaluation stays honest

- **Real cases and false positives overlap on every signal.** No single number separates them, so no rule can score a perfect result.
- **Hard cases are built in on purpose:** account takeovers on old, clean accounts; scam victims whose own accounts look normal; layering dressed up as a verified OTC settlement.
- **Tuned on one month, reported on another.** The November results come from settings frozen after October.
- **The scorer never sees the answer.** The `scenario` and `ground_truth` columns are only used to measure results afterwards.

## Limits

- All data is synthetic. Real signal distributions will differ, which is why the playbook starts with a parallel run instead of a cutover.
- The scoring is a transparent weighted rule set, not machine learning. That is deliberate: every point an alert gets can be explained to an examiner.
- The analyst-time figures are assumptions (20 minutes per legacy alert, 45 per Tier 1, 20 per Tier 2) and would be confirmed with the client's operations lead.

## Run it

Python 3, no packages needed.

```bash
python3 make_sample_alerts.py
python3 triage_engine.py
```

## About

Built by Michael Sharkey, fraud investigator and CFE. [LinkedIn](https://www.linkedin.com/in/michaelsharkey-)

Built on personal time. The client is fictional, all data is synthetic, and nothing here comes from or reflects any employer's data, methods, or views.
