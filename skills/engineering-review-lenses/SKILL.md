---
name: engineering-review-lenses
description: >-
  First-principles engineering review playbook across Architecture, Distributed
  Systems Correctness, Performance & Mechanical Sympathy, and Day-2 Operations.
  Use when reviewing designs, PRs, data/ML pipelines, or services where generic
  "review/improve/optimize" feedback would only patch surface symptoms instead
  of questioning system premises.
---

# Engineering Review Lenses

Generic reviews accept the current design as a given and polish local code. Use this skill to interrogate the **premises** of a system using 2–4 targeted mental models matched to the user's goal.

For the full reference catalog and concrete pipeline examples, read [`playbook.md`](playbook.md), next to this file ([online copy](https://github.com/lsgrep/engineering-playbooks/blob/main/playbooks/engineering-review-lenses.md)).

---

## Review Protocol

1. **Select 2–4 lenses** from the matrix below based on the target failure surface (or use the lenses explicitly requested by the user). Avoid dumping all 18 lenses superficially—go deep on the highest-leverage ones.
2. **Trace physical reality in the codebase:** Measure or cite exact files, call paths, byte movements, state boundaries, concurrency caps, and failure paths. Never offer generic platitudes.
3. **Separate premise flaws from local bugs:** Lead with structural findings (stages/code that can be deleted, invariants that can be made structural, bytes moved unnecessarily) before tactical tuning.
4. **Quantify leverage where possible:** Estimate work amplification ratio (bytes moved per useful byte changed), critical-path bottleneck, concurrency window vs. RTT, or blast radius.

---

## Lens Selection Matrix

### 1. Architecture & Complexity
- **Essential vs. Accidental Complexity *(Brooks)*:** What does the problem inherently require vs. subsystems built solely to clean up failure modes created by another subsystem?
- **Inversion / Delete-First Design *(Munger / 5-Step)*:** If we had to delete 50% of the code or cut stages in half at the same SLA, what dies first? (Legacy/new dual engines, thin shell wrappers, redundant hops.)
- **10× / 100× Scale & 0.1× Shrink Stress Test:** What breaks first at 10× volume/entities/regions, and what fixed overhead is absurdly wasteful for a tiny workload?
- **Data Gravity:** Where does data already live, and where are bytes copied/diffed N times downstream instead of once upstream?
- **Make Illegal States Unrepresentable:** Where do we rely on runtime guards, naming conventions, or external scheduler locks (`max_active_runs=1`) instead of structural invariants/fencing tokens?

### 2. Distributed Systems & Correctness
- **Adversarial Pre-Mortem *(Jepsen Lens)*:** Assume `SIGKILL` at any line, mid-batch network partition, or 30s clock skew. What lands partial state (e.g., `_SUCCESS` before data) or fails open silently?
- **Idempotency, Replayability & Monotonicity:** What happens on duplicate execution, out-of-order runs, or yesterday's replay running after today's succeeded? Is monotonicity enforced at the storage boundary?
- **Single Source of Truth & Split-Brain Audit:** How many stores/registries hold overlapping metadata or state for the same entity, and what happens when they diverge?

### 3. Performance & Resource Efficiency
- **Work Amplification / Zero-Waste Ratio:** How many bytes are read, serialized, shuffled, transferred, and written per **1 useful byte** of state change?
- **Mechanical Sympathy:** Are we working with or against storage/wire/runtime physics (tablet/row-key locality, Parquet row groups, gRPC channel/client reuse per executor vs. per partition, heap/GC layout)?
- **Critical Path & Amdahl's Law:** Which single stage, straggler group, static rate split, or hard-coded cap (`MAX_PARALLELISM`) dictates wall-clock time while workers sit idle?
- **Little's Law (`Throughput = Concurrency / Latency`):** Is the path CPU/disk/network-bound, or concurrency-starved waiting on synchronous RPC RTTs (`window=1` vs. pipelined async in-flight windows)?
- **Tail Latency & Skew:** Do heavy-hitter keys, wide rows, or hot salt buckets/partitions cause P99 tasks to take 10× the median?
- **USE Method *(Utilization, Saturation, Errors)*:** Across driver memory, executor heap/off-heap, shuffle disk, egress, storage CPU, and registry QPS—which resource saturates first?
- **Cold-Start & Control-Plane Overhead:** How much wall-clock time is spent *not* moving data (cluster spin-up, per-phase batch launches, repeated object-store `list` calls, client teardown loops)?

### 4. Economics & Day-2 Operations
- **Unit Economics:** Dollar of compute, egress, and IOPS spent per actually changed served value.
- **3 AM On-Call Test:** How many repos, flags, and undocumented invariants must an unfamiliar engineer hold in their head during an incident to recover without data loss?
- **Blast Radius & Coupling Audit:** How far can one bad entity, bad query, or transient dependency outage spread to unrelated tenants, groups, or regions?

---

## Output Format

Structure reviews cleanly around findings rather than lens checklists:

1. **Premise & Architecture Verdict** (2–4 sentences summarizing the dominant structural bottleneck or risk)
2. **High-Leverage Findings** (ordered by impact; each tagged with the lens that exposed it, concrete `file:line` evidence, failure/waste mechanism, and structural fix)
3. **Delete / Simplify Candidates** (code, stages, flags, or copies that can be removed outright)
