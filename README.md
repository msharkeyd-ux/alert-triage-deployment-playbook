# Alert Triage & Calibration Playbook

Client-facing deployment workflow showing how a Financial Crime / Deployment Strategist moves a compliance team from raw, noisy alerts to a prioritized investigation queue.

## Baseline Results (250 Synthetic Alerts)
- **Queue Reduction:** 68.0%
- **True Risk Recall:** 100.0%

## Workflow
1. **Benign Flow Filtering:** Suppresses verified operational flows while keeping a `counterparty_risk >= 0.80` override.
2. **Multi-Signal Scoring:** Scores alerts across counterparty risk, 24h velocity, transaction amount, and account age.
3. **Three-Tier Routing:** Separates alerts into Tier 1 (Immediate Escalation), Tier 2 (Analyst Review), and Tier 3 (Auto-Suppressed & Logged).
4. **Client Tuning Brief:** Writes `output/client_tuning_brief.md` and `output/triage_queue.csv`.

## Run
```bash
python3 make_sample_alerts.py
python3 triage_engine.py
```
