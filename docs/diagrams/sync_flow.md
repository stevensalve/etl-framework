# Sync Flow

```mermaid
flowchart TD
    Start([Start]) --> CalcWindow[Calculate sync window]
    CalcWindow --> FetchModified[Fetch modified records page]
    FetchModified -->|No rows left| Summary
    FetchModified --> Transform[Transform]
    Transform --> Upsert[Upsert / versioned insert into destination]
    Upsert --> Commit[Commit]
    Commit --> RecordResult[Record batch result]
    RecordResult --> MoreRows{More rows in window?}
    MoreRows -->|Yes| FetchModified
    MoreRows -->|No| Summary[Generate summary]
    Summary --> End([End])
```

Note: there is no record-count `--limit` for sync — the loop continues
until every record inside `--time_in_minutes` has been processed.
