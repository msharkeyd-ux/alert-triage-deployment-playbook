# Client Deployment & Alert Tuning Brief

## 1. Executive Summary
During baseline onboarding, the client's compliance team faced **250 uncalibrated alerts**, resulting in heavy analyst fatigue from routine treasury sweeps, liquidity rebalancing, and low-velocity noise.

Applying calibrated triage rules reduced active analyst queue volume by **68.0%** (250 -> 80 alerts) while preserving **100.0% recall** on true high-risk activity (74/74 escalated cases captured).

## 2. Triage Tier Breakdown
| Triage Tier | Alert Count | Operational Action |
| :--- | :---: | :--- |
| **Tier 1: Immediate Escalation** | 72 | Senior investigator review within 4 hours; SAR/law-enforcement prep |
| **Tier 2: Analyst Review** | 8 | Standard human-in-the-loop disposition queue |
| **Tier 3: Auto-Suppressed (Logged)** | 170 | Logged for audit trail & periodic sampling; removed from daily queue |

## 3. Key Calibration Decisions & Trade-Offs
- **Mechanical Flow Filtering:** Suppressed verified treasury sweeps, market-maker rebalances, and scheduled payroll *unless* counterparty risk exceeded `0.80` (preserving an override for compromised counterparties).
- **Composite Multi-Signal Scoring:** Replaced single-threshold triggers with weighted scoring across counterparty risk, 24-hour velocity, transaction size, and account tenure.
- **Human-in-the-Loop Guardrail:** Tier 3 suppressions remain queryable and subject to a 5% weekly QA sample to detect drift.
