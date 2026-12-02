import csv
import random
from pathlib import Path

random.seed(42)

TYPOLOGIES = [
    "Rapid Pass-Through / Layering",
    "High-Risk Corridor Wire Spike",
    "Account Takeover + Sudden Liquidation",
    "Structuring / Smurfing Pattern",
]

BENIGN_CONTEXTS = [
    "Routine Treasury Sweep",
    "Market-Maker Liquidity Rebalance",
    "Scheduled Vendor Payroll",
    "None",
]


def generate_alerts(n=250):
    rows = []
    for i in range(1, n + 1):
        alert_id = f"ALT-{1000 + i}"
        typology = random.choice(TYPOLOGIES)
        is_true_risk = random.random() < 0.28

        if is_true_risk:
            amount_usd = round(random.uniform(25_000, 480_000), 2)
            velocity_24h = random.randint(4, 18)
            counterparty_risk = round(random.uniform(0.65, 0.98), 2)
            account_age_days = random.randint(2, 90)
            benign_flag = "None"
            ground_truth = "ESCALATE"
        else:
            amount_usd = round(random.uniform(1_500, 85_000), 2)
            velocity_24h = random.randint(1, 5)
            counterparty_risk = round(random.uniform(0.05, 0.55), 2)
            account_age_days = random.randint(120, 1800)
            benign_flag = random.choice(BENIGN_CONTEXTS)
            ground_truth = "FALSE_POSITIVE"

        rows.append(
            {
                "alert_id": alert_id,
                "typology": typology,
                "amount_usd": amount_usd,
                "velocity_24h": velocity_24h,
                "counterparty_risk": counterparty_risk,
                "account_age_days": account_age_days,
                "benign_context": benign_flag,
                "ground_truth": ground_truth,
            }
        )
    return rows


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    alerts = generate_alerts(250)
    out_path = Path("data/raw_client_alerts.csv")
    with out_path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=alerts[0].keys())
        writer.writeheader()
        writer.writerows(alerts)
    print(f"Generated {len(alerts)} alerts -> {out_path}")
