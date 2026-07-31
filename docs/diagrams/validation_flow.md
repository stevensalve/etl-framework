# Validation Flow

```mermaid
flowchart TD
    Start([Start]) --> CalcBoundaries[Calculate date/hour bucket boundaries]
    CalcBoundaries --> CountSource[Count source records in bucket]
    CountSource --> CountDest[Count destination records in bucket]
    CountDest --> CompareCounts{Counts equal?}
    CompareCounts -->|Yes| NextBucket{More buckets?}
    CompareCounts -->|No| CompareKeys[Compare primary key sets]
    CompareKeys --> FindMissing[Find keys missing from destination]
    CompareKeys --> FindDestOnly[Find keys present only in destination]
    FindDestOnly --> ReportOnly[Report destination-only keys - never delete]
    FindMissing --> FetchMissing[Fetch missing source records]
    FetchMissing --> InsertMissing[Insert missing records into destination]
    InsertMissing --> NextBucket
    ReportOnly --> NextBucket
    NextBucket -->|Yes| CountSource
    NextBucket -->|No| Reconcile[Generate reconciliation report]
    Reconcile --> End([End])
```
