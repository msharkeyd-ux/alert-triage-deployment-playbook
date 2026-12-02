"""
Generate a synthetic alert backlog for a fictional mid-size US crypto exchange
("Harborline Exchange"). Every value here is invented. Nothing comes from FINRA,
any regulator, or any real firm.

Design choices that matter for an honest evaluation:
  * Each scenario (typology) drives its own feature pattern, so the label means something.
  * Real cases and false positives OVERLAP on every single signal. No one feature separates them.
  * Several "hard" scenarios are built in on purpose (account takeover on old accounts,
    scam-victim outflows, layering disguised as an OTC settlement) so the engine has
    something real to miss.
  * Two months are generated: October is the tuning window, November is the holdout.
    Thresholds are chosen on October only and then reported on November.
"""

import csv
import random
from pathlib import Path

SEED = 7
ALERTS_PER_MONTH = 1200
MONTHS = ["2026-10", "2026-11"]

# Share of each scenario in the raw alert stream. About 9% of alerts are real.
SCENARIO_MIX = [
    # (scenario, ground_truth, weight)
    ("sanctions_exposure", "ESCALATE", 1.6),
    ("mixer_obfuscation", "ESCALATE", 1.4),
    ("rapid_pass_through", "ESCALATE", 1.8),
    ("ato_drain", "ESCALATE", 1.6),
    ("scam_victim_outflow", "ESCALATE", 1.4),
    ("disguised_layering", "ESCALATE", 1.2),
    ("active_trader", "CLEAR", 24.0),
    ("ops_rebalance", "CLEAR", 22.0),
    ("new_customer_large_deposit", "CLEAR", 14.0),
    ("legit_indirect_exposure", "CLEAR", 18.0),
    ("one_off_large_withdrawal", "CLEAR", 12.8),
]

LEGACY_RULES = {
    "sanctions_exposure": ["Counterparty exposure > 0%", "Large withdrawal"],
    "mixer_obfuscation": ["Counterparty exposure > 0%", "High velocity"],
    "rapid_pass_through": ["High velocity", "Large deposit"],
    "ato_drain": ["Large withdrawal"],
    "scam_victim_outflow": ["Large withdrawal", "High velocity"],
    "disguised_layering": ["Large withdrawal", "Counterparty exposure > 0%"],
    "active_trader": ["High velocity"],
    "ops_rebalance": ["Large withdrawal", "High velocity"],
    "new_customer_large_deposit": ["Large deposit"],
    "legit_indirect_exposure": ["Counterparty exposure > 0%"],
    "one_off_large_withdrawal": ["Large withdrawal"],
}

BENIGN_CONTEXTS = [
    "Internal hot/cold wallet rebalance",
    "Market-maker settlement",
    "Verified OTC desk settlement",
]


def rnd(lo, hi, digits=2):
    return round(random.uniform(lo, hi), digits)


def chance(p):
    return 1 if random.random() < p else 0


def build_alert(scenario):
    """Return the signal values for one alert of a given scenario."""
    a = {
        "account_age_days": random.randint(30, 1500),
        "kyc_tier": random.choice([1, 2, 2, 3]),
        "amount_usd": rnd(2_000, 60_000),
        "txns_24h": random.randint(1, 6),
        "direct_exposure_pct": 0.0,
        "indirect_exposure_pct": rnd(0, 4),
        "mixer_or_bridge_hop": 0,
        "pass_through_minutes": random.randint(600, 20_000),
        "new_device_24h": chance(0.05),
        "first_time_destination": chance(0.25),
        "benign_context": "None",
    }

    if scenario == "sanctions_exposure":
        a["direct_exposure_pct"] = rnd(0.5, 40) if random.random() < 0.8 else 0.0
        a["indirect_exposure_pct"] = rnd(5, 45)
        a["amount_usd"] = rnd(3_000, 250_000)
        a["account_age_days"] = random.randint(5, 900)
        a["first_time_destination"] = chance(0.6)

    elif scenario == "mixer_obfuscation":
        a["mixer_or_bridge_hop"] = chance(0.85)
        a["indirect_exposure_pct"] = rnd(3, 40)
        a["pass_through_minutes"] = random.randint(20, 3_000)
        a["txns_24h"] = random.randint(2, 14)
        a["amount_usd"] = rnd(5_000, 180_000)

    elif scenario == "rapid_pass_through":
        a["pass_through_minutes"] = random.randint(4, 400)
        a["txns_24h"] = random.randint(5, 30)
        a["account_age_days"] = random.randint(2, 400)
        a["amount_usd"] = rnd(8_000, 300_000)
        a["indirect_exposure_pct"] = rnd(0, 18)
        a["first_time_destination"] = chance(0.7)

    elif scenario == "ato_drain":
        # Hard case: an established customer, clean exposure, so exposure rules do nothing.
        a["account_age_days"] = random.randint(250, 2400)
        a["new_device_24h"] = chance(0.85)
        a["first_time_destination"] = chance(0.9)
        a["amount_usd"] = rnd(6_000, 220_000)
        a["txns_24h"] = random.randint(1, 5)
        a["indirect_exposure_pct"] = rnd(0, 8)

    elif scenario == "scam_victim_outflow":
        # Hard case: the customer is the victim. Old, clean account sending repeatedly
        # to a new address that sits a few hops from a scam cluster.
        a["account_age_days"] = random.randint(300, 2500)
        a["first_time_destination"] = chance(0.8)
        a["txns_24h"] = random.randint(2, 7)
        a["amount_usd"] = rnd(2_500, 90_000)
        a["indirect_exposure_pct"] = rnd(3, 30)
        a["kyc_tier"] = random.choice([1, 2])

    elif scenario == "disguised_layering":
        # Hard case: flagged by the client as a known OTC settlement, but the flow
        # passes straight through and touches risky clusters a few hops out.
        a["benign_context"] = "Verified OTC desk settlement"
        a["indirect_exposure_pct"] = rnd(8, 35)
        a["pass_through_minutes"] = random.randint(15, 900)
        a["amount_usd"] = rnd(40_000, 600_000)
        a["txns_24h"] = random.randint(3, 20)
        a["kyc_tier"] = 3

    elif scenario == "active_trader":
        a["txns_24h"] = random.randint(8, 60)
        a["account_age_days"] = random.randint(60, 2200)
        a["pass_through_minutes"] = random.randint(90, 5_000)
        a["indirect_exposure_pct"] = rnd(0, 9)
        a["first_time_destination"] = chance(0.2)

    elif scenario == "ops_rebalance":
        a["benign_context"] = random.choice(BENIGN_CONTEXTS)
        a["amount_usd"] = rnd(50_000, 2_000_000)
        a["txns_24h"] = random.randint(2, 40)
        a["pass_through_minutes"] = random.randint(10, 2_000)
        a["indirect_exposure_pct"] = rnd(0, 16)
        a["kyc_tier"] = 3
        a["account_age_days"] = random.randint(180, 2400)

    elif scenario == "new_customer_large_deposit":
        a["account_age_days"] = random.randint(1, 45)
        a["amount_usd"] = rnd(10_000, 250_000)
        a["first_time_destination"] = chance(0.5)
        a["new_device_24h"] = chance(0.3)
        a["indirect_exposure_pct"] = rnd(0, 7)

    elif scenario == "legit_indirect_exposure":
        # Normal customers who touched a large venue that itself touches everything.
        a["indirect_exposure_pct"] = rnd(3, 22)
        a["direct_exposure_pct"] = rnd(0.1, 1.5) if random.random() < 0.15 else 0.0
        a["first_time_destination"] = chance(0.3)

    elif scenario == "one_off_large_withdrawal":
        # Legit customers moving savings to their own new wallet. Looks like ATO.
        a["amount_usd"] = rnd(20_000, 400_000)
        a["first_time_destination"] = chance(0.8)
        a["new_device_24h"] = chance(0.2)
        a["account_age_days"] = random.randint(120, 2400)

    return a


def generate():
    random.seed(SEED)
    scenarios = [s for s, _, _ in SCENARIO_MIX]
    weights = [w for _, _, w in SCENARIO_MIX]
    truth = {s: t for s, t, _ in SCENARIO_MIX}

    rows = []
    n = 0
    for month in MONTHS:
        for _ in range(ALERTS_PER_MONTH):
            n += 1
            scenario = random.choices(scenarios, weights)[0]
            signals = build_alert(scenario)
            rows.append({
                "alert_id": f"HLX-{n:05d}",
                "month": month,
                "customer_id": f"C{random.randint(10000, 99999)}",
                "legacy_rule": random.choice(LEGACY_RULES[scenario]),
                **signals,
                # Evaluation-only columns. The engine never reads these.
                "scenario": scenario,
                "ground_truth": truth[scenario],
            })
    return rows


if __name__ == "__main__":
    out = Path("data/raw_client_alerts.csv")
    out.parent.mkdir(exist_ok=True)
    rows = generate()
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    real = sum(r["ground_truth"] == "ESCALATE" for r in rows)
    print(f"Generated {len(rows)} alerts ({real} real cases) -> {out}")
