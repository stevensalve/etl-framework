# High-Level Architecture

```mermaid
flowchart TD
    A[CLI Script] --> B[Configuration]
    B --> C[Job Orchestrator]
    C --> D[Source Connector]
    D --> E[Batch Processor]
    E --> F[Transformation and Mapping]
    F --> G[Destination Connector]
    G --> H[Checkpoint, Logs, and Summary]
```

This shape is identical for every source/destination combination. Only
the concrete connector classes plugged into steps D and G change; the
job orchestration (dump/sync/validation engines in `core/`) never does.
