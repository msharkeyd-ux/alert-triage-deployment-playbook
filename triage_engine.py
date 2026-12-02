import csv
from pathlib import Path

SUPPRESS_BENIGN_CONTEXTS = {
    "Routine Treasury Sweep",
    "Market-Maker Liquidity Rebalance",
    "Scheduled Vendor Payroll",
}


def score_alert(row):
    amount = float(row["amount_usd"])
    velocity = int(row["velocity_24h"])
    cp_risk = float(row["counterparty_risk"])
    age_days = int(row["account_age_days"])
    benign = row["benign_context"]

    if benign in SUPPRESS_BENIGN_CONTEXTS and cp_risk < 0.80:
        return 10, "TIER_3_SUPPRESSED", f"Verified operational flow ({benign})"

    score = 0
    reasons = []

    if cp_risk >= 0.70:
        score += 40
        reasons.append(f"High counterparty risk ({cp_risk})")
    elif cp_risk >= 0.50:
        score += 20

    if velocity >= 6:
        score += 25
        reasons.append(f"24h velocity spike ({velocity} txns)")
    elif velocity >= 4:
        score += 12

    if amount >= 50_000:
        score += 20
        reasons.append(f"Large value (${amount:,.0f})")
    elif amount >= 20_000:
        score += 10

    if age_days <= 60:
        score += 15
        reasons.append(f"New account ({age_days}d)")

    if score >= 65:
        tier = "TIER_1_ESCALATE"
    elif score >= 35:
        tier = "TIER_2_ANALYST_REVIEW"
    else:
        tier = "TIER_3_SUPPRESSED"

    rationale = "; ".join(reasons) if reasons else "Below composite risk threshold"
    return score, tier, rationale


def run_deployment():
    in_path = Path("data/raw_client_alerts.csv")
    Path("output").mkdir(exist_ok=True)

    with in_path.open() as f:
        alerts = list(csv.DictReader(f))

    triaged = []
    for row in alerts:
        score, tier, rationale = score_alert(row)
        triaged.append({**row, "risk_score": score, "triage_tier": tier, "rationale": rationale})

    triaged.sort(key=lambda r: int(r["risk_score"]), reverse=True)

    queue_path = Path("output/triage_queue.csv")
    with queue_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=triaged[0].keys())
        writer.writeheader()
        writer.writerows(triaged)

    total = len(triaged)
    true_positives = [r for r in triaged if r["ground_truth"] == "ESCALATE"]
    active_queue = [r for r in triaged if r["triage_tier"] != "TIER_3_SUPPRESSED"]
    suppressed = [r for r in triaged if r["triage_tier"] == "TIER_3_SUPPRESSED"]
    caught_true = [r for r in active_queue if r["ground_truth"] == "ESCALATE"]

    noise_reduction_pct = (len(suppressed) / total) * 100
    recall_pct = (len(caught_true) / len(true_positives)) * 100 if true_positives else 0

    brief = f"""# Client Deployment & Alert Tuning Brief

## 1. Executive Summary
During baseline onboarding, the client's compliance team faced **{total} uncalibrated alerts**, resulting in heavy analyst fatigue from routine treasury sweeps, liquidity rebalancing, and low-velocity noise.

Applying calibrated triage rules reduced active analyst queue volume by **{noise_reduction_pct:.1f}%** ({total} -> {len(active_queue)} alerts) while preserving **{recall_pct:.1f}% recall** on true high-risk activity ({len(caught_true)}/{len(true_positives)} escalated cases captured).

## 2. Triage Tier Breakdown
| Triage Tier | Alert Count | Operational Action |
| :--- | :---: | :--- |
| **Tier 1: Immediate Escalation** | {sum(1 for r in triaged if r['triage_tier'] == 'TIER_1_ESCALATE')} | Senior investigator review within 4 hours; SAR/law-enforcement prep |
| **Tier 2: Analyst Review** | {sum(1 for r in triaged if r['triage_tier'] == 'TIER_2_ANALYST_REVIEW')} | Standard human-in-the-loop disposition queue |
| **Tier 3: Auto-Suppressed (Logged)** | {len(suppressed)} | Logged for audit trail & periodic sampling; removed from daily queue |

## 3. Key Calibration Decisions & Trade-Offs
- **Mechanical Flow Filtering:** Suppressed verified treasury sweeps, market-maker rebalances, and scheduled payroll *unless* counterparty risk exceeded `0.80` (preserving an override for compromised counterparties).
- **Composite Multi-Signal Scoring:** Replaced single-threshold triggers with weighted scoring across counterparty risk, 24-hour velocity, transaction size, and account tenure.
- **Human-in-the-Loop Guardrail:** Tier 3 suppressions remain queryable and subject to a 5% weekly QA sample to detect drift.
"""
    brief_path = Path("output/client_tuning_brief.md")
    brief_path.write_text(brief)
    print(f"Wrote {queue_path} and {brief_path}")
    print(f"Queue reduction: {noise_reduction_pct:.1f}% | True risk recall: {recall_pct:.1f}%")


if __name__ == "__main__":
    run_deployment()
