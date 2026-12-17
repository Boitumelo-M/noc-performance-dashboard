# Requirements brief: NOC Performance Dashboard

*This is a practice brief for a fictional tower company. The users and needs below are assumptions made for this portfolio project, not the results of real stakeholder interviews.*

## Business problem

The network operations centre (NOC) logs thousands of incidents a year across 250 tower sites. Ticket, site and availability data sit in separate files, so it is hard to see where service targets are missed and why.

## Goal

Give the NOC one report that shows performance against targets and leads from a network-wide figure down to the site or ticket behind it.

## Users and needs

| User | Needs to | Report page |
| --- | --- | --- |
| Head of operations | See volumes, SLA results and availability at a glance | Executive overview |
| NOC manager | Find the faults and provinces that cause SLA misses | SLA deep dive |
| Regional maintenance lead | Find the worst sites and see what keeps failing | Site health, Site detail |
| Power and energy planner | See how grid stress and power setup affect faults | Power and load shedding |
| Field operations manager | Compare workload and quality across teams | Team workload |

## Functional requirements

| No. | Requirement |
| --- | --- |
| R1 | Show total incidents, MTTR, resolution SLA, response SLA and availability |
| R2 | Filter by year on every page, and by province, site, priority, team or experience where relevant |
| R3 | Show SLA results by month, priority, fault, province and site |
| R4 | List every site with the lowest availability first |
| R5 | Open one site's details and tickets from another page |
| R6 | Compare incidents per day at each load shedding level, so that rare levels are compared fairly |
| R7 | Compare incidents per technician, so that teams of different sizes are compared fairly |

## Definitions

| Term | Rule |
| --- | --- |
| Resolution SLA | Resolved within 4 hours (P1), 8 hours (P2) or the longer targets set for P3 and P4 in `dim_priority` |
| Response SLA | Acknowledged within the response target for the ticket's priority |
| MTTR | Average hours from opened to resolved, without open tickets or tickets with invalid dates |
| Availability | Share of all site minutes without a service-affecting outage |

## Data rules

- Count each ticket once.
- Leave tickets that were resolved before they were opened out of MTTR and resolution SLA.
- Keep tickets without a technician, and show them separately.
- Use synthetic data only.

## Out of scope

- Live data feeds and alerts
- Performance ratings of individual technicians
- Cost of outages

## Acceptance checks

- The main figures match a separate calculation from the CSV files.
- Every visual responds to the filters on its page.
- Drill through opens Site detail for the chosen site.
