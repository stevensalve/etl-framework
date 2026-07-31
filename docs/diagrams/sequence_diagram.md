# Sequence Diagram (generic across all migration pairs)

```mermaid
sequenceDiagram
    actor User
    participant CLI as CLI Script
    participant Config as Configuration
    participant Lock as Lock Manager
    participant Source as Source Connector
    participant Batch as Batch Processor
    participant Dest as Destination Connector
    participant Checkpoint as Checkpoint Manager
    participant Log as Logger

    User->>CLI: run with arguments
    CLI->>Log: job started
    CLI->>Config: load settings
    Config-->>CLI: validated configuration
    CLI->>Lock: acquire lock
    Lock-->>CLI: lock acquired
    CLI->>Source: connect
    CLI->>Dest: connect
    loop until limit reached / window exhausted
        CLI->>Source: fetch batch
        Source-->>CLI: rows
        CLI->>Batch: transform + chunk
        Batch->>Dest: insert/upsert batch
        Dest-->>Batch: rows written
        CLI->>Checkpoint: update checkpoint
        CLI->>Log: batch completed
    end
    CLI->>Log: final execution summary
    CLI->>Lock: release lock
    CLI-->>User: exit code
```
