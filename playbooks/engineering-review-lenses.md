# Engineering Review Lenses & First-Principles Playbook

Generic prompts like *"review this"*, *"improve this"*, or *"optimize performance"* produce surface-level patches because they accept the existing design as a given. Sharp mental models force the analysis to question the **premises** of the system.

This playbook organizes the highest-leverage lenses across **Architecture**, **Correctness**, **Performance**, **Operations**, **Recovery**, **Change**, **Security**, **Evidence**, and **AI Systems**. Examples come from data/Spark/Bigtable pipelines and from public incidents, linked to the original reports.

Every lens has three parts:

- **Core Question:** the premise it attacks.
- **What it catches:** the failures it tends to find.
- **Probe:** the cheapest check that turns the question into evidence.

---

## How to Use It

1. **Pick 2–3 lenses** from the table below, not all of them. Add one that pulls the other way (see [When Lenses Disagree](#10-when-lenses-disagree)).
2. **Question the need before the speed.** Run Requirement Provenance and Delete-First before any performance lens, so you don't tune a stage you're about to remove.
3. **Run the probe before writing the finding.** Mark each finding *Measured* (you ran it), *Traced* (you followed the code and can cite `file:line`), or *Suspected* (the probe still has to run). Probes that kill, block, revoke, or overload something belong in staging or a scratch copy.
4. **Accept an empty result, but prove the probe works.** Point it at a case you know is bad. If it misses that one too, the probe is broken, and the code isn't cleared. Never stretch a lens to fill a report.

### Start Here: Pick by Symptom

| What you see | Start with |
|---|---|
| It's slow, and nobody knows why | Critical Path (§3), Work Amplification (§3), Little's Law (§3) |
| Adding workers doesn't help | Little's Law (§3), Critical Path (§3), Tail Latency & Skew (§3) |
| Latency jumps when it gets busy | Utilization Knee (§3), USE Method (§3), Backpressure (§5) |
| The bill grows faster than usage | Unit Economics (§4), Work Amplification (§3), Carrying Cost (§4) |
| The data is wrong, but only sometimes | Interleavings (§2), Idempotency (§2), Single Source of Truth (§2) |
| Dashboards are green, users complain | Gray Failure (§8), Goodhart's Law (§8), End-to-End Argument (§2) |
| Nobody can explain a strange result | Explain One Row (§8), Single Source of Truth (§2), End-to-End Argument (§2) |
| Tests pass, bugs still ship | Near-Miss Pass (§8), Independent Judge (§9), Mixed-Version Window (§6) |
| One small fault took everything down | Blast Radius (§4), Data Is a Deploy (§6), Metastable Failure (§5) |
| Recovery took longer than the fault | Metastable Failure (§5), Static Stability (§5), Ruin & Restore (§5) |
| Every change touches five repos | Change Coupling (§1), Single Source of Truth (§2), Data Gravity (§1) |
| Nobody dares to touch it | Chesterton's Fence (§1), 3 AM Incident Test (§4), Change Coupling (§1) |
| You're about to build something new | Requirement Provenance (§1), One-Way vs. Two-Way Doors (§6), Cheapest Disproof (§8) |
| You're about to migrate or rename | Mixed-Version Window (§6), Hyrum's Law (§6), One-Way vs. Two-Way Doors (§6) |
| You're adding a vendor, package, or token | Transitive Trust (§7), Stolen Key Drill (§7), Carrying Cost (§4) |
| You store data about people | Toxic Data (§7), Confused Deputy (§7), Ruin & Restore (§5) |
| Token spend keeps climbing | Context Economics (§9), Could This Be Code? (§9), Scaffold Half-Life (§9) |
| A model or agent makes decisions | Could This Be Code? (§9), Compounding Error (§9), Lethal Trifecta (§9) |
| People approve what agents do | Ironies of Automation (§9), Independent Judge (§9), One-Way vs. Two-Way Doors (§6) |

---

## 1. Architecture & Complexity Lenses

### Essential vs. Accidental Complexity *(Fred Brooks)*
- **Core Question:** What does the problem inherently require vs. what exists only because of earlier workarounds or tool choices?
- **What it catches:** Subsystems that exist solely to patch failure modes created by another subsystem (e.g., building a 1,862-LOC reconciler to clean up ghost keys caused by in-place mutable writes).
- **Probe:** For each subsystem, name the failure it handles, then the component that causes that failure. If you own both, the pair is accidental.

### Inversion / Delete-First Design *(Charlie Munger / 5-Step Algorithm)*
- **Core Question:** If we had to delete 50% of this codebase or cut the pipeline stages in half while keeping the same SLA, what dies first?
- **What it catches:** Redundant stages, coexisting legacy + new engines (`legacy` vs. `slim` diff, V1/V2/V3 ingest), and wrapper jobs (`GcsSyncJob` shelling out to `gsutil`).
- **Probe:** Rank the stages by how much they change the final output. Skip the lowest one in a shadow run and diff the result.

### 10× / 100× Scale Stress Test (and 0.1× Shrink Test)
- **Core Question:** What breaks first at 10× data volume, 10× feature groups, or 10× regions? And what looks absurdly over-engineered for a 10k-row feature group?
- **What it catches:** Fixed-overhead waste (per-partition client churn, static rate splitting, full-table scans for tiny deltas).
- **Probe:** Write each cost as `fixed + rate × N` and fill it in at 0.1×, 1×, 10×, and 100×. Whatever dominates at either end is the finding.

### Data Gravity (Push Computation to the Right Boundary)
- **Core Question:** Where does the data already live, and where are we moving bytes unnecessarily?
- **What it catches:** Dumping 100% of rows to GCS, copying 4× across regions, and diffing 4× in Spark instead of diffing once in Delta Lake.
- **Probe:** Follow one row from source to serving and count every copy, network hop, and re-serialization.

### Make Illegal States Unrepresentable *(Structural Invariants > Runtime Guards)*
- **Core Question:** Where are we relying on runtime checks, naming conventions, or external orchestration (`max_active_runs=1`) instead of making the bad state impossible by construction?
- **What it catches:** No scope lease + 5-minute fence skew, concurrent `_SUCCESS` copy, or manually excluding `__row_hash_v2` at 8 separate call sites.
- **Probe:** Search comments and runbooks for "must", "never", "always", and "don't forget". Each hit that no type, constraint, or test backs up is an invariant that only people enforce.

### Requirement Provenance *(5-Step Algorithm, Step 1)*
- **Core Question:** Which person or measurement asked for this requirement, and would they still ask for it at today's price?
- **What it catches:** A 5-minute freshness target feeding a model that retrains daily, 99.99% availability copied from a template, or support for a region or client that has since been retired.
- **Probe:** Write a name (a person, not a department), a date, and a monthly cost next to each requirement. Propose dropping any you can't fill in.

### Chesterton's Fence *(G. K. Chesterton)*
- **Core Question:** What was this put here to prevent, and can that still happen?
- **What it catches:** Odd code that is holding something up, such as a `sleep` that hides a race or a "duplicate" read that forces consistency. Debian [silenced a Valgrind warning in OpenSSL](https://research.swtch.com/openssl), and for 20 months its `ssh-keygen` could produce only 32,767 different keys of each type and size.
- **Probe:** Run `git blame` on the odd line, then read the commit, ticket, and test that came with it. If an hour turns up no reason, remove it behind a switch you can flip back.

### Change Coupling *(David Parnas / Melvin Conway)*
- **Core Question:** When one decision changes, how many modules, repos, and teams have to change with it?
- **What it catches:** A storage format known to five readers, wrappers that pass every option through, two services that always deploy together, and boundaries that follow the org chart instead of the data.
- **Probe:** From git history, count which files changed together in the last 300 commits, leaving out tests and generated files. Pairs that keep moving together across a boundary share a hidden decision. Give it one owner.

---

## 2. Distributed Systems & Correctness Lenses

### Failure-Mode / Adversarial Pre-Mortem *(Jepsen Lens)*
- **Core Question:** Assume a process is `SIGKILL`ed at any line, a network partition happens mid-batch, or clocks skew by 30 seconds. What silently corrupts data?
- **What it catches:** Partial-success traps (`_SUCCESS` landing before Parquet files), non-atomic multi-step publishes, and silent fail-open paths (`ApiException` returning `true`).
- **Probe:** List the writes of one publish in order. Put a `SIGKILL` between each pair, then write down what a reader sees and what the next run does.

### Idempotency, Replayability & Monotonicity
- **Core Question:** What happens if this job runs twice, out of order, or with yesterday's input after today's succeeded?
- **What it catches:** Older replays overwriting newer features because monotonicity is enforced only in Airflow, not at the storage/writer boundary.
- **Probe:** In a scratch environment, run the job twice on the same input, then run yesterday's input after today's. Diff the stored output each time.

### Single Source of Truth & Split-Brain Audit
- **Core Question:** How many systems hold state about the same entity or schema, and what happens when they disagree?
- **What it catches:** `ml-metadata` vs. Confluent Schema Registry vs. `feature_meta` vs. Parquet schema all holding overlapping definitions of a feature group.
- **Probe:** For each shared fact, list every store that holds it, the declared winner, and the code that enforces it. No enforcing code means no winner.

### Interleavings & Check-Then-Act *(Fencing Tokens, Martin Kleppmann)*
- **Core Question:** Between the check and the write that relies on it, what else can run?
- **What it catches:** Read-modify-write with no version check, uniqueness enforced by a `SELECT`, or a lease that expires while its holder is paused. In October 2025 an AWS process checked that its DNS plan was the newest, stalled, then [overwrote a newer plan with its old one](https://aws.amazon.com/message/101925/). Cleanup deleted that old plan and left DynamoDB's us-east-1 endpoint with no addresses.
- **Probe:** Insert a long pause between each check and its write, then run a second writer through the gap. The fix belongs in the store: compare-and-set, a unique constraint, or a fencing token.

### End-to-End Argument *(Saltzer, Reed & Clark)*
- **Core Question:** Which end point can actually tell that the job was done right, and does it check?
- **What it catches:** Reading a lower layer's success as your own: `200 OK` as delivered, `_SUCCESS` as complete, "exactly-once" in the broker as applied once. In the paper's own case every network hop had a checksum, yet [a gateway swapped bytes in memory](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.pdf) and corrupted operating system source files.
- **Probe:** Read a sample back from the place users read from and compare it with the source. If no job does that today, correctness is an assumption.

---

## 3. Performance & Resource Efficiency Lenses

### Work Amplification / Zero-Waste Ratio
- **Core Question:** How many bytes are read, serialized, shuffled, copied over the network, and written per **1 useful byte** of final state change?
- **What it catches:** Copying 100% of rows to 4 regions and reading both `cur` and `prev` full dumps when only 2–5% of rows changed, or forcing extra Spark shuffles (`repartition`) on already-encoded Avro payloads.
- **Probe:** For one run, add up the bytes read, shuffled, copied, and written, then divide by the bytes that changed in the final state. Lead the finding with that ratio.

### Mechanical Sympathy *(Storage, Wire & JVM Layout)*
- **Core Question:** Are we working with or against how Bigtable tablets, Parquet row groups, gRPC channels, and JVM GC actually operate?
- **What it catches:**
  - Unsorted writes spraying across all 32 salt buckets/tablets on every RPC instead of sorting by row key for contiguous tablet locality.
  - Creating/destroying a full `BigtableDataClient` (gRPC channel pool + TLS handshake + Netty threads) per Spark partition instead of reusing one per executor.
  - `DISK_ONLY` persistence forcing disk I/O even when narrow key+hash sets fit in memory.
- **Probe:** Profile one typical task and split its time into setup, waiting, encoding, and useful I/O. Start with the largest share that isn't useful I/O.

### Critical Path & Amdahl's Law *(Straggler / Wall-Clock Analysis)*
- **Core Question:** What single stage, group, or partition determines total end-to-end wall-clock time, and why are other workers sitting idle waiting for it?
- **What it catches:** Sequential group execution (`entityConcurrency=1` or missing `FAIR` scheduling), static `RowWritePacer` rate splitting that never redistributes idle quota, and low hard-coded parallelism caps (`MAX_PARALLELISM=4`).
- **Probe:** Draw the last run as a timeline and mark the longest dependent chain. Recompute the total with each stage on it at zero seconds: that is the most any fix there can save.

### Little's Law & Pipeline Concurrency *(`Throughput = Concurrency / Latency`)*
- **Core Question:** Are we CPU-bound, network-bound, disk-bound, or **concurrency-starved** waiting on synchronous RTTs?
- **What it catches:** Synchronous `bulkMutateRows` (window=1, stalling on every RPC RTT in `Reconcile`) vs. pipelined async writes (`WINDOW=4` in `BoundedBigtableWriter`), and whether the in-flight window matches Bigtable node capacity.
- **Probe:** Double the in-flight window for one run. Throughput up at the same RTT means you were concurrency-starved. RTT up at the same throughput means the resource was already full.

### Tail Latency & Skew Analysis *(P99 / Hot-Key / Wide-Row Skew)*
- **Core Question:** Does one skewed key, wide row (near 256 KiB), or hot Bigtable tablet node make the 99th-percentile task take 10× longer than the median?
- **What it catches:** Heavy-hitter entity keys in joins, uneven byte distribution across `repartition(writers)`, and hot salt buckets.
- **Probe:** Compare max to median for task time and for bytes per task. If the slowest tasks also carry the most bytes, it's key skew. If not, look at the node or tablet they hit.

### USE Method *(Utilization, Saturation, Errors — Brendan Gregg)*
- **Core Question:** For every resource (driver memory, executor heap/off-heap, shuffle disk, network egress, Bigtable CPU, Schema Registry QPS), which one hits saturation first?
- **What it catches:** Driver OOM risk on broadcast joins, executor GC churn from per-row allocations, and Bigtable CPU spikes during full-refresh or reconcile scans.
- **Probe:** Fill in a table with one row per resource and columns for utilization, saturation, and errors. An empty cell is also a finding: nobody would see that resource fill up.

### Cold-Start & Control-Plane Overhead
- **Core Question:** How much wall-clock time is spent *not* moving data — cluster spin-up, Dataproc cold starts, GCS `storage.list` calls, Parquet footer probes, and Schema Registry lookups?
- **What it catches:** Launching separate Dataproc batches per reconcile phase (`PREPARE` → 8× `DIFF` → `GUARD` → 8× `DELETE`), or creating/closing `BigtableDataClient` and listing GCS inside per-chunk loops.
- **Probe:** Run the job on an empty delta. Whatever time it takes is overhead.

### Utilization Knee *(Queueing Theory)*
- **Core Question:** How full do we run this, and what does waiting cost at that level?
- **What it catches:** Interactive traffic on a pool sized for 90% CPU, autoscaling that starts after the queue has formed, or batch and online work sharing one node pool. For one server with random arrivals, average response time is 2× the service time at 50% busy, 5× at 80%, 10× at 90%, and 20× at 95%.
- **Probe:** Plot P99 latency against utilization from last week's metrics. Find where the curve bends, and set autoscaling and alerts below that point.

---

## 4. Economics & Day-2 Operations Lenses

### Unit Economics *(Cost per Useful Byte / Changed Row)*
- **Core Question:** For every dollar of compute, GCS egress, and Bigtable IOPS spent, what fraction actually changes a served feature value?
- **What it catches:** 4× egress + 4× Spark shuffles for <5% deltas, or expensive full-table scans during reconciliation.
- **Probe:** Divide last month's bill for the pipeline by the rows that changed. Compare it with the cost of writing only those rows.

### Day-2 / On-Call Operability *("3 AM Incident Test")*
- **Core Question:** When this pages an on-call engineer who didn't write it, how many repos, flags, and hidden invariants must they hold in their head to recover safely without data loss?
- **What it catches:** Hidden coupling (pinned JAR versions, `LEGACY` vs. 4-phase `SaltShardedCleanup`, no-lease scheduling windows, `Runtime.halt(70)`).
- **Probe:** Give the runbook and a staged failure to someone who didn't build the system. Each question they ask is a missing line or a hidden invariant.

### Blast Radius & Coupling Audit
- **Core Question:** What is the worst damage a single bad feature group, bad SQL change, or transient dependency outage can cause to unrelated groups or regions?
- **What it catches:** Legacy root sync deleting sibling groups, shared executor pools without `FAIR` scheduling, or Schema Registry subject pollution.
- **Probe:** Start from one bad entity and follow everything it shares: executor pool, quota, root path, registry subject. List who else is on each.

### Carrying Cost & Innovation Tokens *(Dan McKinley)*
- **Core Question:** What does this cost every month if nobody adds a feature, and does owning it set us apart?
- **What it catches:** A homemade scheduler, queue, or diff engine next to a managed one, a fork that must be rebased on every release, or a cluster that only one person can upgrade. McKinley's rule of thumb is that a company gets [about three innovation tokens](https://mcfunley.com/choose-boring-technology).
- **Probe:** Count last quarter's commits, pages, and upgrades that only kept it running. Price those hours against the managed version.

---

## 5. Overload & Recovery Lenses

### Backpressure & Bounded Queues
- **Core Question:** If input beats capacity for an hour, where does the extra work wait, and who says no?
- **What it catches:** In-memory queues with no limit that end in an OOM kill, consumer lag that outlives topic retention and becomes data loss, and workers finishing requests whose callers have already timed out.
- **Probe:** For every buffer on the path, write down its limit and what happens when it's full: block, drop, or reject. If you can't fill in the limit, the limit is memory.

### Metastable Failure *(Bronson et al.)*
- **Core Question:** Once the trigger is gone, does the system recover by itself, or does its own load keep it down?
- **What it catches:** Stacked retries ([three layers that each retry 3 times turn one click into 64 database attempts](https://sre.google/sre-book/addressing-cascading-failures/)), caches that can't refill under load, and reconnect stampedes. In October 2025, after DynamoDB was back, the EC2 system that manages host leases [stayed in "congestive collapse"](https://aws.amazon.com/message/101925/) until engineers throttled incoming work and restarted hosts.
- **Probe:** In a load test, go past capacity for five minutes, then drop back to normal load. If useful throughput doesn't return by itself, find the loop that keeps it down.

### Static Stability *(AWS)*
- **Core Question:** If every control plane and config service disappeared now, would the work already running keep running?
- **What it catches:** Tokens, flags, or schemas fetched on every request, autoscaling as the recovery plan, and repair tools that depend on the system they repair. In 2021 Facebook's [loss of DNS also broke the internal tools](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/) its engineers would have used to fix it.
- **Probe:** Block each control-plane dependency in staging for an hour. Note what stops at once, what stops when a cache or token expires, and what never notices.

### Ruin & Restore *(Ergodicity: Averages Hide the Unrecoverable)*
- **Core Question:** Which single event could we not come back from, and when did we last prove that we can?
- **What it catches:** Backups in the same account as the data, one encryption key with no copy, and bulk deletes with no delay or cap. When GitLab lost its production database in 2017, the [backup bucket was empty](https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/), and the emails reporting failed backups had been rejected by the mail server.
- **Probe:** Restore the latest backup into an empty environment and time it. That is your real recovery time. A backup you have never restored doesn't have one.

---

## 6. Change & Evolution Lenses

### One-Way vs. Two-Way Doors *(Jeff Bezos)*
- **Core Question:** If this turns out wrong in three months, what does it cost to undo, and what stops us?
- **What it catches:** Quick decisions that lock you in: row-key layout, partition keys, public IDs, event formats. Also the reverse: weeks of review for a choice you could revert in an hour.
- **Probe:** Write the undo steps for each decision. Anything that needs a data rewrite or a customer's cooperation is one-way, and that is where the review time goes.

### Hyrum's Law *(Hyrum Wright)*
- **Core Question:** What do callers rely on that we never promised?
- **What it catches:** Result order, error text, `null` versus missing, timing, or an internal table that somebody queries directly. Go 1 [made map iteration order unpredictable](https://go.dev/doc/go1#iteration) so that code relying on it would break early.
- **Probe:** Shuffle, delay, or reword the unpromised behavior in staging and see who breaks. Check access logs for readers you didn't know about.

### Mixed-Version Window *(Expand / Contract, Danilo Sato)*
- **Core Question:** While old and new versions run side by side, which pair of them breaks?
- **What it catches:** A column renamed in one deploy, an enum value that old readers reject, a rollback after the new format is already on disk, or phones that never update. Knight Capital [reused an old flag and missed one of eight servers](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf). The dead code behind that flag traded for 45 minutes and cost more than $460 million.
- **Probe:** Fill in a grid of every writer version against every reader version, including after a rollback. Each cell that fails needs its own step: expand, migrate, then contract.

### Data Is a Deploy *(Three Global Outages, 2024–2025)*
- **Core Question:** Which data or config change reaches every machine without the tests and staged rollout that a code change gets?
- **What it catches:** Rules, policies, flags, and feature files that go to every machine at once, read by code that crashes on a bad one. This took down [Windows machines running CrowdStrike](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/) in July 2024, [Google Cloud](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) in June 2025, and [Cloudflare](https://blog.cloudflare.com/18-november-2025-outage/) in November 2025.
- **Probe:** List everything a running process reloads. For each, note who validates it, how many machines get it in the first minute, and whether a bad file means "keep the last good one" or "crash".

---

## 7. Security & Trust Lenses

### Confused Deputy *(Norm Hardy)*
- **Core Question:** Whose authority does this code act with: the caller's, or its own?
- **What it catches:** An ID taken from the request without checking who owns it, a service account that can read every dataset running a query a user typed, or a URL fetcher that can reach the cloud metadata endpoint. In the original case a user [named the billing file as a compiler's output](https://en.wikipedia.org/wiki/Confused_deputy_problem), and the compiler had permission to overwrite it.
- **Probe:** Replay user A's requests with user B's IDs. Then list what the service account can reach that no single caller should.

### Stolen Key Drill *(Assume Breach)*
- **Core Question:** If this credential leaked an hour ago, what can its holder do, and how fast would we notice and revoke it?
- **What it catches:** Long-lived CI keys, one service account shared by ten jobs, vendor tokens with full scope, and secrets nobody knows how to rotate. In December 2022 malware on one CircleCI engineer's laptop [stole a session that had already passed 2FA](https://circleci.com/blog/jan-4-2023-incident-report/), and CircleCI had to ask every customer to rotate their secrets.
- **Probe:** Pick one real credential, revoke its staging twin, and time the recovery. List everything that broke by surprise.

### Transitive Trust *(Ken Thompson)*
- **Core Question:** Who can change what we run without any of us reviewing it?
- **What it catches:** Actions, images, and packages referenced by a name their owner can move, install scripts, self-updating tools, and build machines that hold production keys. In March 2025 version tags of `tj-actions/changed-files`, used by more than 23,000 repositories, were [pointed at a malicious commit](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3).
- **Probe:** Build the same commit twice, a week apart, and diff what was downloaded. Every difference is a change that someone outside the team made to your product.

### Toxic Data *(Bruce Schneier)*
- **Core Question:** What would we lose if we had never stored this?
- **What it catches:** Raw payloads kept "just in case", personal data in logs and traces, production copies in staging, and deletion requests that never reach backups, feature tables, or embeddings.
- **Probe:** Pick one user who asked to be deleted and search every store, log, and export for them. For each hit, ask who has used that copy in the last 90 days.

---

## 8. Evidence & Verification Lenses

### Cheapest Disproof *(Karl Popper)*
- **Core Question:** What result would prove this design wrong, and what is the cheapest way to get it this week?
- **What it catches:** Months of building on an unmeasured assumption, capacity numbers copied from a vendor page, and a proof of concept that could only succeed.
- **Probe:** Write the claim as a number first ("one node takes 10k writes/s with P99 under 20 ms"), then spend a day trying to break it.

### Near-Miss Pass *(Mutation Testing)*
- **Core Question:** Which broken version of this change would still pass every check we have?
- **What it catches:** Tests that repeat the implementation, mocks that confirm themselves, and row counts that match while the values are null. Google Cloud's June 2025 change [went through its region-by-region rollout without the failing code path ever running](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW). Two weeks later a policy with blank fields triggered it, and the service crashed in every region.
- **Probe:** Break the change three ways by hand: flip a condition, return early, drop a write. Any version that stays green shows you the missing test.

### Goodhart's Law *(Charles Goodhart)*
- **Core Question:** If someone optimized only this number, what could they break while it stays green?
- **What it catches:** Coverage from tests that assert nothing, latency measured after the queue, success rates that leave out timeouts, and freshness taken from job end time instead of the newest event. Agents do it too: METR saw models [raise their scores by changing the tests or the scoring code](https://metr.org/blog/2025-06-05-recent-reward-hacking/).
- **Probe:** Write down the cheapest way to cheat each target metric. Pair the metric with a second number that would expose the cheat.

### Gray Failure *(Huang et al.)*
- **Core Question:** Who notices this failure first: the component, its health check, or the user?
- **What it catches:** Health checks that only test whether the port answers, a stuck consumer that logs no errors, one slow replica behind a healthy average, and alerts that are sent but never arrive.
- **Probe:** Make one instance slow or wrong instead of dead. Time how long it takes for anything other than a user to report it.

### Explain One Row *(Observability, Charity Majors)*
- **Core Question:** Can we say why one specific row, request, or answer came out the way it did, without shipping new code?
- **What it catches:** Dashboards with averages but no IDs, outputs with no record of the input, code, schema, or model version behind them, and logs that can't be joined across services.
- **Probe:** Pick a random output from last week and rebuild its history from end to end. The first step nobody can explain is the finding.

---

## 9. AI & Agent System Lenses

### Could This Be Code?
- **Core Question:** Which of these model calls has one right answer that ordinary code could compute?
- **What it catches:** Models used for routing, arithmetic, or dates, business rules that live only in a prompt, and a model deciding whether the tests passed instead of reading the exit code.
- **Probe:** Take 100 logged calls. If a short function gives the same answer on most of them, use it for those and keep the model for the rest.

### Compounding Error *(`pⁿ`)*
- **Core Question:** How many steps run between checks, and what is the success rate at that depth?
- **What it catches:** Long chains with no checkpoint. At 95% per step, ten steps finish right about 60% of the time and twenty steps about 36%. Also early mistakes that later steps treat as fact.
- **Probe:** Measure success per step, not only at the end. Add a check that isn't a model (a test, a schema, a row count) before the combined success rate drops below what you can accept.

### Independent Judge *(Self-Preference Bias)*
- **Core Question:** What does the reviewer share with the author: the model, the context, the tests, or the wish to be done?
- **What it catches:** One agent that writes the code, the tests, and the verdict, a reviewer who reads the author's summary before the diff, and LLM judges that [score their own output higher](https://arxiv.org/abs/2404.13076) when people rate both the same.
- **Probe:** Plant a known bug and see whether the reviewer reports it. Repeat with a different model and without the author's notes.

### Lethal Trifecta *(Simon Willison)*
- **Core Question:** Does any one agent hold private data, read untrusted text, and have a way to send data out?
- **What it catches:** An inbox assistant that can also send mail, or a coding agent that reads public issues with a token for private repos ([shown against GitHub's MCP server](https://invariantlabs.ai/blog/mcp-github-vulnerability) in May 2025). Telling the model to ignore instructions in documents removes none of the three.
- **Probe:** For each agent, fill in three columns: what it can read, whose text reaches it, and how it can send. Where all three are filled, take one away.

### Context Economics *(Signal per Token)*
- **Core Question:** What does the model need to see for this step, and what else are we paying it to read?
- **What it catches:** Whole files sent for a one-line answer, forty tool definitions for a step that uses two, old history that contradicts the current state, and a timestamp at the top of the prompt that defeats prefix caching. Longer input also [makes answers less reliable](https://research.trychroma.com/context-rot), not only more expensive.
- **Probe:** Log tokens per step by source: instructions, tools, history, files. Drop the largest block the answer never used and run the eval again.

### Scaffold Half-Life *(The Bitter Lesson, Rich Sutton)*
- **Core Question:** If the next model is twice as good at half the price, which parts of this would we delete?
- **What it catches:** Chunking built for small context windows, regexes that repair output, long prompt chains that work around one model's habits, and a fine-tune that the next base model beats.
- **Probe:** On every model upgrade, run the eval with each scaffold switched off. Delete the ones that no longer help.

### Ironies of Automation *(Lisanne Bainbridge)*
- **Core Question:** When the automation hands back control, does the person have the context, the practice, and the time to take it?
- **What it catches:** Approval prompts so frequent that people click through them, a failover nobody has run by hand, and an agent that asks "Continue?" without saying what changed or what can't be undone.
- **Probe:** Check how long each approval took. If most were accepted within seconds, the gate reviews nothing. Keep it only for steps that can't be undone.

---

## 10. When Lenses Disagree

Strong lenses pull against each other. A review that uses only one side of a pair gives confident, one-sided advice.

| One lens says | The other says | How to settle it |
|---|---|---|
| **Delete-First:** remove it | **Chesterton's Fence:** find out why it's there | Spend an hour looking for the reason. If none turns up, remove it behind a switch. |
| **Work Amplification:** write only the delta | **Idempotency:** rewrite everything, so a re-run is safe | Keep the full rewrite until its cost hurts. Then write deltas and schedule a full compare. |
| **Single Source of Truth:** keep one copy | **Static Stability:** keep a local copy that survives an outage | Write in one place. Allow many read-only copies, each with a stated maximum age. |
| **Make Illegal States Unrepresentable:** tighten the type | **Mixed-Version Window:** old clients still send the old shape | Tighten writers first and readers last. Convert old shapes at the edge. |
| **100× Scale Stress Test:** design for growth | **Requirement Provenance:** build what was asked for | Build for 10× the measured load. Choose the one-way doors (IDs, keys, formats) for 100×. |
| **Unit Economics:** idle capacity is waste | **Utilization Knee:** headroom keeps latency flat | Run batch hot and interactive cool, on separate pools. |
| **Compounding Error:** add a check | **Ironies of Automation:** people click through checks | Let a machine check whatever a machine can decide. Ask a person only at one-way doors. |

---

## 11. Worked Example

```python
def get_profile(user_id):
    cached = cache.get(user_id)
    if cached:
        return cached
    profile = retry(lambda: db.load(user_id), attempts=3)
    cache.set(user_id, profile, ttl=3600)
    return profile
```

*"Review this function"* usually returns: add type hints, log cache misses, make the TTL configurable, handle database errors.

Three lenses return this instead:

- **Interleavings & Check-Then-Act:** An update that clears the cache between `db.load` and `cache.set` is undone. The old profile goes back in and stays for up to an hour. *Fix:* have updates write the new version instead of clearing the key, and never store an older version over a newer one.
- **Metastable Failure:** If the cache restarts empty, every request becomes up to three database loads. The database slows down, loads time out, and the cache never fills, so the outage outlives the restart. *Fix:* allow one load per key at a time and cap total retries.
- **Requirement Provenance:** No ticket or measurement asked for this cache. At 50 requests a second and 1 ms per primary-key read, the database averages 0.05 queries in flight. *Fix:* delete the cache, and both bugs above go with it.

Ask the third question first. It removes the code that the other two would have you repair.

---

## 12. Ready-to-Use Prompt Recipes

Pick **2–3 lenses** that match your goal instead of asking *"review and improve X"*:

| Goal | Prompt Template |
|---|---|
| **Architecture Simplification** | *"Review from first principles using **Essential vs. Accidental Complexity**, **Delete-First Design**, and **Data Gravity**: what can be eliminated, merged, or pushed upstream?"* |
| **Reliability & Data Safety** | *"Do an **Adversarial Pre-Mortem** assuming mid-flight `SIGKILL`s, out-of-order replays, and **Split-Brain State** across repos. Where are we relying on runtime guards instead of **Structural Invariants**?"* |
| **Performance & Latency** | *"Audit using **Work Amplification**, **Mechanical Sympathy**, **Critical Path / Amdahl's Law**, and **Little's Law**: where are we moving unnecessary bytes, fighting storage/wire layout, stalling on RTTs, or leaving workers idle?"* |
| **Cost & Resource Efficiency** | *"Apply **Unit Economics** (cost per changed row), **USE Method**, and **Cold-Start Overhead**: which resource saturates first and where is compute/egress wasted?"* |
| **Operability & Maintenance** | *"Apply the **3 AM On-Call Test** and **Blast Radius Audit**: where is operational cognitive load concentrated and how can a single failure spread?"* |
| **Design Doc / RFC** | *"Before judging the solution, apply **Requirement Provenance**: who asked for each requirement, and what does it cost? Then use **One-Way vs. Two-Way Doors** to list what we can't undo, and **Cheapest Disproof** to name a test we could run this week that would kill this design."* |
| **Pull Request** | *"Apply **Near-Miss Pass**: name three broken versions of this change that would still pass its tests. Apply **Chesterton's Fence** to every deleted line, and **Interleavings** to every read that a later write depends on."* |
| **Migration & Rollout** | *"Walk the **Mixed-Version Window** step by step: which versions read and write at the same time, which pair breaks, and how do we roll back after each step? Use **Hyrum's Law** to find callers that depend on unpromised behavior, and **Data Is a Deploy** to find config that skips the staged rollout."* |
| **Security & Trust** | *"Apply **Confused Deputy**, the **Stolen Key Drill**, and **Transitive Trust**: whose authority does each call use, what could the holder of each credential do today, and who can change what we run without our review?"* |
| **Postmortem** | *"Use **Metastable Failure** to separate the trigger from what kept the system down, **Gray Failure** to explain why we noticed late, **Blast Radius** to explain why it spread, and **Ruin & Restore** to judge how close we came to permanent loss."* |
| **Agent or LLM Feature** | *"Apply **Could This Be Code?**, **Compounding Error**, and the **Lethal Trifecta**: which calls need a model at all, how many steps run between checks, and does any one agent hold private data, read untrusted text, and have a way to send data out?"* |
| **Inherited Codebase** | *"Use git history for **Change Coupling** (what always changes together), **Chesterton's Fence** for the odd code you'd want to remove, and **Carrying Cost** for what it takes to keep it running: what should we keep, replace, or delete?"* |

**Add this to any recipe:** *"For each finding, give the `file:line`, the mechanism, a number, and what would prove you wrong. Mark it Measured, Traced, or Suspected. If a lens finds nothing, say what you checked and how you know the check works."*

**With several agents:** give each lens to a separate agent that can't see the others' notes. Rank first the findings that two lenses reached on their own. Then have a fresh agent argue against the top three, using the opposing lens from [section 10](#10-when-lenses-disagree).
