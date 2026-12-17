# DAX measures

All measures are in the `_Measures` table of the Power BI model, grouped into folders.

## Volume

### Total Incidents

Number of incident tickets, after duplicate tickets are removed.

```DAX
Total Incidents =
COUNTROWS ( fact_incidents_raw )
```

### Open Incidents

Number of incidents whose status is Open.

```DAX
Open Incidents =
CALCULATE ( [Total Incidents], fact_incidents_raw[status] = "Open" )
```

### Service Affecting Incidents

Number of incidents that caused a service outage.

```DAX
Service Affecting Incidents =
CALCULATE ( [Total Incidents], fact_incidents_raw[service_affecting] = TRUE () )
```

### Incidents MoM %

Change in incidents compared with the month before. Use it with a month from dim_date on the visual or filter.

```DAX
Incidents MoM % =
VAR Curr = [Total Incidents]
VAR Prev = CALCULATE ( [Total Incidents], DATEADD ( dim_date[date], -1, MONTH ) )
RETURN
    DIVIDE ( Curr - Prev, Prev )
```

## SLA

### MTTR (hrs)

Mean time to resolve: average hours from opened to resolved. Leaves out open tickets and tickets with invalid dates.

```DAX
MTTR (hrs) =
CALCULATE (
    AVERAGE ( fact_incidents_raw[ResolutionHours] ),
    fact_incidents_raw[IsValid] = TRUE (),
    NOT ISBLANK ( fact_incidents_raw[ResolutionHours] )
)
```

### Avg Response (min)

Average minutes from a ticket being opened to the NOC acknowledging it.

```DAX
Avg Response (min) =
AVERAGE ( fact_incidents_raw[ResponseMinutes] )
```

### Resolution SLA Met

Number of resolved, valid incidents fixed within the resolution target for their priority.

```DAX
Resolution SLA Met =
SUMX (
    FILTER ( fact_incidents_raw, fact_incidents_raw[IsValid] && NOT ISBLANK ( fact_incidents_raw[ResolutionHours] ) ),
    IF ( fact_incidents_raw[ResolutionHours] <= RELATED ( dim_priority[resolution_target_hrs] ), 1, 0 )
)
```

### Resolution SLA %

Share of resolved, valid incidents fixed within the resolution target for their priority.

```DAX
Resolution SLA % =
DIVIDE (
    [Resolution SLA Met],
    CALCULATE (
        [Total Incidents],
        fact_incidents_raw[IsValid] = TRUE (),
        NOT ISBLANK ( fact_incidents_raw[ResolutionHours] )
    )
)
```

### Response SLA %

Share of incidents acknowledged within the response target for their priority.

```DAX
Response SLA % =
DIVIDE (
    SUMX (
        fact_incidents_raw,
        IF ( fact_incidents_raw[ResponseMinutes] <= RELATED ( dim_priority[response_target_min] ), 1, 0 )
    ),
    [Total Incidents]
)
```

## Quality

### RCA Validation %

Share of incidents where the NOC validated the root cause.

```DAX
RCA Validation % =
DIVIDE (
    CALCULATE ( [Total Incidents], fact_incidents_raw[root_cause_validated] = "Y" ),
    [Total Incidents]
)
```

### Reopen Rate %

Share of incidents reopened after they were closed.

```DAX
Reopen Rate % =
DIVIDE ( CALCULATE ( [Total Incidents], fact_incidents_raw[reopened] = "Y" ), [Total Incidents] )
```

## Availability

### Availability %

Share of all site minutes without a service-affecting outage, using 1,440 minutes for each site and day.

```DAX
Availability % =
DIVIDE (
    SUMX ( fact_site_availability_daily, 1440 - fact_site_availability_daily[downtime_min] ),
    COUNTROWS ( fact_site_availability_daily ) * 1440
)
```

### Downtime (hrs)

Total hours of service-affecting outage across the selected sites and days.

```DAX
Downtime (hrs) =
DIVIDE ( SUM ( fact_site_availability_daily[downtime_min] ), 60 )
```

## Power

### Power Incidents

Number of incidents in the Power fault category.

```DAX
Power Incidents =
CALCULATE ( [Total Incidents], dim_fault[fault_category] = "Power" )
```

### Power Incidents per Day

Average number of power incidents per calendar day in the selection. Use it to compare load shedding levels, because some levels have many more days than others.

```DAX
Power Incidents per Day =
DIVIDE ( [Power Incidents], COUNTROWS ( dim_date ) )
```

### Other Incidents per Day

Average number of incidents outside the Power category per calendar day in the selection.

```DAX
Other Incidents per Day =
DIVIDE ( [Total Incidents] - [Power Incidents], COUNTROWS ( dim_date ) )
```

### Power Incidents per Site

Average number of power incidents per site in the selection.

```DAX
Power Incidents per Site =
DIVIDE ( [Power Incidents], COUNTROWS ( dim_site ) )
```

### Avg Load Shedding Index

Average daily load shedding index, from 0 to 6. The index is synthetic, not official Eskom data.

```DAX
Avg Load Shedding Index =
AVERAGE ( dim_date[load_shedding_index] )
```

## Workload

### Incidents per Technician

Assigned incidents divided by the number of technicians in the selection. Leaves out unassigned tickets.

```DAX
Incidents per Technician =
DIVIDE ( CALCULATE ( [Total Incidents], KEEPFILTERS ( fact_incidents_raw[assigned_tech_id] <> "Unassigned" ) ), COUNTROWS ( dim_technician ) )
```
