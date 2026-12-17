# NOC Performance Dashboard (Power BI)

An operations dashboard for a fictional South African tower company. It tracks incidents, SLA performance and site availability across 250 tower sites in all nine provinces, from January 2025 to November 2026.

> **All data is synthetic.** It was generated with [`scripts/generate_data.py`](scripts/generate_data.py). No real company, site, ticket or personal data is used. The load-shedding index is an illustrative pattern, not official Eskom data.

![Executive overview page](images/executive-overview.png)

## Key findings

- **P1 incidents miss their target most often.** Only 60.7% are resolved within 4 hours, against 75.5% for all incidents.
- **Two faults drive most P1 misses.** Battery theft meets the P1 target 6.2% of the time and fibre cuts 44.3%. Generator failures, the most common P1 fault, meet it 90.9% of the time.
- **Incident volumes are falling.** January to November 2026 had 13% fewer incidents than the same months in 2025 (5,453 against 6,269). Almost all of the drop is in power faults, which fell 31%, while other faults fell 1%.
- **Power faults rise with load shedding.** They go from 3.9 a day at index 0 to 11.0 a day at index 3. Other faults stay at about 11 to 12 a day. Levels 4 and 5 cover only 12 days, so they are left out of this comparison.
- **Network availability is 99.552%.** Free State is lowest at 99.310% and Eastern Cape highest at 99.669%.
- **Sites with only grid power are down the most.** They reach 99.485% availability, against 99.589% for solar hybrid sites. They also log 26.0 power incidents per site, against 12.0 for solar hybrid.
- **Workload is uneven.** Western Cape technicians handle 415 tickets each and Northern Cape technicians 103. Northern Cape still has the lowest resolution SLA, at 65.6%, so workload alone does not explain missed targets.

Because the data is synthetic, these findings show the method, not real network performance.

## Report pages

| Page | Question it answers |
| --- | --- |
| Executive overview | How many incidents are there, are SLAs met, and how available is the network? |
| SLA deep dive | Where are targets missed, by month, fault, province and site? |
| Site health | Which sites, power setups and site types are down the most? |
| Site detail | What is going wrong at one site? Opened by drill through from the other pages. |
| Power and load shedding | How much does grid stress drive power faults, and which power setups cope best? |
| Team workload | How are tickets shared between field teams, and how well are they closed? |

![SLA deep dive page](images/sla-deep-dive.png)

![Site health page](images/site-health.png)

![Site detail page](images/site-detail.png)

*Site detail, shown here for all sites before a site is picked.*

![Power and load shedding page](images/power-and-load-shedding.png)

![Team workload page](images/team-workload.png)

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

There are 19 measures, including MTTR, response and resolution SLA %, availability %, and power incidents per day. See [docs/dax_measures.md](docs/dax_measures.md).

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
| `docs/` | [Data dictionary](docs/data_dictionary.md), [DAX measures](docs/dax_measures.md) and [requirements brief](docs/requirements_brief.md) |
| `images/` | Dashboard screenshots |
| `scripts/` | Python data generator |
