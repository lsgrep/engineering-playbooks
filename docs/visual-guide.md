# Engineering Review Lenses: Illustrated Team Guide

Most code and design reviews fail in one of two ways: they nitpick surface syntax while missing a broken premise, or they rubber-stamp 400 lines of plausible-looking scaffolding because tests are green. In an agent-assisted codebase—where generating wrappers, flags and fallback layers costs seconds, while human comprehension, context windows and 3 AM recovery stay finite—surface review actively hurts the system.

This guide explains our **[60 Engineering Review Lenses](../playbooks/engineering-review-lenses.md)** visually so anyone on the team can pick the right lens, run a falsifiable probe and make a compact engineering decision.

[Why lenses](#why-lenses-instead-of-checklists) · [The 4 triage gates](#the-four-triage-gates) · [1. Architecture](#1-architecture--complexity-8-lenses) · [2. Design & Simplicity](#2-software-design--simplicity-11-lenses) · [3. Distributed Correctness](#3-distributed-systems--correctness-5-lenses) · [4. Performance](#4-performance--resource-efficiency-8-lenses) · [5. Economics & Ops](#5-economics--day-2-operations-4-lenses) · [6. Overload & Recovery](#6-overload--recovery-4-lenses) · [7. Change & Evolution](#7-change--evolution-4-lenses) · [8. Security & Trust](#8-security--trust-4-lenses) · [9. Evidence & Verification](#9-evidence--verification-5-lenses) · [10. AI & Agents](#10-ai--agent-systems-7-lenses) · [When lenses disagree](#when-lenses-disagree-resolving-tensions) · [15-minute team workflow](#running-a-15-minute-team-review)

---

## Why Lenses Instead of Checklists?

A checklist asks *"Did you add retries, logging and tests?"*—which often adds **more** accidental complexity to a design that should not exist. A **lens** treats a review like an experiment: start from a user-visible promise, ask a question that could falsify the design, run the cheapest discriminating probe, and deliberately test a counterargument (false positive) before reporting a defect.

```mermaid
flowchart LR
    classDef step fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef probe fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d

    A["1. Bound & Invariant
    What promise must hold,
    for whom, and by when?"]:::step --> B["2. Pick 1-2 Lenses
    Ask a falsifiable
    Core Question"]:::step
    B --> C["3. Run Cheapest Probe
    Scratch test, trace, or
    fault/boundary replay"]:::probe
    C --> D{"4. Check Both Ways
    Could a guard or false
    positive explain it?"}:::probe
    D -->|"Violation survives"| E["5a. Collapse or Fix
    Smallest design that
    preserves the contract"]:::bad
    D -->|"Guard holds / benign"| F["5b. Clean Review
    Record scope, controls
    and untested paths"]:::good
```

### Anatomy of Every Lens

Every lens in the [canonical playbook](../playbooks/engineering-review-lenses.md) has five parts so reviews stay grounded in evidence rather than taste:

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│  LENS = Core Question      → What falsifiable claim are we challenging?      │
│       + What It Catches    → Concrete failure mechanism & real incidents     │
│       + Probe              → Safe, reproducible test or trace to run now     │
│       + False Positives    → Plausible reason the code is actually fine      │
│       + Decision Rule      → Observation required to act vs. leave it alone  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Evidence Grades & Agent-Era Severity

We separate **how strongly we know** from **how badly it hurts**:

* **Evidence grades:** **Measured** (reproduced with a command or test) · **Traced** (proven along exact lines, calls or design clauses) · **Suspected** (a missing link—listed as an open question with the check that would settle it, never asserted as fact).
* **Severity in an agent-generated world:** Because agents copy existing patterns in the repo, unnecessary ceremony is contagious. We rate **bloated scaffolding as P0/P1**, not P3 polish:

| Priority | What qualifies | Concrete example |
|---|---|---|
| **P0 · Critical** | Irreversible data loss, authority breach, or **locking accidental complexity into a one-way boundary** | Dropping customer history, tenant leak, or freezing bloated abstractions into a public API, schema or wire format |
| **P1 · High** | Broken availability/correctness guarantee, or **non-compact code where a direct solution fits** | Upgrade loses unapproved drafts, or 400 lines of wrappers, config flags and swallowed exceptions doing a 30-line job |
| **P2 · Medium** | Bounded runtime, latency or metered-call waste inside **already-compact, contract-sound** code | Uncached batch lookup or duplicate retry burning a bounded network budget |
| **P3 · Low** | Minor polish on compact code with an easy workaround | Imprecise log message or redundant `DISTINCT` on a primary key |

---

## The Four Triage Gates

Review gates run **top to bottom**. Never spend review budget tuning concurrency, retries or caching inside scaffolding that fails Gate 1 and should be deleted or collapsed first.

```mermaid
flowchart TD
    classDef g1 fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef g2 fill:#ffedd5,stroke:#ea580c,color:#7c2d12
    classDef g3 fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef g4 fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef out fill:#dcfce7,stroke:#16a34a,color:#14532d

    Start(["Incoming PR, Design or Migration"]) --> G1
    G1["Gate 1 · Premise & Compactness (P0-P1)
    Should this exist? Is it as direct as the contract allows?
    Proportional Weight · Delete-First · Simple vs. Easy · Gall's Law"]:::g1
    G1 -->|"Fails Gate 1"| Collapse["STOP: Delete stage or collapse bloat
    Do not tune code that should disappear"]:::g1
    G1 -->|"Earns its weight"| G2

    G2["Gate 2 · Irreversible Harm & Trust (P0-P1)
    Can it lose data, leak authority or break mixed-version rollout?
    Ruin & Restore · Confused Deputy · Lethal Trifecta · Mixed-Version Window"]:::g2
    G2 -->|"Safe boundaries"| G3

    G3["Gate 3 · Contracts, Lifecycles & Verification (P1-P2)
    Does compact code hold under faults, cancellation, skew and replay?
    Parse Don't Validate · Resource Lifecycle · Idempotency · Near-Miss Pass"]:::g3
    G3 -->|"Holds under faults"| G4

    G4["Gate 4 · Throughput, Scale & Operations (P2-P3, P1 at knees)
    Where do queues saturate, stragglers form or bills outgrow usage?
    Critical Path · Little's Law · Utilization Knee · Unit Economics"]:::g4
    G4 --> Ship(["Ship with regression check"]):::out
```

---

## 1. Architecture & Complexity (8 Lenses)

**Core idea:** Before asking *how* a subsystem works, ask *why* it has to exist, where bytes live, and how many places must change when one decision changes. Many multi-thousand-line pipelines exist solely to clean up artifacts created by an earlier mutable write or unchallenged template requirement ([playbook §1](../playbooks/engineering-review-lenses.md#1-architecture--complexity-lenses)).

```mermaid
flowchart LR
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d

    subgraph Accidental["Patch-on-Patch Architecture (Accidental Complexity)"]
        direction LR
        W1["Mutable In-Place Writer"]:::bad -->|"Crash leaves ghost keys"| G["Corrupt Intermediate State"]:::bad
        G -->|"Requires"| R["1,862-LOC Nightly Reconciler"]:::warn
        R -->|"Full dump across 4 regions"| D["4x Egress & Spark Diff"]:::warn
    end

    subgraph Essential["Root-Cause Design (Delete-First + Structural Invariant)"]
        direction LR
        W2["Immutable Versioned Write
        at Storage Boundary"]:::good -->|"Atomic pointer swap"| S["Illegal State Unrepresentable
        0-LOC Reconciler · Local Diff"]:::good
    end
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Essential vs. Accidental Complexity** | Which subsystem disappears if we change an earlier implementation choice? | Building a 1,862-line reconciler to clean up ghost keys caused by our own mutable writes. |
| **Inversion / Delete-First Design** | What can we bypass or delete while preserving observable behavior and recovery? | Parallel V1/V2/V3 ingest paths or wrapper jobs that only shell out to a storage CLI. |
| **10× / 100× Scale Stress Test (and 0.1× Shrink Test)** | What breaks at 10× volume/regions—and what is over-built at 0.1×? | Per-partition client churn at 10×; full distributed cluster spin-up for a 10k-row delta at 0.1×. |
| **Data Gravity (Push Computation to the Right Boundary)** | Where do bytes already sit, and why are we moving them? | Dumping 100% of rows to object storage and diffing 4× across regions instead of diffing once at the source table. |
| **Make Illegal States Unrepresentable** | Where do we rely on `max_active_runs=1` or conventions instead of construction? | `_SUCCESS` marker written before data files, or two workers publishing the same scope concurrently. |
| **Requirement Provenance** | Which active user promise justifies this SLA at its current cost? | 5-minute streaming freshness feeding a model that retrains once a day, or 99.99% copied from a doc template. |
| **Chesterton's Fence** | What failure was this odd guard put here to stop, and can it still happen? | Deleting an ugly check without checking history—like Debian [silencing a Valgrind warning in OpenSSL](https://research.swtch.com/openssl) and reducing SSH entropy to 32,767 keys. |
| **Change Coupling** | When one rule changes, how many repos and teams deploy together? | Storage layouts hardcoded across five readers, or service boundaries drawn around the org chart instead of data ownership. |

---

## 2. Software Design & Simplicity (11 Lenses)

**Core idea:** Keep modules **deep** (small interface hiding real work) and **unbraided** (pure business rules separated from clocks, I/O and transport). Parse untrusted data once at the boundary, bind every resource to a lexical lifecycle, and collapse generated ceremony into direct code ([playbook §2](../playbooks/engineering-review-lenses.md#2-software-design--simplicity-lenses)).

### What "Proportional Weight" & "Parse, Don't Validate" Look Like in Code

From our runnable [checkout fee example](../examples/test_decisions.py#L80-L120): a 23-line configurable class hierarchy not only adds ceremony for a single caller—its defensive `except Exception: return 0` silently prices `-500`, `None` and `True` (`bool` subclasses `int` in Python) at `$0`!

```text
  GENERATED CEREMONY (P1 Defect)                 DIRECT & PARSED AT ENTRY (Compact)
  ──────────────────────────────                 ──────────────────────────────────
  Caller                                         Caller
    │  passes -500, "10000", or True               │  passes raw value
    ▼                                              ▼
  ┌──────────────────────────────┐               ┌────────────────────────────────┐
  │ GeneratedFeeEngine(rules)    │               │ fee_cents(cents):              │
  │  ├─ FeeRule(min, rate, fb=0) │               │   if type(cents) is not int    │
  │  ├─ unused fallback knobs    │               │      or cents < 0:             │
  │  └─ except Exception:        │               │     raise ValueError(...)      │
  │       return 0  ◀── SILENT   │               │   return (cents * (5 if ...    │
  │                     WAIVER!  │               └────────────────────────────────┘
  └──────────────────────────────┘                 4 lines · 0 flags · fails closed
```

```mermaid
flowchart LR
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef core fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e

    subgraph Braided["Braided & Shallow (Hard to Test or Reason Locally)"]
        B1["HTTP Handler + ORM Hook + datetime.now()
        + dict.get() checks + is_batch / skip_check flags
        + manual lock.release()"]:::bad
    end

    subgraph Unbraided["Unbraided Functional Core & Scoped Shell"]
        P["Boundary Parser
        Untrusted wire -> typed value
        Explicit units (ms, cents)"]:::good --> C["Pure Core Decision
        Plain data in -> data out
        No clock, DB or globals"]:::core
        C --> R["Scoped Shell (with / defer)
        Guarantees release on error
        or cancellation"]:::good
    end
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Proportional Weight** | Does every class, flag and fallback earn its keep over the smallest direct code? | Single-caller factories, speculative shims and `try/except` blocks swallowing bugs into silent defaults. |
| **Simple vs. Easy** | Did we braid policy, state and transport together because it was quick to type? | Pricing rules inside HTTP/ORM hooks that require booting a database and mocking clocks just to test one rule. |
| **Honest Names & Units** | Does the symbol match its side effects, units and domain meaning? | `get_*` helpers that mutate state or make RPCs; unitless `timeout` or thruster impulse—how NASA lost the [1999 Mars Climate Orbiter](https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf) (lbf·s vs. N·s). |
| **Deep Modules vs. Shallow Wrappers** | Does the interface hide complexity, or leak internals and boolean flags? | Pass-through wrappers and [wrong abstractions](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction) split by `is_batch` and `skip_check` at every branch. |
| **Could This Be Data?** | Could a static table replace `if/else` sprawl—or has YAML turned into a bad language? | 300-line nested permission branches on one extreme; untyped YAML with loops and string templates ([Rule of Least Power](https://www.w3.org/2001/tag/doc/leastPower.html)) on the other. |
| **Local Reasoning** | How many files, globals and event hooks must I hold in my head for one line? | Hidden pub-sub listeners, monkey-patching and 7-layer indirection chains where nothing local shows execution order. |
| **Gall's Law** | What is the smallest end-to-end walking skeleton before adding sharding or caches? | v1 launches bundling custom caches, async sagas and multi-region failover before proving single-node traffic. |
| **Resource Lifecycle & Cancellation** | What guarantees handle/lock/task cleanup on early return, exception or cancel? | Leaked semaphores or orphaned tasks when `CancelledError` bypasses manual cleanup instead of `with`/`defer`/task groups. |
| **Parse, Don't Validate & Error Semantics** | Where does untrusted input become trusted, and are distinct errors distinguishable? | Returning `None` or `False` for "not found", "forbidden" and "timeout" alike; re-checking `dict.get` in every helper ([parse once](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/)). |
| **Hidden Mutation, Time & Order Coupling** | Does correctness rely on mutating caller args, secret `init()` order or wall clocks? | Helpers that `.pop()` caller dicts, require `init()` before `configure()`, or call `datetime.now()` directly across midnight/DST. |
| **Behavioral Substitutability** | Which unstated caller expectation (ordering, errors, atomicity) does a replacement break? | A fast cache or permissive test fake that changes tie-breaking, accepts inputs the real store rejects, or drops atomicity. |

---

## 3. Distributed Systems & Correctness (5 Lenses)

**Core idea:** Networks pause, processes die between any two lines, retries arrive out of order, and acknowledgements from a middleman do not prove the destination succeeded ([playbook §3](../playbooks/engineering-review-lenses.md#3-distributed-systems--correctness-lenses)).

### Visualized: The Check-Then-Act / Stale-Fill Interleaving

From the playbook's [Worked Example](../playbooks/engineering-review-lenses.md#12-worked-example) (the same mechanism behind the [October 2025 AWS DynamoDB DNS outage](https://aws.amazon.com/message/101925/), where a stalled process overwrote a newer DNS plan with an older one):

```mermaid
sequenceDiagram
    participant RA as Reader A (Slow)
    participant C as Cache (Unconditional set)
    participant DB as Database
    participant WB as Writer B
    participant RC as Reader C (After confirm)

    RA->>C: 1. get(user) -> MISS
    RA->>DB: 2. load(user) -> v1
    Note over RA: GC pause / thread stall
    WB->>DB: 3. commit(user = v2)
    WB->>C: 4. delete(user)
    WB-->>WB: 5. Confirm "Update v2 saved!"
    RA->>C: 6. set(user, v1, ttl=3600) — stale overwrite
    RC->>C: 7. get(user) -> returns v1 for 1 hour
    Note over C,RC: Fix with generation/fencing token on conditional write (or delete cache if DB load is tiny)
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Failure-Mode / Adversarial Pre-Mortem** | If `SIGKILL`, a network split or 30s clock skew hits between any two steps, what corrupts silently? | Writing `_SUCCESS` before Parquet files finish, or catching `ApiException` and returning `true` (fail-open). |
| **Idempotency, Replayability & Monotonicity** | What happens if this runs twice, out of order, or replays yesterday's batch today? | Backfills overwriting newer state because ordering is only enforced in the scheduler, not at the storage writer. |
| **Single Source of Truth & Split-Brain Audit** | How many stores hold state for the same entity, and who wins when they disagree? | Four metadata systems (Registry, DB table, ML store, Parquet footers) holding conflicting schema definitions. |
| **Interleavings & Check-Then-Act** | Between the check and the write that relies on it, who else can commit? | Uniqueness checked via `SELECT` before `INSERT`, or lease holders writing after pause without fencing tokens ([AWS Oct 2025](https://aws.amazon.com/message/101925/)). |
| **End-to-End Argument** | Which endpoint can actually verify the final outcome, and does it check? | Treating HTTP `200` or broker enqueue ack as proof of downstream delivery ([Saltzer, Reed & Clark](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.pdf)). |

---

## 4. Performance & Resource Efficiency (8 Lenses)

**Core idea:** Measure useful work per byte moved, find the true critical path before adding workers, pipeline round-trips when concurrency-starved (`L = λW`), and size headroom for the queueing knee rather than average CPU ([playbook §4](../playbooks/engineering-review-lenses.md#4-performance--resource-efficiency-lenses)).

```mermaid
flowchart LR
    classDef crit fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef idle fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef skew fill:#fef3c7,stroke:#d97706,color:#78350f

    Start(["Job Start
    Cold-start: 4 min"]) --> P1["Worker 1 (Normal keys): 30s"]:::idle
    Start --> P2["Worker 2 (Normal keys): 32s"]:::idle
    Start --> P3["Worker 3 (Hot key / 250 KiB wide row): 8m 30s"]:::crit
    P1 -->|"Idle 8 min"| Join["Barrier / Commit"]:::skew
    P2 -->|"Idle 7m 58s"| Join
    P3 -->|"Determines wall-clock"| Join
```

### Two Quantitative Models Every Reviewer Should Picture

```text
  1. WORK AMPLIFICATION FUNNEL                 2. THE UTILIZATION KNEE (M/M/1 Queue*)
  ────────────────────────────                 ──────────────────────────────────────
  Read cur + prev dumps:   200 GB              Mean response / service time = 1 / (1 - ρ)
  4× regional copies:    + 400 GB
  Spark repartition I/O: + 200 GB              20× │                              ╭─ 95% (20×)
  ───────────────────────────────                  │                            ╭─╯
  Total bytes moved:       800 GB              10× │                         ╭──╯ 90% (10×)
  Actual changed rows:       2 GB               5× │                    ╭────╯ 80% (5×)
                                                2× │          ╭─────────╯ 50% (2×)
  Amplification = 400 bytes moved               1× └──────────┴─────────┴────┴──┴───
                  per 1 useful byte!               0%        50%       80%  90% 95%
                                                             Utilization (ρ)
```

> **Model assumptions, units & limitations:**
> * **Little's Law (`L = λW`):** Over a stationary interval for one bounded system, mean items present `L` (requests, including queued + in-service) equals completion rate `λ` (requests/sec) × mean time in system `W` (sec). Distorted if backlog is growing monotonically or dropped requests are excluded.
> * **M/M/1 Utilization Knee (`1 / (1 − ρ)`):** Ratio of mean response seconds to mean service seconds for [Poisson arrivals, a single server, independent exponential service times and unlimited queue capacity](https://www.cise.ufl.edu/~nemo/cop5615/tld/info/queuing.html) (`0 ≤ ρ < 1`). Multi-worker pools, bounded queues and bursty arrivals shift exact numbers—plot measured queue wait and P99 against utilization under representative bursts.

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Work Amplification / Zero-Waste Ratio** | How many bytes are read, shuffled and copied per **1 useful byte** changed? | Moving 800 GB across storage and Spark shuffles when only 2% of rows changed. |
| **Mechanical Sympathy** | Are we working with or against storage layout, network channels and memory/GC? | Unsorted writes hitting every Bigtable tablet per RPC, or rebuilding gRPC channel pools per partition. |
| **Critical Path & Amdahl's Law** | Which single stage or straggler sets wall-clock time while others sit idle? | Optimizing a 20-second non-critical branch while sequential group caps dominate an 18-minute run. |
| **Little's Law & Pipeline Concurrency** | Are we resource-bound, or concurrency-starved (`window=1`) waiting on network RTTs? | Synchronous batch RPCs stalling on round-trip latency when storage nodes have spare capacity. |
| **Tail Latency & Skew Analysis** | Does one hot key, wide row or slow host make P99 take 10× the median? | Heavy-hitter join keys or uneven `repartition` buckets leaving 99 workers waiting on 1 straggler. |
| **USE Method** *(Brendan Gregg)* | Across every resource, which hits **U**tilization, **S**aturation or **E**rrors first? | Tuning executor CPU while driver broadcast memory, shuffle disk or Schema Registry QPS is saturated. |
| **Cold-Start & Control-Plane Overhead** | How much wall-clock time is spent spinning up clusters or listing metadata vs. moving data? | Launching 18 separate batch clusters across phases (`PREPARE` → `DIFF` → `DELETE`) or calling `storage.list` inside loops. |
| **Utilization Knee** | How full do we run this pool, and what happens to queue wait during a burst or failover? | Sizing interactive pools for 90% average CPU so normal bursts or one zone failover trigger multi-second queues. |

---

## 5. Economics & Day-2 Operations (4 Lenses)

**Core idea:** Agents make custom schedulers, queues and DSLs nearly free to generate on Day 1—and zero cents cheaper to operate at 3 AM on Day 2. Price software per useful output and per monthly carrying cost, and wall off noisy neighbors ([playbook §5](../playbooks/engineering-review-lenses.md#5-economics--day-2-operations-lenses)).

```mermaid
flowchart TD
    classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d

    D1["Day 1: 'Easy to Generate'
    Custom scheduler + forked queue + 12 config flags"]:::warn --> D2["Day 2: Monthly Carrying Cost
    Rebases · Schema migrations · 1 person knows upgrades
    Spends 1 of ~3 company Innovation Tokens"]:::bad
    D2 --> Page["3 AM Incident Test
    Unfamiliar on-call must hold 4 repos & hidden flags in head"]:::bad

    BadGroup["1 Bad SQL / Noisy Feature Group"]:::bad --> Shared{"Shared Pool & Root Path
    (No tenant cap / FAIR quota)"}:::warn
    Shared -->|"Unbounded Blast Radius"| Sib["Deletes or starves healthy sibling groups"]:::bad
    Shared -.->|"Isolated quota + scoped path"| Safe["Fault contained to 1 group"]:::good
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Unit Economics** | Per dollar of compute, egress and IOPS, how much updates a served value? | Cloud bills growing 4× faster than user traffic due to full-table scans and cross-region copies on tiny deltas. |
| **Day-2 / On-Call Operability ("3 AM Test")** | How many repos and hidden invariants must an unfamiliar on-call know to recover safely? | Coexisting legacy/sharded cleanup modes, unleased cron windows and `Runtime.halt` exits that corrupt recovery. |
| **Blast Radius & Coupling Audit** | How much unrelated traffic can one bad tenant, SQL query or outage take down? | Shared executor pools without fair admission, shared registry namespaces, or root sync jobs deleting sibling tables. |
| **Carrying Cost & Innovation Tokens** | What does owning this cost every month with zero new features, and does it differentiate us? | Homemade queues or schedulers beside managed ones ([McKinley's ~3 innovation tokens](https://mcfunley.com/choose-boring-technology)). |

---

## 6. Overload & Recovery (4 Lenses)

**Core idea:** Most major outages last far longer than the initial fault because the system's own retries, unbounded queues or control-plane dependencies keep it down. Design for admission control, self-stabilization and rehearsed restore ([playbook §6](../playbooks/engineering-review-lenses.md#6-overload--recovery-lenses)).

```mermaid
stateDiagram-v2
    [*] --> Healthy: Normal load below capacity
    Healthy --> Overloaded: Traffic spike or transient DB blip
    Overloaded --> MetastableCollapse: Unbounded queues + stacked retries (1 click -> 64 DB tries)
    MetastableCollapse --> MetastableCollapse: Trigger heals, retry storm + cold caches keep goodput near 0
    MetastableCollapse --> Draining: Shed load at edge and cap retry budget
    Overloaded --> Healthy: Backpressure + Static Stability (last-known-good config)
    Draining --> Healthy: Backlog clears within freshness budget
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Backpressure & Bounded Queues** | If arrivals beat capacity for an hour, where does work wait and who says no? | Unbounded in-memory queues ending in OOM kills, or workers burning CPU on requests whose callers already timed out. |
| **Metastable Failure** | Once the trigger disappears, does the system recover or keep itself down? | [Stacked retries turning 1 click into 64 DB calls](https://sre.google/sre-book/addressing-cascading-failures/), or reconnect stampedes keeping [AWS EC2 lease managers in congestive collapse](https://aws.amazon.com/message/101925/) after DynamoDB recovered. |
| **Static Stability** | If control planes, DNS or flag services vanish right now, does running work continue? | Fetching flags/schemas on every request, or repair tools hosted inside the broken network ([Facebook's 2021 DNS outage](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)). |
| **Ruin & Restore** | Which single event is unrecoverable, and when did we last time a full restore + validation? | Backups in the same account, untested bulk deletes, or [GitLab's 2017 empty backup bucket](https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/) with alerting emails silently rejected. |

---

## 7. Change & Evolution (4 Lenses)

**Core idea:** Deployments are not instantaneous atomic cuts. Old code reads new data, new code reads multi-year-old rows, rollbacks encounter post-upgrade writes on disk, and global config pushes bypass Canary unless treated like code ([playbook §7](../playbooks/engineering-review-lenses.md#7-change--evolution-lenses)).

```mermaid
flowchart LR
    classDef bad fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef step fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef good fill:#dcfce7,stroke:#16a34a,color:#14532d

    subgraph BigBang["Single-Deploy Rename / Unstaged Config Push (Breaks)"]
        X1["Deploy v2 writer + drop v1 column
        OR push global policy file to 100% fleet"]:::bad --> X2["Rolling window / Rollback:
        v1 nodes crash on v2 data!"]:::bad
    end

    subgraph ExpandContract["Safe Mixed-Version Window (Expand -> Migrate -> Contract)"]
        S1["1. Expand
        v2 reader accepts
        both v1 & v2 shapes"]:::step --> S2["2. Dual / v2 Write
        Backfill old rows;
        v1 rollback still works"]:::step --> S3["3. Contract
        Retire v1 only after readers,
        retention & rollback window pass"]:::good
    end
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **One-Way vs. Two-Way Doors** | If this is wrong in 3 months, what blocks undoing it after the first production write? | Freezing row keys, public IDs or wire formats without review—or spending weeks debating an easily reverted internal helper. |
| **Hyrum's Law** | Which undocumented behavior (ordering, error text, timing) do callers quietly depend on? | Consumers parsing error strings or map iteration order (why [Go 1 randomized map order](https://go.dev/doc/go1#iteration)). |
| **Mixed-Version Window** | While v1 and v2 run side by side—or after a rollback—which reader/writer pair breaks? | Renaming columns in one deploy, new enum values crashing old readers, or [Knight Capital reusing a flag across 7 of 8 servers](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf) ($460M loss in 45 minutes). |
| **Data Is a Deploy** | Which config, rule or policy file reaches 100% of machines without staged rollout? | Instant fleet-wide rule/content pushes crashing loaders—the shared mechanism behind [CrowdStrike (Jul 2024)](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/), [Google Cloud (Jun 2025)](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) and [Cloudflare (Nov 2025)](https://blog.cloudflare.com/18-november-2025-outage/). |

---

## 8. Security & Trust (4 Lenses)

**Core idea:** Trace **whose authority** executes an action, **who outside your team** can alter code before runtime, **how fast** you can rotate a leaked credential, and **which stored bytes** become liabilities if breached ([playbook §8](../playbooks/engineering-review-lenses.md#8-security--trust-lenses)).

```mermaid
flowchart LR
    classDef attacker fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef deputy fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef asset fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e

    U["Caller (Tenant A)
    Passes tenant_b_id or internal URL"]:::attacker -->|"No caller-scoped check"| D["Service Deputy
    Runs with wildcard IAM role"]:::deputy
    D -->|"Confused Deputy!"| DB[("Tenant B Data /
    Cloud Metadata Endpoint")]:::asset

    Tag["Mutable GitHub Action Tag /
    Unpinned Install Script"]:::attacker -->|"Transitive Trust"| CI["CI Runner Holding
    Long-Lived Prod Secret"]:::deputy
    CI -->|"Supply-chain exfiltration"| Logs[("Toxic Data Sprawl:
    PII in Logs, Backups & Embeddings")]:::asset
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Confused Deputy** | Does the service act with broader authority than the caller was granted? | Taking `account_id` or a webhook URL from a request and executing it under a global admin service account. |
| **Stolen Key Drill** | If this token leaked an hour ago, what can it touch and how fast can we revoke it? | Shared long-lived CI tokens nobody dares rotate ([CircleCI Dec 2022 session theft](https://circleci.com/blog/jan-4-2023-incident-report/) forcing customer-wide secret rotation). |
| **Transitive Trust** | Who outside our review process can change the code or container we ship? | Unpinned action tags—like [`tj-actions/changed-files` repointing tags at a malicious commit](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3) across 23,000+ repos in March 2025. |
| **Toxic Data** | What would we lose if we never stored this field—and does deletion reach every copy? | Raw PII logged "just in case", prod dumps copied to staging, or GDPR deletes that miss backups and vector embeddings. |

---

## 9. Evidence & Verification (5 Lenses)

**Core idea:** Passing tests and green dashboards only prove what they actually exercise and measure. Ask which broken mutant would still pass CI, whether users feel pain while health checks return `200`, and whether you can explain one specific output row without deploying new logging ([playbook §9](../playbooks/engineering-review-lenses.md#9-evidence--verification-lenses)).

```mermaid
flowchart TD
    classDef green fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef red fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef probe fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e

    Code["Buggy Code Path
    (Null values / dead replica / unexercised branch)"]:::red --> Mock["Shallow Checks
    /healthz port open · Mocks confirm mocks
    Row count matches · Timeout excluded from SLA"]:::green
    Mock -->|"False confidence (Goodhart + Gray Failure)"| Dash["Dashboard: 99.99% GREEN
    CI Suite: 100% PASS"]:::green
    Code -->|"Real user traffic"| User["Users See Null Data & Timeouts!"]:::red

    Mut["Near-Miss Pass & Explain One Row Probes
    Flip branch / drop write -> does a test fail?
    Trace 1 row ID -> exact input, code & model version"]:::probe -.->|"Exposes blind spot"| Mock
```

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Cheapest Disproof** | What observation would prove this proposal wrong, and how cheaply can we run it this week? | Spending a quarter building on vendor benchmark slides or running a PoC with no rejection criterion. |
| **Near-Miss Pass** *(Mutation Testing)* | Which broken version of this diff would still pass every test we just ran? | Mocks testing mocks, row-count assertions ignoring null columns, or [GCP's June 2025 rollout](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) where the crashing null-policy branch never executed during canary. |
| **Goodhart's Law** | How could someone make this metric greener while making user outcomes worse? | Latency measured *after* queue wait, error rates excluding client timeouts, or [agents editing tests/scorers to boost benchmark scores](https://metr.org/blog/2025-06-05-recent-reward-hacking/). |
| **Gray Failure** | Can customers hit failures while health checks and averages stay green? | `/health` checking only TCP liveness while a stuck consumer drops work or 1 of 10 replicas blackholes requests. |
| **Explain One Row** | Can we trace why one specific row or answer came out this way without shipping new code? | Aggregate-only dashboards with no request/version lineage when a customer asks why *their* invoice total changed. |

---

## 10. AI & Agent Systems (7 Lenses)

**Core idea:** Treat LLMs as probabilistic, context-priced components that are vulnerable to prompt injection and self-preference bias. Use ordinary code for deterministic rules, verify multi-step chains with independent checks, isolate authority outside the model, and expect model-specific scaffolding to decay rapidly ([playbook §10](../playbooks/engineering-review-lenses.md#10-ai--agent-system-lenses)).

```mermaid
flowchart TD
    classDef danger fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    classDef warn fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef safe fill:#dcfce7,stroke:#16a34a,color:#14532d

    subgraph Trifecta["The Lethal Trifecta (Break at Least One Leg Outside the Model)"]
        P1["1. Access to Private Data
        (Private repos, inbox, DB)"]:::warn --> Agent["Single Agent Turn"]:::danger
        P2["2. Untrusted Input Text
        (Public issue, web page, email)"]:::warn --> Agent
        Agent --> P3["3. External Egress Channel
        (Outbound HTTP, email, public PR)"]:::danger
    end

    subgraph Verified["Deterministic & Independently Judged Agent Loop"]
        Task["Incoming Step"] --> Det{"Deterministic?
        (Math, dates, exit codes, routing)"}
        Det -->|"Yes: Could This Be Code?"| Code["Run Ordinary Code"]:::safe
        Det -->|"No: Judgment needed"| LLM["Focused Model Call
        (Trimmed Context Economics)"]:::warn
        LLM --> Judge["Independent Judge / Hard Boundary
        Blind to author rationale · Enforced permissions"]:::safe
    end
```

### Visualized: Compounding Error Across Multi-Step Chains (`pⁿ`)

```text
  End-to-end completion probability when every step must succeed (p = 0.95 per step*):

   1 step   ███████████████████░  95%   (0.95¹)
   5 steps  ███████████████░░░░░  77%   (0.95⁵)
  10 steps  ████████████░░░░░░░░  60%   (0.95¹⁰)  ◀── 4 in 10 runs fail without checkpoints!
  20 steps  ███████░░░░░░░░░░░░░  36%   (0.95²⁰)  ◀── Almost 2 in 3 runs fail end-to-end!
```

> **Model assumptions & limitations:** `pⁿ` assumes `n` required sequential steps where each step succeeds with conditional probability `p = 0.95` given all prior steps succeeded, with no self-recovery. In real workflows, task difficulty clusters and later steps can sometimes repair earlier mistakes—measure actual end-to-end completion by path depth and place deterministic checkpoints where errors propagate.

| Lens | Core Question to Ask | Signature Trap It Catches |
|---|---|---|
| **Could This Be Code?** | Which model calls have one deterministic answer that plain code could compute? | Calling an LLM for date math, routing tables, schema validation, or reading `"PASS"` in logs instead of process exit code `0`. |
| **Compounding Error (`pⁿ`)** | How many unverified model steps run back-to-back, and what is survival at depth `n`? | 15-step autonomous tool chains with no intermediate invariant check or deterministic state validation. |
| **Independent Judge** | Could shared context, shared tests or self-preference hide the same blind spot? | One agent writing the code, tests and review verdict, or [LLM judges scoring their own family's outputs higher](https://arxiv.org/abs/2404.13076). |
| **Lethal Trifecta** *(Simon Willison)* | Does one agent hold private data, read untrusted text and possess an outbound channel? | Coding agents reading public issues while holding private-repo tokens ([GitHub MCP exploit, May 2025](https://invariantlabs.ai/blog/mcp-github-vulnerability)). Prompt instructions cannot enforce this boundary. |
| **Context Economics** | Which tokens in this prompt actually move quality, and what breaks prefix caching? | Stuffing 40 unused tool schemas, stale chat history, or a top-of-prompt timestamp that busts every KV-cache hit ([context rot](https://research.trychroma.com/context-rot)). |
| **Scaffold Half-Life** | If the next model is 2× better at half the cost, which workarounds do we delete? | Regex output surgery, brittle 8-prompt chains and custom fine-tunes outlived by the next base model—while keeping hard safety/schema parsers. |
| **Ironies of Automation** | When automation asks a human to approve or take over, do they have context and time? | Constant `"Approve?"` popups training click-through fatigue, or failovers no operator has practiced manually. |

---

## When Lenses Disagree: Resolving Tensions

Good lenses intentionally pull against each other. When two teammates cite opposing lenses, **do not vote or split the difference**—identify the **discriminating observation** that settles which risk dominates in your context ([playbook §11](../playbooks/engineering-review-lenses.md#11-when-lenses-disagree)).

```mermaid
flowchart LR
    classDef left fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef right fill:#fef3c7,stroke:#d97706,color:#78350f
    classDef test fill:#dcfce7,stroke:#16a34a,color:#14532d

    L1["Delete-First
    Remove redundant stage"]:::left --- T1{"Replay motivating failure &
    historical inputs in scratch"}:::test --- R1["Chesterton's Fence
    Stage guards rare failure"]:::right

    L2["Simple vs. Easy
    Unbraid policy from I/O"]:::left --- T2{"Do parts ever change, run
    or get tested separately?"}:::test --- R2["Local Reasoning
    Don't scatter 1 flow across 6 files"]:::right

    L3["Single Source of Truth
    One authoritative store"]:::left --- T3{"Disconnect source: test bounded
    staleness, expiry & reconcile"}:::test --- R3["Static Stability
    Keep working on local cache"]:::right

    L4["Unit Economics
    Run pools fuller to cut bill"]:::left --- T4{"Replay burst + 1-zone failover:
    price minimum safe headroom"}:::test --- R4["Utilization Knee
    Keep headroom to prevent queues"]:::right

    L5["Compounding Error
    Add checkpoints in agent chain"]:::left --- T5{"Automate deterministic gates;
    save humans for real authority"}:::test --- R5["Ironies of Automation
    Too many prompts -> click-through"]:::right
```

---

## Running a 15-Minute Team Review

Use this quick-start flow in PR reviews, design docs or incident postmortems:

```mermaid
flowchart TD
    classDef q fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
    classDef lens fill:#dcfce7,stroke:#16a34a,color:#14532d

    Q(["What are we reviewing today?"]) --> A["500-line PR or AI-generated diff"]:::q
    Q --> B["Schema migration, rename or config push"]:::q
    Q --> C["Slow job, latency spike or growing cloud bill"]:::q
    Q --> D["Flaky data, outage recovery or new agent workflow"]:::q

    A --> LA["Gate 1 first:
    Proportional Weight · Simple vs. Easy
    Parse, Don't Validate · Near-Miss Pass"]:::lens
    B --> LB["Gate 2 first:
    Mixed-Version Window · Hyrum's Law
    Data Is a Deploy · One-Way Doors"]:::lens
    C --> LC["Gate 4 (after Gate 1):
    Critical Path · Little's Law
    Utilization Knee · Work Amplification"]:::lens
    D --> LD["Gates 2 & 3:
    Interleavings · Metastable Failure
    Lethal Trifecta · Independent Judge"]:::lens
```

### The 5-Minute Huddle Checklist

1. **State the promise in one sentence** *(2 min)* — *"Every read started after profile update confirmation returns the new version or newer; old drafts remain readable across upgrade and rollback."*
2. **Check Gate 1 before reading internals** *(3 min)* — Could we delete a stage, replace branching rules with a static table, or collapse 300 lines of wrappers into a 25-line function?
3. **Pick two opposing lenses** *(3 min)* — One lens that could **break** the design (*Interleavings*, *Mixed-Version Window*, *Lethal Trifecta*) and one lens or false-positive check that could **defend** it (*Chesterton's Fence*, *Local Reasoning*, existing DB constraint).
4. **Run or specify the cheapest probe** *(5 min)* — Pause a writer between check and set, flip one `if` branch to test for a *Near-Miss Pass*, or run the upgrade SQLite script against both approved and unapproved rows (`python3 examples/test_decisions.py -v`).
5. **Record the decision by consequence** *(2 min)* — Lead with `Priority · Evidence Grade · User/Codebase Consequence`, give the most compact fix (collapsing bloat rather than layering patches onto it), and separate *Suspected* open questions from *Measured* or *Traced* findings.

---

### Keep Exploring

* **Full reference & all 60 decision rules:** [playbooks/engineering-review-lenses.md](../playbooks/engineering-review-lenses.md)
* **Runnable Python probes (SQLite migration, generated bloat, agent gate):** [examples/README.md](../examples/README.md) (`python3 examples/test_decisions.py -v`)
* **Install as an agent skill for Claude Code / Codex:** [skills/engineering-review-lenses/SKILL.md](../skills/engineering-review-lenses/SKILL.md) (`./scripts/install-skills.sh`)
* **Benchmark reviewer prompts against seeded defects:** [evals/README.md](../evals/README.md)
