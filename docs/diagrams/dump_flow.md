# Dump Flow

```mermaid
flowchart TD
    Start([Start]) --> ValidateConfig[Validate configuration]
    ValidateConfig --> ValidateCli[Validate CLI arguments]
    ValidateCli --> AcquireLock[Acquire lock]
    AcquireLock -->|Lock busy| Exit0([Exit 0: already running])
    AcquireLock -->|Lock acquired| ConnectSource[Connect to source]
    ConnectSource --> ConnectDest[Connect to destination]
    ConnectDest --> StartKey[Determine starting primary key]
    StartKey --> FetchBatch[Fetch batch]
    FetchBatch -->|No rows| Summary
    FetchBatch --> Transform[Transform batch]
    Transform --> InsertBatch[Insert batch]
    InsertBatch --> Commit[Commit]
    Commit --> UpdateCheckpoint[Update checkpoint]
    UpdateCheckpoint --> LimitCheck{Limit reached or source exhausted?}
    LimitCheck -->|No| FetchBatch
    LimitCheck -->|Yes| Summary[Generate summary]
    Summary --> ReleaseLock[Release lock]
    ReleaseLock --> End([End])
```
