"""
Generate a synthetic Network Operations Centre (NOC) dataset for a South African
tower infrastructure portfolio.

All data is randomly generated. No real company, site, person or ticket data is used.
The load-shedding index is an illustrative synthetic pattern, not official Eskom data.

Usage:
    python scripts/generate_data.py            # writes CSVs into ./data
    python scripts/generate_data.py --out data --seed 42

Outputs (star schema):
    dim_site.csv             one row per tower site
    dim_fault.csv            fault catalogue (code, category, default priority)
    dim_technician.csv       field technicians (IDs only, no names)
    dim_priority.csv         SLA targets per priority
    dim_date.csv             calendar table
    fact_incidents_raw.csv   incident tickets, with deliberate data quality issues to clean
    fact_site_availability_daily.csv  daily downtime and availability per site (clean)
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-11-30 23:59:59")
N_SITES = 250
N_TECHS = 40
BASE_DAILY_RATE = 0.055  # average incidents per site per day before modifiers

REGIONS = {
    # province: (code, share of sites, travel factor for repair times)
    "Gauteng": ("GP", 0.30, 1.0),
    "KwaZulu-Natal": ("KZN", 0.16, 1.1),
    "Western Cape": ("WC", 0.14, 1.05),
    "Eastern Cape": ("EC", 0.09, 1.25),
    "Limpopo": ("LP", 0.08, 1.35),
    "Mpumalanga": ("MP", 0.08, 1.25),
    "North West": ("NW", 0.06, 1.3),
    "Free State": ("FS", 0.06, 1.3),
    "Northern Cape": ("NC", 0.03, 1.5),
}

PRIORITIES = pd.DataFrame(
    {
        "priority": ["P1", "P2", "P3", "P4"],
        "priority_name": ["Critical", "High", "Medium", "Low"],
        "response_target_min": [15, 30, 120, 240],
        "resolution_target_hrs": [4, 8, 24, 72],
    }
)

# code, category, description, default priority, service affecting probability, median repair hours
FAULTS = [
    ("PWR-01", "Power", "Mains failure", "P2", 0.55, 3.0),
    ("PWR-02", "Power", "Generator failed to start", "P1", 0.85, 4.0),
    ("PWR-03", "Power", "Battery bank low voltage", "P2", 0.45, 5.0),
    ("PWR-04", "Power", "Rectifier fault", "P2", 0.40, 6.0),
    ("TX-01", "Transmission", "Microwave link down", "P1", 0.95, 5.0),
    ("TX-02", "Transmission", "Microwave link degraded", "P3", 0.20, 10.0),
    ("TX-03", "Transmission", "Fibre cut", "P1", 0.98, 9.0),
    ("ENV-01", "Environmental", "High shelter temperature", "P3", 0.10, 6.0),
    ("ENV-02", "Environmental", "Air conditioner failure", "P3", 0.15, 14.0),
    ("ENV-03", "Environmental", "Water ingress", "P2", 0.30, 12.0),
    ("SEC-01", "Security", "Intrusion alarm", "P2", 0.05, 2.0),
    ("SEC-02", "Security", "Battery theft", "P1", 0.90, 20.0),
    ("SEC-03", "Security", "Vandalism to fence or gate", "P3", 0.02, 30.0),
    ("EQP-01", "Equipment", "Aviation warning light failure", "P3", 0.00, 24.0),
    ("EQP-02", "Equipment", "Tenant equipment alarm", "P2", 0.60, 4.0),
    ("EQP-03", "Equipment", "Door contact sensor fault", "P4", 0.00, 36.0),
]

# Base share of incidents per category before seasonal modifiers
CATEGORY_WEIGHT = {"Power": 0.38, "Transmission": 0.20, "Environmental": 0.14, "Security": 0.14, "Equipment": 0.14}


def load_shedding_index(dates: pd.DatetimeIndex, rng: np.random.Generator) -> np.ndarray:
    """Synthetic 0-6 'stage' style index: heavier in winter and early 2025, easing over time."""
    month = dates.month.to_numpy()
    winter = np.isin(month, [5, 6, 7, 8]).astype(float)
    trend = np.clip(1.0 - (dates - START).days.to_numpy() / 700.0, 0.2, 1.0)
    base = 1.5 * trend + 2.0 * winter * trend
    noise = rng.normal(0, 0.8, len(dates))
    return np.clip(np.round(base + noise), 0, 6).astype(int)


def build_sites(rng):
    names = list(REGIONS)
    shares = np.array([REGIONS[r][1] for r in names])
    regions = rng.choice(names, size=N_SITES, p=shares / shares.sum())
    counters = {r: 0 for r in names}
    rows = []
    for i, region in enumerate(regions, start=1):
        counters[region] += 1
        code = REGIONS[region][0]
        rows.append(
            {
                "site_id": f"S{i:04d}",
                "site_name": f"{code}-TWR-{counters[region]:03d}",
                "region": region,
                "site_type": rng.choice(["Greenfield", "Rooftop", "In-building"], p=[0.55, 0.35, 0.10]),
                "power_config": rng.choice(
                    ["Grid only", "Grid + Generator", "Grid + Battery", "Solar hybrid"], p=[0.15, 0.45, 0.28, 0.12]
                ),
                "tenancy_count": int(rng.choice([1, 2, 3, 4], p=[0.30, 0.40, 0.22, 0.08])),
                "commissioned_year": int(rng.integers(2004, 2024)),
            }
        )
    sites = pd.DataFrame(rows)
    # A minority of 'problem sites' that generate many more incidents
    sites["_risk"] = rng.lognormal(0, 0.45, N_SITES)
    sites.loc[rng.choice(N_SITES, 15, replace=False), "_risk"] *= 2.5
    return sites


def build_techs(rng):
    regions = list(REGIONS)
    # Gauteng and KZN get more technicians
    weights = np.array([REGIONS[r][1] for r in regions])
    tech_regions = rng.choice(regions, size=N_TECHS, p=weights / weights.sum())
    # every region has at least one technician
    tech_regions[: len(regions)] = regions
    return pd.DataFrame(
        {
            "tech_id": [f"T{i:03d}" for i in range(1, N_TECHS + 1)],
            "base_region": tech_regions,
            "team": [f"Field Ops {REGIONS[r][0]}" for r in tech_regions],
            "experience_band": rng.choice(["Junior", "Intermediate", "Senior"], size=N_TECHS, p=[0.35, 0.45, 0.20]),
        }
    )


def build_dates():
    d = pd.date_range(START.normalize(), END.normalize(), freq="D")
    return pd.DataFrame(
        {
            "date": d.date,
            "year": d.year,
            "quarter": "Q" + d.quarter.astype(str),
            "month_num": d.month,
            "month_name": d.strftime("%b"),
            "year_month": d.strftime("%Y-%m"),
            "week_of_year": d.isocalendar().week.to_numpy(),
            "day_of_week": d.strftime("%a"),
            "is_weekend": d.dayofweek >= 5,
        }
    )


def build_incidents(rng, sites, techs, faults, dates_idx, ls_index):
    pr = PRIORITIES.set_index("priority")
    fault_cats = faults["fault_category"].to_numpy()
    month = dates_idx.month.to_numpy()
    summer = np.isin(month, [11, 12, 1, 2]).astype(float)
    december = (month == 12).astype(float)

    rows = []
    for _, s in sites.iterrows():
        travel = REGIONS[s.region][2]
        power_resilience = {"Grid only": 1.6, "Grid + Generator": 1.0, "Grid + Battery": 0.8, "Solar hybrid": 0.6}[
            s.power_config
        ]
        # daily category rates for this site
        cat_rates = {
            "Power": CATEGORY_WEIGHT["Power"] * (0.6 + 0.35 * ls_index) * power_resilience,
            "Transmission": np.full(len(dates_idx), CATEGORY_WEIGHT["Transmission"]),
            "Environmental": CATEGORY_WEIGHT["Environmental"] * (1 + 0.9 * summer),
            "Security": CATEGORY_WEIGHT["Security"] * (1 + 0.6 * december + 0.15 * ls_index),
            "Equipment": np.full(len(dates_idx), CATEGORY_WEIGHT["Equipment"]),
        }
        for cat, rate in cat_rates.items():
            lam = BASE_DAILY_RATE * s._risk * rate
            counts = rng.poisson(lam)
            day_pos = np.repeat(np.arange(len(dates_idx)), counts)
            if len(day_pos) == 0:
                continue
            cat_faults = faults[fault_cats == cat]
            chosen = cat_faults.sample(n=len(day_pos), replace=True, random_state=int(rng.integers(1e9)))
            for dp, (_, f) in zip(day_pos, chosen.iterrows()):
                # power faults cluster around evening peak
                if cat == "Power":
                    hour = int(rng.choice(24, p=_hour_profile(evening=True)))
                else:
                    hour = int(rng.choice(24, p=_hour_profile(evening=False)))
                opened = dates_idx[dp] + pd.Timedelta(hours=hour, minutes=int(rng.integers(60)), seconds=int(rng.integers(60)))
                priority = f.default_priority
                # occasional re-prioritisation
                if rng.random() < 0.08:
                    priority = rng.choice(["P1", "P2", "P3", "P4"])
                resp_target = pr.loc[priority, "response_target_min"]
                ack_min = max(1.0, rng.lognormal(np.log(resp_target * 0.55), 0.6))
                if hour < 6 or hour >= 22:  # night shift slower
                    ack_min *= 1.3
                # higher priority tickets get faster crews and spares
                speed = {"P1": 0.4, "P2": 0.65, "P3": 0.9, "P4": 1.0}[priority]
                repair_hrs = rng.lognormal(np.log(f.median_repair_hours * travel * speed), 0.55)
                acknowledged = opened + pd.Timedelta(minutes=float(ack_min))
                resolved = acknowledged + pd.Timedelta(hours=float(repair_hrs))
                status = "Closed"
                if resolved > END:
                    resolved, status = pd.NaT, "Open"
                elif rng.random() < 0.04:
                    status = "Resolved"  # resolved but not yet formally closed
                same_region = techs[techs.base_region == s.region]
                tech_pool = same_region if len(same_region) and rng.random() < 0.85 else techs
                rows.append(
                    {
                        "site_id": s.site_id,
                        "fault_code": f.fault_code,
                        "priority": priority,
                        "opened_at": opened,
                        "acknowledged_at": acknowledged,
                        "resolved_at": resolved,
                        "status": status,
                        "service_affecting": bool(rng.random() < f.service_affecting_prob * 0.6),
                        "assigned_tech_id": tech_pool.tech_id.iloc[int(rng.integers(len(tech_pool)))],
                        "root_cause_validated": "Y" if rng.random() < 0.86 else "N",
                        "reopened": "Y" if rng.random() < 0.035 else "N",
                    }
                )
    inc = pd.DataFrame(rows).sort_values("opened_at").reset_index(drop=True)
    inc.insert(0, "incident_id", [f"INC{i:07d}" for i in range(1, len(inc) + 1)])
    return inc


_HOURS = np.arange(24)


def _hour_profile(evening: bool) -> np.ndarray:
    base = 0.6 + 0.6 * np.exp(-((_HOURS - 13) ** 2) / 30)
    if evening:
        base = base + 1.2 * np.exp(-((_HOURS - 18.5) ** 2) / 6) + 0.5 * np.exp(-((_HOURS - 7) ** 2) / 4)
    return base / base.sum()


def availability(inc, sites, dates_df):
    """Daily downtime minutes per site from service-affecting incidents (overlaps merged)."""
    sa = inc[inc.service_affecting].copy()
    sa["end"] = sa.resolved_at.fillna(END)
    down = {}
    for site_id, g in sa.groupby("site_id"):
        # merge overlapping outage windows so downtime is not double counted
        intervals = sorted(zip(g.opened_at, g.end))
        merged = []
        for a, b in intervals:
            if merged and a <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        for a, b in merged:
            day = a.normalize()
            while day <= b:
                nxt = day + pd.Timedelta(days=1)
                mins = (min(b, nxt) - max(a, day)).total_seconds() / 60
                if mins > 0:
                    down[(site_id, day.date())] = down.get((site_id, day.date()), 0) + mins
                day = nxt
    idx = pd.MultiIndex.from_product([sites.site_id, dates_df.date], names=["site_id", "date"])
    out = pd.DataFrame(index=idx).reset_index()
    out["downtime_min"] = [round(min(down.get(k, 0.0), 1440.0), 1) for k in zip(out.site_id, out.date)]
    out["availability_pct"] = (100 * (1 - out.downtime_min / 1440)).round(3)
    return out


def add_quality_issues(rng, inc, sites):
    """Inject realistic, documented data quality problems for the cleaning step."""
    inc = inc.copy()
    n = len(inc)
    # 1. ~0.5% duplicated ticket rows (same incident exported twice)
    dup = inc.sample(frac=0.005, random_state=int(rng.integers(1e9)))
    inc = pd.concat([inc, dup]).sort_values("opened_at").reset_index(drop=True)
    # 2. ~2% missing technician assignment
    inc.loc[inc.sample(frac=0.02, random_state=int(rng.integers(1e9))).index, "assigned_tech_id"] = np.nan
    # 3. ~0.3% resolved_at earlier than opened_at (manual timestamp errors)
    closed = inc[inc.resolved_at.notna()]
    bad = closed.sample(frac=0.003, random_state=int(rng.integers(1e9))).index
    inc.loc[bad, "resolved_at"] = inc.loc[bad, "opened_at"] - pd.to_timedelta(rng.integers(30, 600, len(bad)), unit="m")
    # 4. inconsistent priority labels
    lab = inc.sample(frac=0.01, random_state=int(rng.integers(1e9))).index
    inc.loc[lab, "priority"] = inc.loc[lab, "priority"].map({"P1": "p1", "P2": "Priority 2", "P3": "P3 ", "P4": "4"})
    # 5. messy region text in the site table
    sites = sites.copy()
    messy = rng.choice(len(sites), 12, replace=False)
    variants = {"Gauteng": "gauteng ", "KwaZulu-Natal": "KZN", "Western Cape": "W Cape", "Limpopo": "LIMPOPO"}
    for i in messy:
        r = sites.at[i, "region"]
        if r in variants:
            sites.at[i, "region"] = variants[r]
    return inc, sites


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    rng = np.random.default_rng(args.seed)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    faults = pd.DataFrame(
        FAULTS,
        columns=["fault_code", "fault_category", "fault_description", "default_priority", "service_affecting_prob", "median_repair_hours"],
    )
    sites = build_sites(rng)
    techs = build_techs(rng)
    dates_df = build_dates()
    dates_idx = pd.DatetimeIndex(pd.to_datetime(dates_df.date))
    ls = load_shedding_index(dates_idx, rng)
    dates_df["load_shedding_index"] = ls

    inc = build_incidents(rng, sites, techs, faults, dates_idx, ls)
    avail = availability(inc, sites, dates_df)
    inc_raw, sites_raw = add_quality_issues(rng, inc, sites.drop(columns="_risk"))

    fmt = "%Y-%m-%d %H:%M:%S"
    for c in ["opened_at", "acknowledged_at", "resolved_at"]:
        inc_raw[c] = inc_raw[c].dt.strftime(fmt)

    sites_raw.to_csv(out / "dim_site.csv", index=False)
    faults.drop(columns=["service_affecting_prob", "median_repair_hours"]).to_csv(out / "dim_fault.csv", index=False)
    techs.to_csv(out / "dim_technician.csv", index=False)
    PRIORITIES.to_csv(out / "dim_priority.csv", index=False)
    dates_df.to_csv(out / "dim_date.csv", index=False)
    inc_raw.to_csv(out / "fact_incidents_raw.csv", index=False)
    avail.to_csv(out / "fact_site_availability_daily.csv", index=False)
    print(f"sites={len(sites_raw)} techs={len(techs)} incidents_raw={len(inc_raw)} availability_rows={len(avail)}")


if __name__ == "__main__":
    main()
