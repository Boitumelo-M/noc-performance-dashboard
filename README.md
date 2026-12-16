# NOC Performance Dashboard (Power BI)

An operations dashboard for a fictional South African tower company. It tracks incidents, SLA performance and site availability across 250 tower sites in all nine provinces, from January 2025 to November 2026.

> **All data is synthetic.** It was generated with [`scripts/generate_data.py`](scripts/generate_data.py). No real company, site, ticket or personal data is used. The load-shedding index is an illustrative pattern, not official Eskom data.

![Executive overview page](images/executive-overview.png)

## Key findings

- **P1 incidents miss their target most often.** Only 60.7% are resolved within 4 hours, against 75.5% for all incidents.
- **Two faults drive most P1 misses.** Battery theft meets the P1 target 6.2% of the time and fibre cuts 44.3%. Generator failures, the most common P1 fault, meet it 90.9% of the time.
- **Incident volumes are falling.** January to November 2026 had 13% fewer incidents than the same months in 2025 (5,453 against 6,269).
- **Network availability is 99.552%.** Free State is lowest at 99.310% and Eastern Cape highest at 99.669%.
- **Sites with only grid power are down the most.** They reach 99.485% availability, against 99.589% for solar hybrid sites.

Because the data is synthetic, these findings show the method, not real network performance.

## Report pages

| Page | Question it answers |
| --- | --- |
| Executive overview | How many incidents are there, are SLAs met, and how available is the network? |
| SLA deep dive | Where are targets missed, by month, fault, province and site? |
| Site health | Which sites, power setups and site types are down the most? |
| Site detail | What is going wrong at one site? Opened by drill through from the other pages. |

![SLA deep dive page](images/sla-deep-dive.png)

![Site health page](images/site-health.png)

![Site detail page](images/site-detail.png)

*Site detail, shown here for all sites before a site is picked.*

## How it was built

**1. Cleaning in Power Query**

| Issue in the raw data | Rows | Fix |
| --- | --- | --- |
| Duplicate tickets | 62 | Kept one row per ticket, which took 12,406 rows to 12,344 |
| Inconsistent priority labels (`p1`, `Priority 2`, `4`) | 124 | Standardised to P1 to P4 |
| Resolved time earlier than opened time | 37 | Flagged, and left out of MTTR and resolution SLA |
| No technician recorded | 245 | Labelled "Unassigned" |
| Messy province names (`KZN`, `W Cape`, `gauteng`) | 7 sites | Mapped to the official names |

**2. Star schema**

Two fact tables, incidents and daily site availability, are linked to site, fault, priority, technician and date dimensions.

**3. DAX**

There are 13 measures, including MTTR, response and resolution SLA %, availability % and month-on-month change. See [docs/dax_measures.md](docs/dax_measures.md).

**4. Validation**

The main measures were recalculated separately from the CSV files and matched the model.

The model and report pages were built with help from an AI assistant (Claude), using Microsoft's Power BI Modeling MCP server and the Power BI project format.

## Open the report

1. Download or clone this repository.
2. Open `NOC Performance Dashboard.pbip` in a recent version of Power BI Desktop.
3. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of the `data` folder on your computer.
4. Select **Refresh**.

To create the data again:

```
pip install pandas numpy
python scripts/generate_data.py --out data --seed 42
```

## Repository structure

| Path | Contents |
| --- | --- |
| `NOC Performance Dashboard.pbip` | Power BI project file. Open this one. |
| `NOC Performance Dashboard.Report/` | Report pages and visuals |
| `NOC Performance Dashboard.SemanticModel/` | Tables, relationships, Power Query and DAX |
| `data/` | Synthetic CSV files |
| `docs/` | [Data dictionary](docs/data_dictionary.md) and [DAX measures](docs/dax_measures.md) |
| `images/` | Dashboard screenshots |
| `scripts/` | Python data generator |

## Next steps

- Power and load shedding page: how strongly grid instability drives power faults
- Team workload page: tickets per team, root cause validation and reopen rates
