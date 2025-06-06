# ARCHITECT

```mermaid
graph TD
    subgraph "Browser"
        A[TypeScript Frontend: React/Svelte]
        A -- "WebSocket/HTTP Requests" --> B
    end

    subgraph "Server"
        B(Python Backend: FastAPI / WebSockets)
        B -- "Manages" --> C{Simulation State}
        B -- "Reads/Writes" --> D[(SQLite Karma Ledger)]
        B -- "API Calls" --> E((LLM APIs))
    end

    style A fill:#f9f,stroke:#333,stroke-width:2px
    style B fill:#9cf,stroke:#333,stroke-width:2px

```

```mermaid
graph TD
    subgraph "System Services"
        A[Simulation Service] -- Publishes --> MB["Message Bus<br>(e.g., Redis Pub/Sub)"]
        D[Data & Logging Service] -- Subscribes --> MB
    end

    subgraph "Agent Services (Scalable)"
        B1["Agent Instance 1<br>(Model: Gemini)"] -- Pub/Sub --> MB
        B2["Agent Instance 2<br>(Model: Llama)"] -- Pub/Sub --> MB
        B3["Agent Instance N<br>(...)"] -- Pub/Sub --> MB
    end

    subgraph "World Services"
        C[Environment Service] -- Pub/Sub --> MB
        O[Oracle Service] -- Pub/Sub --> MB
    end

    UI((Future UI)) -- Queries --> D
```