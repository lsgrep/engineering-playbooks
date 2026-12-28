# Engineering Review Lenses & First-Principles Playbook

Generic prompts like *"review this"*, *"improve this"*, or *"optimize performance"* produce surface-level patches because they accept the existing design as a given. Sharp mental models force the analysis to question the **premises** of the system.

This playbook organizes the highest-leverage lenses across **Architecture**, **Correctness**, **Performance**, and **Operations**, with concrete examples grounded in data/Spark/Bigtable pipelines.

---

## 1. Architecture & Complexity Lenses

### Essential vs. Accidental Complexity *(Fred Brooks)*
- **Core Question:** What does the problem inherently require vs. what exists only because of earlier workarounds or tool choices?
- **What it catches:** Subsystems that exist solely to patch failure modes created by another subsystem (e.g., building a 1,862-LOC reconciler to clean up ghost keys caused by in-place mutable writes).

### Inversion / Delete-First Design *(Charlie Munger / 5-Step Algorithm)*
- **Core Question:** If we had to delete 50% of this codebase or cut the pipeline stages in half while keeping the same SLA, what dies first?
- **What it catches:** Redundant stages, coexisting legacy + new engines (`legacy` vs. `slim` diff, V1/V2/V3 ingest), and wrapper jobs (`GcsSyncJob` shelling out to `gsutil`).

### 10× / 100× Scale Stress Test (and 0.1× Shrink Test)
- **Core Question:** What breaks first at 10× data volume, 10× feature groups, or 10× regions? And what looks absurdly over-engineered for a 10k-row feature group?
- **What it catches:** Fixed-overhead waste (per-partition client churn, static rate splitting, full-table scans for tiny deltas).

### Data Gravity (Push Computation to the Right Boundary)
- **Core Question:** Where does the data already live, and where are we moving bytes unnecessarily?
- **What it catches:** Dumping 100% of rows to GCS, copying 4× across regions, and diffing 4× in Spark instead of diffing once in Delta Lake.

### Make Illegal States Unrepresentable *(Structural Invariants > Runtime Guards)*
- **Core Question:** Where are we relying on runtime checks, naming conventions, or external orchestration (`max_active_runs=1`) instead of making the bad state impossible by construction?
- **What it catches:** No scope lease + 5-minute fence skew, concurrent `_SUCCESS` copy, or manually excluding `__row_hash_v2` at 8 separate call sites.

---

## 2. Distributed Systems & Correctness Lenses

### Failure-Mode / Adversarial Pre-Mortem *(Jepsen Lens)*
- **Core Question:** Assume a process is `SIGKILL`ed at any line, a network partition happens mid-batch, or clocks skew by 30 seconds. What silently corrupts data?
- **What it catches:** Partial-success traps (`_SUCCESS` landing before Parquet files), non-atomic multi-step publishes, and silent fail-open paths (`ApiException` returning `true`).

### Idempotency, Replayability & Monotonicity
- **Core Question:** What happens if this job runs twice, out of order, or with yesterday's input after today's succeeded?
- **What it catches:** Older replays overwriting newer features because monotonicity is enforced only in Airflow, not at the storage/writer boundary.

### Single Source of Truth & Split-Brain Audit
- **Core Question:** How many systems hold state about the same entity or schema, and what happens when they disagree?
- **What it catches:** `ml-metadata` vs. Confluent Schema Registry vs. `feature_meta` vs. Parquet schema all holding overlapping definitions of a feature group.

---

## 3. Performance & Resource Efficiency Lenses

### Work Amplification / Zero-Waste Ratio
- **Core Question:** How many bytes are read, serialized, shuffled, copied over the network, and written per **1 useful byte** of final state change?
- **What it catches:** Copying 100% of rows to 4 regions and reading both `cur` and `prev` full dumps when only 2–5% of rows changed, or forcing extra Spark shuffles (`repartition`) on already-encoded Avro payloads.

### Mechanical Sympathy *(Storage, Wire & JVM Layout)*
- **Core Question:** Are we working with or against how Bigtable tablets, Parquet row groups, gRPC channels, and JVM GC actually operate?
- **What it catches:**
  - Unsorted writes spraying across all 32 salt buckets/tablets on every RPC instead of sorting by row key for contiguous tablet locality.
  - Creating/destroying a full `BigtableDataClient` (gRPC channel pool + TLS handshake + Netty threads) per Spark partition instead of reusing one per executor.
  - `DISK_ONLY` persistence forcing disk I/O even when narrow key+hash sets fit in memory.

### Critical Path & Amdahl's Law *(Straggler / Wall-Clock Analysis)*
- **Core Question:** What single stage, group, or partition determines total end-to-end wall-clock time, and why are other workers sitting idle waiting for it?
- **What it catches:** Sequential group execution (`entityConcurrency=1` or missing `FAIR` scheduling), static `RowWritePacer` rate splitting that never redistributes idle quota, and low hard-coded parallelism caps (`MAX_PARALLELISM=4`).

### Little's Law & Pipeline Concurrency *(`Throughput = Concurrency / Latency`)*
- **Core Question:** Are we CPU-bound, network-bound, disk-bound, or **concurrency-starved** waiting on synchronous RTTs?
- **What it catches:** Synchronous `bulkMutateRows` (window=1, stalling on every RPC RTT in `Reconcile`) vs. pipelined async writes (`WINDOW=4` in `BoundedBigtableWriter`), and whether the in-flight window matches Bigtable node capacity.

### Tail Latency & Skew Analysis *(P99 / Hot-Key / Wide-Row Skew)*
- **Core Question:** Does one skewed key, wide row (near 256 KiB), or hot Bigtable tablet node make the 99th-percentile task take 10× longer than the median?
- **What it catches:** Heavy-hitter entity keys in joins, uneven byte distribution across `repartition(writers)`, and hot salt buckets.

### USE Method *(Utilization, Saturation, Errors — Brendan Gregg)*
- **Core Question:** For every resource (driver memory, executor heap/off-heap, shuffle disk, network egress, Bigtable CPU, Schema Registry QPS), which one hits saturation first?
- **What it catches:** Driver OOM risk on broadcast joins, executor GC churn from per-row allocations, and Bigtable CPU spikes during full-refresh or reconcile scans.

### Cold-Start & Control-Plane Overhead
- **Core Question:** How much wall-clock time is spent *not* moving data — cluster spin-up, Dataproc cold starts, GCS `storage.list` calls, Parquet footer probes, and Schema Registry lookups?
- **What it catches:** Launching separate Dataproc batches per reconcile phase (`PREPARE` → 8× `DIFF` → `GUARD` → 8× `DELETE`), or creating/closing `BigtableDataClient` and listing GCS inside per-chunk loops.

---

## 4. Economics & Day-2 Operations Lenses

### Unit Economics *(Cost per Useful Byte / Changed Row)*
- **Core Question:** For every dollar of compute, GCS egress, and Bigtable IOPS spent, what fraction actually changes a served feature value?
- **What it catches:** 4× egress + 4× Spark shuffles for <5% deltas, or expensive full-table scans during reconciliation.

### Day-2 / On-Call Operability *("3 AM Incident Test")*
- **Core Question:** When this pages an on-call engineer who didn't write it, how many repos, flags, and hidden invariants must they hold in their head to recover safely without data loss?
- **What it catches:** Hidden coupling (pinned JAR versions, `LEGACY` vs. 4-phase `SaltShardedCleanup`, no-lease scheduling windows, `Runtime.halt(70)`).

### Blast Radius & Coupling Audit
- **Core Question:** What is the worst damage a single bad feature group, bad SQL change, or transient dependency outage can cause to unrelated groups or regions?
- **What it catches:** Legacy root sync deleting sibling groups, shared executor pools without `FAIR` scheduling, or Schema Registry subject pollution.

---

## 5. Ready-to-Use Prompt Recipes

Pick **2–3 lenses** that match your goal instead of asking *"review and improve X"*:

| Goal | Prompt Template |
|---|---|
| **Architecture Simplification** | *"Review from first principles using **Essential vs. Accidental Complexity**, **Delete-First Design**, and **Data Gravity**: what can be eliminated, merged, or pushed upstream?"* |
| **Reliability & Data Safety** | *"Do an **Adversarial Pre-Mortem** assuming mid-flight `SIGKILL`s, out-of-order replays, and **Split-Brain State** across repos. Where are we relying on runtime guards instead of **Structural Invariants**?"* |
| **Performance & Latency** | *"Audit using **Work Amplification**, **Mechanical Sympathy**, **Critical Path / Amdahl's Law**, and **Little's Law**: where are we moving unnecessary bytes, fighting storage/wire layout, stalling on RTTs, or leaving workers idle?"* |
| **Cost & Resource Efficiency** | *"Apply **Unit Economics** (cost per changed row), **USE Method**, and **Cold-Start Overhead**: which resource saturates first and where is compute/egress wasted?"* |
| **Operability & Maintenance** | *"Apply the **3 AM On-Call Test** and **Blast Radius Audit**: where is operational cognitive load concentrated and how can a single failure spread?"* |
