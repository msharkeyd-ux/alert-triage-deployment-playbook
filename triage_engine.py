"""
Alert triage and calibration engine for the Harborline Exchange deployment (fictional client).

What it does:
  1. Scores every alert on observable signals and records a plain-English reason for each point.
  2. Suppresses verified operational flows, unless a risk override fires.
  3. Compares three tuning options on the OCTOBER window only.
  4. Picks the option that meets the client's stated risk appetite with the smallest queue.
  5. Reports that option on the NOVEMBER holdout window, including every real case it missed.
  6. Writes the client brief and the supporting files to output/.

The engine never reads the `scenario` or `ground_truth` columns when scoring.
Those columns are used only to measure results afterwards.
"""

import csv
from collections import Counter, defaultdict
from pathlib import Path

TUNING_MONTH = "2026-10"
HOLDOUT_MONTH = "2026-11"

# Client risk appetite, agreed in the calibration workshop (see docs/deployment_playbook.md).
MIN_RECALL = 0.95

# Analyst time assumptions, in minutes. Confirm these with the client's ops lead.
MIN_PER_LEGACY_ALERT = 20
MIN_PER_TIER1 = 45
MIN_PER_TIER2 = 20
MIN_PER_QA_SAMPLE = 10
QA_SAMPLE_RATE = 0.05

TIER1_THRESHOLD = 60

OPTIONS = {
    "A. Conservative": {"tier2_threshold": 10, "benign_override_indirect_pct": 8},
    "B. Balanced": {"tier2_threshold": 15, "benign_override_indirect_pct": 8},
    "C. Aggressive": {"tier2_threshold": 25, "benign_override_indirect_pct": 15},
}

TIER1 = "Tier 1: Escalate"
TIER2 = "Tier 2: Analyst review"
TIER3 = "Tier 3: Suppressed and logged"

SCENARIO_LABELS = {
    "sanctions_exposure": "Sanctions exposure",
    "mixer_obfuscation": "Mixer or bridge obfuscation",
    "rapid_pass_through": "Rapid pass-through",
    "ato_drain": "Account takeover drain",
    "scam_victim_outflow": "Scam victim outflow",
    "disguised_layering": "Layering disguised as OTC settlement",
}

REMEDIATION = {
    "disguised_layering": (
        "Suppression for 'Verified OTC desk settlement' hid it. Only suppress OTC flows "
        "that rest longer than 12 hours, and re-verify the OTC counterparty list quarterly."
    ),
    "ato_drain": (
        "An established account with clean exposure scores low. Add login-geography and "
        "withdrawal-address-age signals from the client's device data."
    ),
    "scam_victim_outflow": (
        "The customer is the victim, so the account looks clean. Add a victim-protection "
        "rule for repeat sends to a new address, routed to customer outreach, not investigations."
    ),
    "rapid_pass_through": "Raise the weight on pass-through time under 4 hours for new accounts.",
    "mixer_obfuscation": "Request direct mixer and bridge attribution from the data provider.",
    "sanctions_exposure": (
        "The link to the sanctioned cluster sat several hops out with no direct exposure. "
        "Weight indirect exposure to sanctions-category clusters higher than other risk categories."
    ),
}


def num(row, key):
    return float(row[key])


def score_alert(row, option):
    """Return (score, tier, reasons) for one alert under one tuning option."""
    direct = num(row, "direct_exposure_pct")
    indirect = num(row, "indirect_exposure_pct")
    mixer = int(row["mixer_or_bridge_hop"])
    pass_through = num(row, "pass_through_minutes")
    new_device = int(row["new_device_24h"])
    first_dest = int(row["first_time_destination"])
    age = num(row, "account_age_days")
    amount = num(row, "amount_usd")
    velocity = num(row, "txns_24h")
    benign = row["benign_context"]

    # Step 1: verified operational flows are suppressed unless a risk override fires.
    if benign != "None":
        override = direct > 0 or mixer or indirect >= option["benign_override_indirect_pct"]
        if not override:
            return 0, TIER3, f"Verified operational flow ({benign}), no risk override"

    score = 0
    reasons = []

    def add(points, reason):
        nonlocal score
        score += points
        reasons.append(f"{reason} (+{points})")

    if direct >= 5:
        add(50, f"Direct exposure to high-risk entity {direct:.1f}%")
    elif direct >= 0.5:
        add(30, f"Direct exposure to high-risk entity {direct:.1f}%")
    elif direct > 0:
        add(10, f"Trace direct exposure {direct:.1f}%")

    if mixer:
        add(35, "Mixer or bridge hop in path")

    if indirect >= 25:
        add(25, f"Indirect exposure {indirect:.0f}%")
    elif indirect >= 12:
        add(15, f"Indirect exposure {indirect:.0f}%")
    elif indirect >= 6:
        add(6, f"Indirect exposure {indirect:.0f}%")

    if pass_through <= 60:
        add(25, f"Funds passed through in {pass_through:.0f} min")
    elif pass_through <= 240:
        add(15, f"Funds passed through in {pass_through:.0f} min")
    elif pass_through <= 720:
        add(5, f"Funds passed through in {pass_through / 60:.1f} h")

    if new_device and first_dest:
        add(30, "New device and first-time destination")
        if amount >= 25_000:
            add(10, "Large withdrawal after new device")
    elif new_device and amount >= 25_000:
        add(12, "Large withdrawal within 24h of new device login")
    elif first_dest and amount >= 50_000:
        add(12, "Large withdrawal to first-time address")

    if age >= 180 and first_dest and velocity >= 2 and indirect >= 3:
        add(25, "Repeat sends from established account to new address near risky clusters")

    if age <= 30:
        add(8, f"New account ({age:.0f} days)")
    if amount >= 150_000:
        add(8, f"Large value (${amount:,.0f})")
    if velocity >= 20:
        add(5, f"High velocity ({velocity:.0f} txns in 24h)")

    if score >= TIER1_THRESHOLD:
        tier = TIER1
    elif score >= option["tier2_threshold"]:
        tier = TIER2
    else:
        tier = TIER3

    return score, tier, "; ".join(reasons) if reasons else "No risk signals above threshold"


def triage(rows, option):
    out = []
    for r in rows:
        score, tier, reasons = score_alert(r, option)
        out.append({**r, "risk_score": score, "triage_tier": tier, "rationale": reasons})
    return out


def evaluate(triaged):
    total = len(triaged)
    real = [r for r in triaged if r["ground_truth"] == "ESCALATE"]
    t1 = [r for r in triaged if r["triage_tier"] == TIER1]
    t2 = [r for r in triaged if r["triage_tier"] == TIER2]
    t3 = [r for r in triaged if r["triage_tier"] == TIER3]
    active = t1 + t2
    caught = [r for r in active if r["ground_truth"] == "ESCALATE"]
    missed = [r for r in t3 if r["ground_truth"] == "ESCALATE"]

    baseline_hours = total * MIN_PER_LEGACY_ALERT / 60
    new_hours = (
        len(t1) * MIN_PER_TIER1
        + len(t2) * MIN_PER_TIER2
        + len(t3) * QA_SAMPLE_RATE * MIN_PER_QA_SAMPLE
    ) / 60

    return {
        "total": total,
        "real": len(real),
        "t1": len(t1),
        "t2": len(t2),
        "t3": len(t3),
        "active": len(active),
        "queue_reduction": 1 - len(active) / total,
        "recall": len(caught) / len(real) if real else 0.0,
        "t1_precision": sum(r["ground_truth"] == "ESCALATE" for r in t1) / len(t1) if t1 else 0.0,
        "baseline_hours": baseline_hours,
        "new_hours": new_hours,
        "missed": missed,
    }


def pct(x):
    return f"{x * 100:.1f}%"


def write_csv(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def recall_by_scenario(triaged):
    totals, caught = Counter(), Counter()
    for r in triaged:
        if r["ground_truth"] != "ESCALATE":
            continue
        totals[r["scenario"]] += 1
        if r["triage_tier"] != TIER3:
            caught[r["scenario"]] += 1
    return [(s, caught[s], totals[s]) for s in SCENARIO_LABELS if totals[s]]


def build_brief(results, chosen_name, chosen, holdout, holdout_rows, sweep_ok):
    h = holdout
    tune = results[chosen_name]
    by_scn = recall_by_scenario(holdout_rows)
    misses_by_scn = defaultdict(list)
    for r in h["missed"]:
        misses_by_scn[r["scenario"]].append(r)

    option_rows = "\n".join(
        f"| {name}{' (recommended)' if name == chosen_name else ''} | "
        f"{m['active']:,} | {pct(m['queue_reduction'])} | {pct(m['recall'])} | "
        f"{m['real'] - round(m['recall'] * m['real'])} | {m['new_hours']:.0f} |"
        for name, m in results.items()
    )

    scenario_rows = "\n".join(
        f"| {SCENARIO_LABELS[s]} | {c} of {t} | {pct(c / t)} |" for s, c, t in by_scn
    )

    miss_rows = "\n".join(
        f"| {SCENARIO_LABELS[s]} | {len(rs)} | {REMEDIATION[s]} |"
        for s, rs in sorted(misses_by_scn.items(), key=lambda kv: -len(kv[1]))
    ) or "| None | 0 | No real cases were suppressed. |"

    if sweep_ok:
        why = (
            f"It is the option with the smallest analyst queue that still met the agreed "
            f"floor of {pct(MIN_RECALL)} recall in October."
        )
    else:
        why = (
            f"No option met the agreed {pct(MIN_RECALL)} recall floor in October, so this is "
            f"the highest-recall option. The floor needs to be revisited with the client."
        )

    drift = h["recall"] - tune["recall"]
    drift_line = (
        f"Recall moved {drift * 100:+.1f} points from October to November. "
        + (
            "That is inside normal month-to-month variation."
            if abs(drift) < 0.03
            else "That is large enough to review before go-live."
        )
    )
    if h["recall"] < MIN_RECALL:
        drift_line += (
            f" It also left November just under the {pct(MIN_RECALL)} floor. That is not a reason "
            f"to loosen the settings yet, but it is the first thing to check in the parallel run, "
            f"and the fixes in section 5 target exactly those cases."
        )

    return f"""# Harborline Exchange: Alert Tuning Brief

Prepared for the Harborline compliance team (fictional client, synthetic data).

## 1. Bottom line

- Your team reviewed **{h['total']:,} alerts in November** under the current rules, at roughly **{h['baseline_hours']:.0f} analyst hours**.
- With the recommended settings, the queue your analysts work drops to **{h['active']:,} alerts ({pct(h['queue_reduction'])} smaller)** and about **{h['new_hours']:.0f} analyst hours**, including quality-assurance sampling.
- That queue still holds **{pct(h['recall'])} of the real cases ({h['real'] - len(h['missed'])} of {h['real']})**. The {len(h['missed'])} we missed are listed in section 5, with the fix for each.

**Decision needed:** approve option {chosen_name.split('.')[0]} for a 30-day parallel run (section 7).

## 2. Where you started

Your current rules fire on single thresholds: any counterparty exposure above 0%, large deposits, large withdrawals, and high velocity. Every alert lands in one queue and gets the same {MIN_PER_LEGACY_ALERT}-minute review. About {pct(h['real'] / h['total'])} of alerts are real cases, so analysts spend most of the day clearing routine activity: market-maker settlements, wallet rebalances, active traders, and customers moving their own funds.

## 3. The three options (tuned on October data)

All three use the same scoring. They differ in how high an alert must score to reach an analyst, and in how much indirect exposure overrides a verified operational flow.

| Option | Alerts to review | Queue reduction | Real cases kept | Real cases missed | Analyst hours |
| :--- | ---: | ---: | ---: | ---: | ---: |
{option_rows}

**Why {chosen_name}:** {why}

## 4. How it held up on November (data it never saw)

Settings were frozen after October, then run on November.

| Measure | Result |
| :--- | ---: |
| Alerts received | {h['total']:,} |
| Tier 1: Escalate (senior investigator, 4-hour target) | {h['t1']:,} |
| Tier 2: Analyst review (standard queue) | {h['t2']:,} |
| Tier 3: Suppressed and logged ({pct(QA_SAMPLE_RATE)} weekly QA sample) | {h['t3']:,} |
| Real cases kept in the queue | {pct(h['recall'])} |
| Share of Tier 1 that were real cases | {pct(h['t1_precision'])} |

{drift_line}

**Real cases kept, by typology:**

| Typology | Kept | Rate |
| :--- | ---: | ---: |
{scenario_rows}

## 5. What we missed, and what we do about it

No tuning catches everything. These are the real cases that landed in Tier 3 in November.

| Typology | Missed | Why, and the fix |
| :--- | ---: | :--- |
{miss_rows}

The full list is in `output/missed_cases.csv`, with the score and reasons for each alert.

## 6. Guardrails

- **Nothing is deleted.** Tier 3 alerts are logged and searchable for audit and exam requests.
- **Weekly QA sample.** {pct(QA_SAMPLE_RATE)} of Tier 3 is reviewed by an analyst every week. Any real case found there triggers a tuning review.
- **Risk overrides.** A verified operational flow is still escalated if it has direct exposure, a mixer or bridge hop, or indirect exposure at or above {chosen['benign_override_indirect_pct']}%.
- **Every decision is explained.** Each alert carries the signals that scored it, so an examiner can see why it was routed where it was.
- **Monthly drift check.** Recall and queue size are compared month over month. A drop of 3 points or more triggers a recalibration.

## 7. Rollout

| Phase | Timing | What happens | Owner |
| :--- | :--- | :--- | :--- |
| Parallel run | Days 1 to 30 | New tiers run beside the current queue. Analysts still clear everything. We compare results weekly. | Harborline compliance, with us |
| Cutover | Days 31 to 60 | Tier 3 leaves the daily queue. QA sampling starts. Fixes from section 5 go into build. | Harborline compliance |
| First review | Day 90 | Results review with the BSA officer: recall, queue size, QA findings, next tuning cycle. | Both teams |

## 8. Decisions we need from you

1. Approve option {chosen_name.split('.')[0]} for the 30-day parallel run.
2. Confirm the {pct(MIN_RECALL)} recall floor is the right risk appetite for your board and examiners.
3. Confirm the verified OTC and market-maker lists are current. Suppression of operational flows depends on them.
4. Name an owner for the weekly QA sample.

---
*Assumptions: {MIN_PER_LEGACY_ALERT} minutes per legacy alert, {MIN_PER_TIER1} per Tier 1, {MIN_PER_TIER2} per Tier 2, {MIN_PER_QA_SAMPLE} per QA sample. All data is synthetic and the client is fictional.*
"""


def main():
    rows = list(csv.DictReader(Path("data/raw_client_alerts.csv").open()))
    tuning = [r for r in rows if r["month"] == TUNING_MONTH]
    holdout = [r for r in rows if r["month"] == HOLDOUT_MONTH]

    # Compare options on the tuning window only.
    results = {name: evaluate(triage(tuning, opt)) for name, opt in OPTIONS.items()}
    eligible = [n for n, m in results.items() if m["recall"] >= MIN_RECALL]
    sweep_ok = bool(eligible)
    if eligible:
        chosen_name = min(eligible, key=lambda n: results[n]["active"])
    else:
        chosen_name = max(results, key=lambda n: results[n]["recall"])
    chosen = OPTIONS[chosen_name]

    # Freeze the choice, then report on the holdout window.
    holdout_rows = triage(holdout, chosen)
    h = evaluate(holdout_rows)

    out = Path("output")
    out.mkdir(exist_ok=True)

    holdout_rows.sort(key=lambda r: -r["risk_score"])
    write_csv(out / "triage_queue_november.csv", holdout_rows)

    write_csv(out / "option_comparison_october.csv", [
        {
            "option": n,
            "tier2_threshold": OPTIONS[n]["tier2_threshold"],
            "benign_override_indirect_pct": OPTIONS[n]["benign_override_indirect_pct"],
            "alerts_to_review": m["active"],
            "queue_reduction": round(m["queue_reduction"], 4),
            "recall": round(m["recall"], 4),
            "tier1_precision": round(m["t1_precision"], 4),
            "analyst_hours": round(m["new_hours"], 1),
        }
        for n, m in results.items()
    ])

    missed_rows = [
        {k: r[k] for k in ("alert_id", "scenario", "benign_context", "risk_score", "rationale")}
        for r in h["missed"]
    ] or [{"alert_id": "", "scenario": "", "benign_context": "", "risk_score": "", "rationale": "No misses"}]
    write_csv(out / "missed_cases.csv", missed_rows)

    brief = build_brief(results, chosen_name, chosen, h, holdout_rows, sweep_ok)
    (out / "client_tuning_brief.md").write_text(brief)

    print(f"Chosen on October: {chosen_name}")
    for n, m in results.items():
        print(f"  {n:16} queue {m['active']:4}  reduction {pct(m['queue_reduction']):>6}  recall {pct(m['recall']):>6}")
    print(
        f"November holdout: queue {h['active']} of {h['total']} "
        f"({pct(h['queue_reduction'])} smaller), recall {pct(h['recall'])}, "
        f"missed {len(h['missed'])}"
    )


if __name__ == "__main__":
    main()
