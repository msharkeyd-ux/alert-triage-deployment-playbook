# Alert Tuning Deployment Playbook

How I take a new compliance client from a noisy alert queue to a tuned, defensible one in 90 days. The Harborline brief in `output/` is what this playbook produces.

## The principle

The client owns the risk decision. My job is to show them the tradeoff clearly, recommend an option, and make sure every suppressed alert can be explained to an examiner. A tuning that cuts the queue but can't be defended in an exam is a liability, not a win.

## Phase 1: Discovery (week 1)

Goal: understand how the team works today, and what "better" means to them before touching any data.

**Questions for the BSA officer or head of compliance**
1. What does your examiner or auditor ask about most when they look at alerts?
2. What is your board-approved risk appetite? Is there a written number for how much risk you will accept in exchange for a smaller queue?
3. Which typologies keep you up at night? Which ones has an examiner already flagged?
4. Which past cases were found late, and how were they found?

**Questions for the analyst team lead**
1. How many alerts does the team clear in a day, and how long does each one take?
2. Which alerts do you close in under a minute because you already know they are noise?
3. Which "known good" flows do you see every day: internal transfers, market makers, OTC desks, payroll?
4. Where do you lose the most time: gathering evidence, writing the narrative, or waiting on someone?

**Output:** a one-page discovery summary the client signs off on, listing their goals, their risk appetite, and their top three typologies.

## Phase 2: Data intake and baseline (weeks 1 to 2)

**Data checklist**
- [ ] At least two full months of alerts with final dispositions (escalated, closed, filed)
- [ ] The rule that fired each alert
- [ ] Customer attributes: account age, KYC tier
- [ ] Transaction and exposure signals the platform already produces
- [ ] The client's list of verified operational counterparties, with the date it was last reviewed

**Baseline metrics to agree on before any tuning**
- Alerts per month and analyst hours per month
- Share of alerts that end in escalation
- Escalations by typology

Agreeing on the baseline first matters. It stops the results conversation from turning into a debate about the starting numbers.

## Phase 3: Calibration (weeks 2 to 4)

1. **Split the data.** Tune on the first month. Hold the second month back and don't look at it.
2. **Build three options**, from conservative to aggressive, using the same scoring with different thresholds.
3. **Score each option** on queue size, analyst hours, and the share of real cases kept, overall and by typology.
4. **Recommend the option** with the smallest queue that meets the client's stated risk appetite.
5. **Freeze the settings, then run the holdout month.** Report what happened, including every real case that was missed.

## Phase 4: The calibration workshop (week 4)

A 60-minute session with the BSA officer, the analyst lead, and anyone who signs off on model changes.

| Minutes | Topic |
| :--- | :--- |
| 0 to 5 | Bottom line: queue size, hours saved, real cases kept |
| 5 to 20 | The three options and the tradeoff between them |
| 20 to 35 | The holdout results and every miss, with the fix for each |
| 35 to 50 | Guardrails: QA sampling, overrides, drift checks, audit trail |
| 50 to 60 | Decisions needed and the rollout plan |

I always walk through the misses before the client asks. If they find a miss on their own later, trust is gone. If I show it to them first with a fix, it becomes the most credible part of the meeting.

## Phase 5: Parallel run and cutover (days 1 to 60)

- **Days 1 to 30:** the new tiers run beside the current process. Analysts still clear everything. We compare weekly.
- **Days 31 to 60:** Tier 3 leaves the daily queue. The weekly QA sample starts. Fixes from the missed-case review go into build.
- **Go or no-go rule:** if the parallel run finds a real case in Tier 3 that the QA sample would not have caught, cutover waits until it is fixed.

## Phase 6: Day 90 review (QBR)

| Section | What the client sees |
| :--- | :--- |
| Results | Queue size, hours saved, and real cases kept versus the baseline |
| QA findings | What the weekly Tier 3 sample found |
| Drift | Month-over-month change in recall and queue mix |
| New typologies | Patterns seen across other clients that this client should test for |
| Next cycle | The next tuning change, and what it is expected to do |
| Expansion | Where the same approach would help next, such as onboarding alerts or sanctions screening |

## Red flags that stop a deployment

- The client wants a queue reduction number before agreeing on a risk appetite.
- Dispositions in the historical data are missing or unreliable.
- The verified counterparty list has not been reviewed in over a year.
- No one at the client owns the weekly QA sample.
