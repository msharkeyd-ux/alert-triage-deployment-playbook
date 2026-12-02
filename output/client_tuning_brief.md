# Harborline Exchange: Alert Tuning Brief

Prepared for the Harborline compliance team (fictional client, synthetic data).

## 1. Bottom line

- Your team reviewed **1,200 alerts in November** under the current rules, at roughly **400 analyst hours**.
- With the recommended settings, the queue your analysts work drops to **628 alerts (47.7% smaller)** and about **246 analyst hours**, including quality-assurance sampling.
- That queue still holds **94.2% of the real cases (98 of 104)**. The 6 we missed are listed in section 5, with the fix for each.

**Decision needed:** approve option B for a 30-day parallel run (section 7).

## 2. Where you started

Your current rules fire on single thresholds: any counterparty exposure above 0%, large deposits, large withdrawals, and high velocity. Every alert lands in one queue and gets the same 20-minute review. About 8.7% of alerts are real cases, so analysts spend most of the day clearing routine activity: market-maker settlements, wallet rebalances, active traders, and customers moving their own funds.

## 3. The three options (tuned on October data)

All three use the same scoring. They differ in how high an alert must score to reach an analyst, and in how much indirect exposure overrides a verified operational flow.

| Option | Alerts to review | Queue reduction | Real cases kept | Real cases missed | Analyst hours |
| :--- | ---: | ---: | ---: | ---: | ---: |
| A. Conservative | 750 | 37.5% | 97.4% | 3 | 284 |
| B. Balanced (recommended) | 645 | 46.2% | 95.7% | 5 | 250 |
| C. Aggressive | 317 | 73.6% | 88.7% | 13 | 136 |

**Why B. Balanced:** It is the option with the smallest analyst queue that still met the agreed floor of 95.0% recall in October.

## 4. How it held up on November (data it never saw)

Settings were frozen after October, then run on November.

| Measure | Result |
| :--- | ---: |
| Alerts received | 1,200 |
| Tier 1: Escalate (senior investigator, 4-hour target) | 76 |
| Tier 2: Analyst review (standard queue) | 552 |
| Tier 3: Suppressed and logged (5.0% weekly QA sample) | 572 |
| Real cases kept in the queue | 94.2% |
| Share of Tier 1 that were real cases | 57.9% |

Recall moved -1.4 points from October to November. That is inside normal month-to-month variation. It also left November just under the 95.0% floor. That is not a reason to loosen the settings yet, but it is the first thing to check in the parallel run, and the fixes in section 5 target exactly those cases.

**Real cases kept, by typology:**

| Typology | Kept | Rate |
| :--- | ---: | ---: |
| Sanctions exposure | 18 of 19 | 94.7% |
| Mixer or bridge obfuscation | 14 of 14 | 100.0% |
| Rapid pass-through | 22 of 22 | 100.0% |
| Account takeover drain | 16 of 20 | 80.0% |
| Scam victim outflow | 14 of 15 | 93.3% |
| Layering disguised as OTC settlement | 14 of 14 | 100.0% |

## 5. What we missed, and what we do about it

No tuning catches everything. These are the real cases that landed in Tier 3 in November.

| Typology | Missed | Why, and the fix |
| :--- | ---: | :--- |
| Account takeover drain | 4 | An established account with clean exposure scores low. Add login-geography and withdrawal-address-age signals from the client's device data. |
| Sanctions exposure | 1 | The link to the sanctioned cluster sat several hops out with no direct exposure. Weight indirect exposure to sanctions-category clusters higher than other risk categories. |
| Scam victim outflow | 1 | The customer is the victim, so the account looks clean. Add a victim-protection rule for repeat sends to a new address, routed to customer outreach, not investigations. |

The full list is in `output/missed_cases.csv`, with the score and reasons for each alert.

## 6. Guardrails

- **Nothing is deleted.** Tier 3 alerts are logged and searchable for audit and exam requests.
- **Weekly QA sample.** 5.0% of Tier 3 is reviewed by an analyst every week. Any real case found there triggers a tuning review.
- **Risk overrides.** A verified operational flow is still escalated if it has direct exposure, a mixer or bridge hop, or indirect exposure at or above 8%.
- **Every decision is explained.** Each alert carries the signals that scored it, so an examiner can see why it was routed where it was.
- **Monthly drift check.** Recall and queue size are compared month over month. A drop of 3 points or more triggers a recalibration.

## 7. Rollout

| Phase | Timing | What happens | Owner |
| :--- | :--- | :--- | :--- |
| Parallel run | Days 1 to 30 | New tiers run beside the current queue. Analysts still clear everything. We compare results weekly. | Harborline compliance, with us |
| Cutover | Days 31 to 60 | Tier 3 leaves the daily queue. QA sampling starts. Fixes from section 5 go into build. | Harborline compliance |
| First review | Day 90 | Results review with the BSA officer: recall, queue size, QA findings, next tuning cycle. | Both teams |

## 8. Decisions we need from you

1. Approve option B for the 30-day parallel run.
2. Confirm the 95.0% recall floor is the right risk appetite for your board and examiners.
3. Confirm the verified OTC and market-maker lists are current. Suppression of operational flows depends on them.
4. Name an owner for the weekly QA sample.

---
*Assumptions: 20 minutes per legacy alert, 45 per Tier 1, 20 per Tier 2, 10 per QA sample. All data is synthetic and the client is fictional.*
