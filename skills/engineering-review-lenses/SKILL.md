---
name: engineering-review-lenses
description: >-
  First-principles engineering review playbook across Architecture, Distributed
  Systems Correctness, Performance & Mechanical Sympathy, Day-2 Operations,
  Overload & Recovery, Change & Migration, Security & Trust, Evidence & Testing,
  and AI/Agent Systems. Use when reviewing designs, PRs, migrations, postmortems,
  data/ML pipelines, services, or LLM/agent features where generic
  "review/improve/optimize" feedback would only patch surface symptoms instead
  of questioning system premises.
---

# Engineering Review Lenses

Generic reviews accept the current design as a given and polish local code. Use this skill to interrogate the **premises** of a system using 2–4 targeted mental models matched to the user's goal.

The full catalog is [`playbook.md`](playbook.md), next to this file ([online copy](https://github.com/lsgrep/engineering-playbooks/blob/main/playbooks/engineering-review-lenses.md)). It adds examples and a **Probe** for every lens, a symptom table for choosing lenses, and a table of lenses that pull against each other.

---

## Review Protocol

1. **Select 2–4 lenses** from the matrix below based on the target failure surface (or use the lenses explicitly requested by the user). Avoid dumping all 49 lenses superficially—go deep on the highest-leverage ones. If the need itself is in doubt, start with Requirement Provenance and Delete-First: don't tune a stage that should be removed.
2. **Read the `playbook.md` entry for each selected lens and run its Probe.** Reviews are read-only by default. Run a probe that kills, blocks, revokes, or overloads something only in staging or a scratch copy, and only after the user agrees.
3. **Trace physical reality in the codebase:** Measure or cite exact files, call paths, byte movements, state boundaries, concurrency caps, and failure paths. Never offer generic platitudes.
4. **Separate premise flaws from local bugs:** Lead with structural findings (stages/code that can be deleted, invariants that can be made structural, bytes moved unnecessarily) before tactical tuning.
5. **Quantify leverage where possible:** Estimate work amplification ratio (bytes moved per useful byte changed), critical-path bottleneck, concurrency window vs. RTT, or blast radius.
6. **Grade the evidence:** Mark each finding *Measured* (you ran it), *Traced* (you followed the code and can cite `file:line`), or *Suspected* (name the probe that would settle it).
7. **Argue the other side:** Before reporting a top finding, check it against the opposing lens in section 10 of the playbook.
8. **Report an empty lens as empty:** Say what you checked, and first show that the probe catches a case you know is bad. A broken search also returns nothing. Never stretch a lens to fill the report.

---

## Lens Selection Matrix

### 1. Architecture & Complexity
- **Essential vs. Accidental Complexity *(Brooks)*:** What does the problem inherently require vs. subsystems built solely to clean up failure modes created by another subsystem?
- **Inversion / Delete-First Design *(Munger / 5-Step)*:** If we had to delete 50% of the code or cut stages in half at the same SLA, what dies first? (Legacy/new dual engines, thin shell wrappers, redundant hops.)
- **10× / 100× Scale & 0.1× Shrink Stress Test:** What breaks first at 10× volume/entities/regions, and what fixed overhead is absurdly wasteful for a tiny workload?
- **Data Gravity:** Where does data already live, and where are bytes copied/diffed N times downstream instead of once upstream?
- **Make Illegal States Unrepresentable:** Where do we rely on runtime guards, naming conventions, or external scheduler locks (`max_active_runs=1`) instead of structural invariants/fencing tokens?
- **Requirement Provenance *(5-Step Algorithm, Step 1)*:** Which person or measurement asked for this requirement, and would they still ask for it at today's price?
- **Chesterton's Fence:** What was this odd code put here to prevent, and can that still happen?
- **Change Coupling *(Parnas / Conway)*:** When one decision changes, how many modules, repos, and teams have to change with it?

### 2. Distributed Systems & Correctness
- **Adversarial Pre-Mortem *(Jepsen Lens)*:** Assume `SIGKILL` at any line, mid-batch network partition, or 30s clock skew. What lands partial state (e.g., `_SUCCESS` before data) or fails open silently?
- **Idempotency, Replayability & Monotonicity:** What happens on duplicate execution, out-of-order runs, or yesterday's replay running after today's succeeded? Is monotonicity enforced at the storage boundary?
- **Single Source of Truth & Split-Brain Audit:** How many stores/registries hold overlapping metadata or state for the same entity, and what happens when they diverge?
- **Interleavings & Check-Then-Act:** Between the check and the write that relies on it, what else can run? (Read-modify-write without a version, expired leases, stale cache refills.)
- **End-to-End Argument *(Saltzer, Reed & Clark)*:** Which end point can actually tell that the job was done right, and does it check?

### 3. Performance & Resource Efficiency
- **Work Amplification / Zero-Waste Ratio:** How many bytes are read, serialized, shuffled, transferred, and written per **1 useful byte** of state change?
- **Mechanical Sympathy:** Are we working with or against storage/wire/runtime physics (tablet/row-key locality, Parquet row groups, gRPC channel/client reuse per executor vs. per partition, heap/GC layout)?
- **Critical Path & Amdahl's Law:** Which single stage, straggler group, static rate split, or hard-coded cap (`MAX_PARALLELISM`) dictates wall-clock time while workers sit idle?
- **Little's Law (`Throughput = Concurrency / Latency`):** Is the path CPU/disk/network-bound, or concurrency-starved waiting on synchronous RPC RTTs (`window=1` vs. pipelined async in-flight windows)?
- **Tail Latency & Skew:** Do heavy-hitter keys, wide rows, or hot salt buckets/partitions cause P99 tasks to take 10× the median?
- **USE Method *(Utilization, Saturation, Errors)*:** Across driver memory, executor heap/off-heap, shuffle disk, egress, storage CPU, and registry QPS—which resource saturates first?
- **Cold-Start & Control-Plane Overhead:** How much wall-clock time is spent *not* moving data (cluster spin-up, per-phase batch launches, repeated object-store `list` calls, client teardown loops)?
- **Utilization Knee *(Queueing Theory)*:** How full do we run this, and what does waiting cost at that level?

### 4. Economics & Day-2 Operations
- **Unit Economics:** Dollar of compute, egress, and IOPS spent per actually changed served value.
- **3 AM On-Call Test:** How many repos, flags, and undocumented invariants must an unfamiliar engineer hold in their head during an incident to recover without data loss?
- **Blast Radius & Coupling Audit:** How far can one bad entity, bad query, or transient dependency outage spread to unrelated tenants, groups, or regions?
- **Carrying Cost & Innovation Tokens *(McKinley)*:** What does this cost every month if nobody adds a feature, and does owning it set us apart?

### 5. Overload & Recovery
- **Backpressure & Bounded Queues:** If input beats capacity for an hour, where does the extra work wait, and who says no?
- **Metastable Failure *(Bronson et al.)*:** Once the trigger is gone, does the system recover by itself, or does its own load (retries, cold caches, backlog) keep it down?
- **Static Stability *(AWS)*:** If every control plane and config service disappeared now, would the work already running keep running?
- **Ruin & Restore *(Ergodicity)*:** Which single event could we not come back from, and when did we last prove that we can?

### 6. Change & Evolution
- **One-Way vs. Two-Way Doors *(Bezos)*:** If this turns out wrong in three months, what does it cost to undo, and what stops us?
- **Hyrum's Law:** What do callers rely on that we never promised? (Order, error text, timing, internal tables.)
- **Mixed-Version Window *(Expand / Contract)*:** While old and new versions run side by side, which pair of them breaks, including after a rollback?
- **Data Is a Deploy:** Which data or config change reaches every machine without the tests and staged rollout that a code change gets?

### 7. Security & Trust
- **Confused Deputy *(Hardy)*:** Whose authority does this code act with: the caller's, or its own?
- **Stolen Key Drill *(Assume Breach)*:** If this credential leaked an hour ago, what can its holder do, and how fast would we notice and revoke it?
- **Transitive Trust *(Thompson)*:** Who can change what we run without any of us reviewing it? (Movable tags, install scripts, self-updating tools.)
- **Toxic Data *(Schneier)*:** What would we lose if we had never stored this?

### 8. Evidence & Verification
- **Cheapest Disproof *(Popper)*:** What result would prove this design wrong, and what is the cheapest way to get it this week?
- **Near-Miss Pass *(Mutation Testing)*:** Which broken version of this change would still pass every check we have?
- **Goodhart's Law:** If someone (or some agent) optimized only this number, what could they break while it stays green?
- **Gray Failure *(Huang et al.)*:** Who notices this failure first: the component, its health check, or the user?
- **Explain One Row *(Observability)*:** Can we say why one specific row, request, or answer came out the way it did, without shipping new code?

### 9. AI & Agent Systems
- **Could This Be Code?:** Which of these model calls has one right answer that ordinary code could compute?
- **Compounding Error:** How many steps run between checks, and what is the success rate at that depth? (0.95¹⁰ ≈ 60%.)
- **Independent Judge *(Self-Preference Bias)*:** What does the reviewer share with the author: the model, the context, the tests, or the wish to be done?
- **Lethal Trifecta *(Willison)*:** Does any one agent hold private data, read untrusted text, and have a way to send data out?
- **Context Economics:** What does the model need to see for this step, and what else are we paying it to read?
- **Scaffold Half-Life *(The Bitter Lesson)*:** If the next model is twice as good at half the price, which parts of this would we delete?
- **Ironies of Automation *(Bainbridge)*:** When the automation hands back control, does the person have the context, the practice, and the time to take it?

---

## Output Format

Structure reviews cleanly around findings rather than lens checklists:

1. **Premise & Architecture Verdict** (2–4 sentences summarizing the dominant structural bottleneck or risk)
2. **High-Leverage Findings** (ordered by impact; each tagged with the lens that exposed it, its evidence grade, concrete `file:line` evidence, failure/waste mechanism, structural fix, and what would prove it wrong)
3. **Delete / Simplify Candidates** (code, stages, flags, or copies that can be removed outright)
