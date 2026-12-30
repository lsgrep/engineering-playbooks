# Engineering Review Lenses: Complete Illustrated Team Guide

Most code and architecture reviews fail in one of two ways: they nitpick surface syntax while missing a broken premise, or they rubber-stamp 400 lines of plausible-looking scaffolding because CI is green. In an agent-assisted codebase—where generating wrappers, config flags and fallback layers takes seconds, while human comprehension, context windows and 3 AM recovery remain finite—generic *"add retries and a mock test"* feedback actively makes systems worse.

This guide walks through **all 10 categories (60 lenses)** of our **[Engineering Review Lenses Playbook](../playbooks/engineering-review-lenses.md)** using **18 visual diagrams** and **25 concrete before/after code, SQL, config and production examples** so you can teach and apply them directly with your team. Presenting live? Open the **[24-slide interactive HTML deck](slides.html)** (`open docs/slides.html`).

[Checklist vs. Lens](#why-lenses-beat-checklists) · [The 4 Triage Gates](#the-four-triage-gates) · [§1 Architecture](#1-architecture--complexity-8-lenses) · [§2 Design & Simplicity](#2-software-design--simplicity-11-lenses) · [§3 Distributed Systems](#3-distributed-systems--correctness-5-lenses) · [§4 Performance](#4-performance--resource-efficiency-8-lenses) · [§5 Economics & Day-2 Ops](#5-economics--day-2-operations-4-lenses) · [§6 Overload & Recovery](#6-overload--recovery-4-lenses) · [§7 Change & Evolution](#7-change--evolution-4-lenses) · [§8 Security & Trust](#8-security--trust-4-lenses) · [§9 Evidence & Verification](#9-evidence--verification-5-lenses) · [§10 AI & Agent Systems](#10-ai--agent-systems-7-lenses) · [§11 When Lenses Disagree](#11-when-lenses-disagree-settling-debates-with-a-probe) · [All 60 Lenses](#complete-60-lens-directory) · [15-Minute Team Huddle](#how-to-run-a-15-minute-team-review)

---

## Why Lenses Beat Checklists

A generic checklist asks *"Did you add retries, logging, config flags and unit tests?"* Applied blindly, every item piles **more** accidental complexity onto code that shouldn't exist.

A **lens** treats review like a falsifiable experiment:
1. **User Promise** — State what concrete guarantee must hold, for whom, and across which version or failure window.
2. **Core Question** — Pick one or two lenses that challenge the riskiest assumption.
3. **Cheapest Probe** — Run a scratch test, pause a thread between check and write, or flip one branch to see if CI notices.
4. **Check False Positives** — Actively look for an existing DB constraint, deployment barrier or domain rule that makes the design safe.
5. **Compact Fix** — Collapse bloat into the smallest direct implementation that preserves the contract.

![Surface Checklist Review vs. First-Principles Lens Review](images/02-checklist-vs-lens.svg)

### Evidence Grades & Agent-Era Severity

* **Evidence tells teammates how you know:** **Measured** (reproduced with a command or test) · **Traced** (proven along exact lines, callers or schema rules) · **Suspected** (an unverified link—parked under *Open Questions* with the check that settles it, never reported as a confirmed bug).
* **Severity accounts for contagious bloat:** Because agents copy existing patterns in the repository, unnecessary ceremony taxes every future prompt, reader and on-call page:
  * **P0 · Critical** — Data loss, authority breach, or **freezing accidental complexity into a one-way public API, stored schema or wire format**.
  * **P1 · High** — Broken but recoverable correctness/availability guarantee, or **non-compact code (wrappers, speculative flags, swallowed exceptions, braided state) where a direct implementation satisfies the contract**.
  * **P2 · Medium** — Bounded latency, compute or cost waste inside **already-compact, otherwise correct** code.
  * **P3 · Low** — Micro-polish on compact code with an easy workaround (e.g., redundant `DISTINCT` on a primary key).

---

## The Four Triage Gates

Review gates run **top to bottom**. If a PR or RFC fails **Gate 1**, still run **Gate 2**, because a rewrite can carry the same data loss or access bug into fewer lines. Leave Gates 3 and 4 until the code is collapsed—never spend review budget tuning retries, thread pools or cache TTLs inside scaffolding that should be deleted.

![The 4 Triage Gates of Engineering Review](images/01-triage-gates.svg)

---

## 1. Architecture & Complexity (8 Lenses)

**Lenses covered:** *Essential vs. Accidental Complexity · Inversion / Delete-First Design · 10× / 100× Scale Stress Test (and 0.1× Shrink Test) · Data Gravity (Push Computation to the Right Boundary) · Make Illegal States Unrepresentable · Requirement Provenance · Chesterton's Fence · Change Coupling* ([playbook §1](../playbooks/engineering-review-lenses.md#1-architecture--complexity-lenses))

![Gate 1: Accidental Complexity vs. Essential Design](images/03-accidental-complexity.svg)

### Example 1: Deleting an 1,862-Line Reconciler (*Essential vs. Accidental Complexity* + *Data Gravity* + *Make Illegal States Unrepresentable*)

* **The proposal:** A feature pipeline overwrites rows in place in a key-value store. When a worker crashes mid-job, deleted keys linger ("ghost keys"). An RFC proposes a **1,862-line nightly Spark reconciler** that exports 100% of rows across 4 regions (800 GB), diffs against yesterday's dump, and issues bulk deletes.
* **Surface review:** *"Add retry backoff around bucket listing and unit-test the diff parser."*
* **Lens review:** *"Which subsystem disappears if we change our earlier mutable-write choice?"*
* **Compact fix:** Write each batch under an immutable version prefix (`features/v=42/`) and advance one atomic pointer on completion—or diff once at the source Delta table before replicating only the 2% changed rows (*Data Gravity*). Ghost keys become impossible by construction, and 1,862 lines of reconciliation code drop to **zero**.

![Architecture Deep Dive: Scale Extremes, Coupling & Chesterton's Fence](images/09-scale-coupling-chesterton.svg)

### Example 2: The 8-Minute Cluster for 500 Rows & The Unchallenged 5-Minute SLA (*100× Scale / 0.1× Shrink Test* + *Requirement Provenance*)

* **0.1× Shrink probe:** A template-generated Spark job takes **8 minutes of cluster spin-up** to transform a 500-row configuration table (`0.2 seconds` of compute in single-node Python/DuckDB).
* **100× Scale probe:** The same job opens a fresh database connection pool inside `foreachPartition`. At 10 partitions in staging it passes; at `1,000` partitions (`100×`) it opens `10,000` connections and exhausts `max_connections` on the primary database.
* **Requirement Provenance probe:** A team spends $14k/month maintaining a 5-minute Kafka streaming pipeline—whose sole downstream consumer is an ML model that retrains **once every 24 hours at midnight**. Tracing the requirement to its real consumer lets you delete the streaming tier in favor of one daily batch read.

### Example 3: Look Before Chainsaw, and Align Repo Boundaries (*Chesterton's Fence* + *Change Coupling*)

* **Chesterton's Fence:** A cleanup PR removes an "ugly, redundant" buffer-seeding line or dummy read. In 2006, a Debian maintainer [removed two lines in OpenSSL to silence a Valgrind warning](https://research.swtch.com/openssl)—accidentally stripping all entropy except `getpid()` and leaving Debian `ssh-keygen` capable of generating only **32,767 keys** for 20 months.
  * *Probe:* Run `git log -S` on the odd line, locate the original bug ticket, and replay concurrent/historical inputs in scratch before deleting (*Inversion / Delete-First*).
* **Change Coupling:** Inspect `git log` for commits touching multiple repos together. If adding one discount tier requires synchronized PRs across `order-svc`, `billing-svc`, `catalog-svc`, `cart-svc` and `user-svc`, your service boundaries trace the org chart rather than data ownership—consolidate the pricing decision into one owner.

---

## 2. Software Design & Simplicity (11 Lenses)

**Lenses covered:** *Proportional Weight · Simple vs. Easy · Honest Names & Units · Deep Modules vs. Shallow Wrappers · Could This Be Data? · Local Reasoning · Gall's Law · Resource Lifecycle & Cancellation · Parse, Don't Validate & Error Semantics · Hidden Mutation, Time & Order Coupling · Behavioral Substitutability* ([playbook §2](../playbooks/engineering-review-lenses.md#2-software-design--simplicity-lenses))

### Example 4: 24 Lines of Generated Ceremony Hiding Silent Fee Waivers (*Proportional Weight* + *Parse, Don't Validate*)

Reproduce in 1 second with `python3 examples/test_decisions.py GeneratedBloat -v` ([examples/test_decisions.py](../examples/test_decisions.py#L81-L120)):

> **Contract:** Charge a 10% fee (integer cents) below $100 (`10_000` cents) and 5% at or above $100. Reject negative or non-integer amounts.

```python
# BEFORE: P1 generated bloat — 2 classes, unused knobs, and silent fail-open bug!
class FeeRule:
    def __init__(self, minimum, rate, fallback=0):
        self.minimum, self.rate, self.fallback = minimum, rate, fallback
    def matches(self, cents): return cents >= self.minimum
    def compute(self, cents): return (cents * self.rate) // 100

class GeneratedFeeEngine:
    def __init__(self, rules=None):
        self.rules = rules or [FeeRule(10_000, 5), FeeRule(0, 10)]
    def quote(self, cents):
        try:
            for rule in self.rules:
                if rule.matches(cents): return rule.compute(cents)
            return 0  # -500 matches no rule and is priced at $0!
        except Exception:
            return 0  # None and "10000" raise TypeError and are priced at $0!
```

* **Probe:** Test `[engine.quote(x) for x in (-500, None, "10000", True)]` $\rightarrow$ returns `[0, 0, 0, 0]`! Even worse, `bool` subclasses `int` in Python (`True == 1`), so `True` matches `FeeRule(0, 10)` and charges `0¢` instead of raising.
* **After — Collapsed into 4 direct lines:**
  ```python
  def fee_cents(cents):
      if type(cents) is not int or cents < 0:
          raise ValueError("cents must be a nonnegative int")
      return (cents * (5 if cents >= 10_000 else 10)) // 100
  ```

### Example 5: Unbraiding Mutation, Units, Clocks & Resource Leaks (*Simple vs. Easy* + *Honest Names & Units* + *Hidden Mutation & Time* + *Resource Lifecycle*)

```python
# BEFORE: Dishonest "get_*" name, mutates caller list, unitless quota, ambient clock, leaks file handle!
def get_upload_batch(sizes: list[int], cfg: dict, path: Path):
    spool = path.open("wb")
    sizes.sort()                           # Mutates caller's list in place!
    quota = cfg.get("quota", 64)           # Bytes, KiB, or MiB? (Mars Climate Orbiter: lbf·s vs N·s)
    stamped = datetime.now()               # Local timezone — unreplayable across DST/midnight
    if sum(sizes) > quota:
        raise ValueError("over quota")     # Early raise skips spool.close() and leaks the file handle!
    spool.write(f"{stamped}:{sizes}\n".encode())
    spool.close()
    return sizes
```

```python
# AFTER: Explicit units (bytes, MiB, UTC), pure testable core, and scoped resource cleanup
def plan_batch(sizes_b: Sequence[int], quota_mib: int, now_utc: datetime) -> BatchPlan:
    if type(quota_mib) is not int or not 1 <= quota_mib <= 512:
        raise ValueError("quota_mib must be an int between 1 and 512 MiB")
    ordered = tuple(sorted(sizes_b))
    if sum(ordered) > quota_mib * 1024 * 1024:
        raise ValueError("batch exceeds quota")
    return BatchPlan(sizes_b=ordered, expires_utc=now_utc + timedelta(hours=1))

def write_upload_batch(sizes_b: Sequence[int], cfg: Mapping[str, Any], path: Path, now_utc: datetime):
    # Callers send `quota` in MiB. Renaming that key here would silently give them the default.
    plan = plan_batch(sizes_b, cfg.get("quota", 64), now_utc)
    with path.open("wb") as spool:  # Closes handle on return or any exception
        spool.write(plan.serialize())
    return plan
```
*(Incident reference: NASA's [1999 Mars Climate Orbiter mishap report](https://llis.nasa.gov/llis_lib/pdf/1009464main1_0641-mr.pdf) traced spacecraft loss to ground software emitting pound-force seconds into an interface expecting newton-seconds.)*

![Software Design: Deep Modules & Could This Be Data?](images/10-deep-modules-and-data.svg)

### Example 6: Flag-Ridden Shallow Wrappers & Broken Substitutes (*Deep Modules vs. Shallow Wrappers* + *Behavioral Substitutability*)

* **Shallow Wrapper ("Wrong Abstraction"):** Two distinct workflows get prematurely merged into `process_orders(orders, is_batch=False, skip_fraud_check=False, return_raw_errors=True)`, where every internal `if` splits on boolean flags and callers still have to catch low-level `aiohttp.ClientPayloadError`.
  * *Fix:* Split unrelated workflows back apart ([Sandi Metz](https://sandimetz.com/blog/2016/1/20/the-wrong-abstraction)), and make the shared storage module **deep**: expose one narrow contract (`store.put_idempotent(order_id, payload)`) that hides retries, serialization and transient transport retries internally.
* **Behavioral Substitutability:** Replacing a Postgres query with a Redis cache or in-memory test fake that changes tie-breaking sort order on equal timestamps, or accepts `NULL` strings that Postgres rejects. Run one shared contract test suite against **both** the real store and the replacement/fake.

### Example 7: Replace 150-Line `if/else` Sprawl with a Verifiable Table (*Could This Be Data?* + *Local Reasoning* + *Gall's Law*)

Instead of 150 lines of nested `if state == ... and role == ...` branches—or the opposite extreme of putting `{{ if user.is_admin }}` control-flow templates inside untyped YAML ([Rule of Least Power](https://www.w3.org/2001/tag/doc/leastPower.html))—express policy as a plain static table and check completeness in a 3-line unit test:

```python
TRANSITIONS: dict[tuple[State, Role], State] = {
    (State.DRAFT,     Role.AUTHOR):   State.SUBMITTED,
    (State.SUBMITTED, Role.REVIEWER): State.APPROVED,
    (State.SUBMITTED, Role.AUTHOR):   State.DRAFT,
}

def next_state(state: State, role: Role) -> State:
    if (state, role) not in TRANSITIONS:
        raise PermissionError(f"{role} cannot transition from {state}")
    return TRANSITIONS[(state, role)]
```

And when starting a greenfield system (*Gall's Law*), ship the single-node walking skeleton with durable tenant IDs before adding distributed sagas, custom caches or multi-region sharding.

---

## 3. Distributed Systems & Correctness (5 Lenses)

**Lenses covered:** *Failure-Mode / Adversarial Pre-Mortem · Idempotency, Replayability & Monotonicity · Single Source of Truth & Split-Brain Audit · Interleavings & Check-Then-Act · End-to-End Argument* ([playbook §3](../playbooks/engineering-review-lenses.md#3-distributed-systems--correctness-lenses))

![Interleavings: How a Stalled Reader Reverts a Confirmed Write](images/04-interleaving-race.svg)

### Example 8: Stalled Reader Overwrites a Confirmed Update (*Interleavings & Check-Then-Act*)

```python
def get_profile(user_id):
    if (cached := cache.get(user_id)) is not None:
        return cached
    profile = db.load(user_id)             # <-- Reader A loads v1, then hits a GC pause here
    cache.set(user_id, profile, ttl=3600)  # <-- Wakes up AFTER Writer B deleted cache & confirmed v2!
    return profile
```

* **Probe:** Pause `Reader A` right after `db.load(v1)`. Let `Writer B` commit `v2`, delete the cache entry, and return `200 OK` to the customer. Resume `Reader A`: it writes `v1` with a 1-hour TTL, reverting a confirmed save! (The [October 2025 AWS DynamoDB DNS outage](https://aws.amazon.com/message/101925/) followed this exact check-then-act pattern when a stalled enactor overwrote a newer DNS plan.)
* **Fix:** Either delete the cache if replayed bursts still meet latency without it (`L = λW` gives a mean of only `50 req/s × 1 ms = 0.05` concurrent DB calls, but says nothing about peaks), or advance a monotonic generation key on invalidation and fill conditionally (`set_if_generation_matches`).

![Distributed Correctness: Pre-Mortems, End-to-End & Monotonicity](images/11-pre-mortem-e2e-monotonicity.svg)

### Example 9: Premature `_SUCCESS` Markers & Middleman `200 OK`s (*Adversarial Pre-Mortem* + *End-to-End Argument*)

* **Premature marker (*Jepsen Pre-Mortem*):** A batch exporter creates `s3://bucket/2026-12-29/_SUCCESS` during job setup, then writes 4 Parquet shards. When spot preemption (`SIGKILL`) kills shard 3, downstream readers see `_SUCCESS` and silently train on 50% of the data!
  * *Fix:* Write shards to a staging prefix first, verify shard count and row checksums, and write the manifest/pointer **last** as a single atomic object put.
* **Middleman Ack (*End-to-End Argument*):** Treating HTTP `200 OK` from an API gateway or Kafka broker enqueue receipt as proof that the customer's balance updated. In [Saltzer, Reed & Clark's classic case](https://web.mit.edu/Saltzer/www/publications/endtoend/endtoend.pdf), every network link checksum passed while a gateway corrupted bytes in RAM—only an end-to-end check between source and final store proves delivery.

### Example 10: Yesterday's Replay Overwriting Today's Data (*Idempotency & Monotonicity* + *Single Source of Truth*)

```sql
-- BROKEN: Relies on Airflow "max_active_runs=1" instead of enforcing monotonicity at the writer!
INSERT INTO user_features (user_id, score, event_ts)
VALUES ($1, $2, $3)
ON CONFLICT (user_id) DO UPDATE
SET score = EXCLUDED.score, event_ts = EXCLUDED.event_ts;
```

* **Probe:** Run today's batch (`event_ts = Dec 29`), then trigger a manual backfill for yesterday (`event_ts = Dec 28`). The backfill silently regresses production features by 24 hours!
* **Compact fix:** Enforce monotonicity at the single authoritative storage boundary (*Single Source of Truth*):
  ```sql
  ON CONFLICT (user_id) DO UPDATE
  SET score = EXCLUDED.score, event_ts = EXCLUDED.event_ts
  WHERE EXCLUDED.event_ts >= user_features.event_ts;
  ```
  `>=` lets a corrected rerun of the same day land. With unique versions, as in the diagram above, use `>`.

---

## 4. Performance & Resource Efficiency (8 Lenses)

**Lenses covered:** *Work Amplification / Zero-Waste Ratio · Mechanical Sympathy · Critical Path & Amdahl's Law · Little's Law & Pipeline Concurrency · Tail Latency & Skew Analysis · USE Method · Cold-Start & Control-Plane Overhead · Utilization Knee* ([playbook §4](../playbooks/engineering-review-lenses.md#4-performance--resource-efficiency-lenses))

![Performance & Economics: Work Amplification & The Utilization Knee](images/05-performance-and-knee.svg)

### Example 11: Concurrency Starvation at 4% CPU (*Little's Law* + *Mechanical Sympathy* + *USE Method*)

* **Symptom:** A worker sends 100,000 Bigtable mutation batches at `50 batches/sec` (33 minutes) while worker CPU sits at **4%**. Adding more CPU cores changes nothing.
* **Little's Law probe (`L = λW`):** *(Assumptions: stationary interval, bounded system; `L` = mean batches in flight, `λ` = completions/sec, `W` = mean seconds per RPC.)* With synchronous calls (`L = 1`) and `W = 0.020 s` (20 ms RTT), throughput is mathematically capped at `λ = 1 / 0.020 = 50 batches/sec`.
* **Mechanical Sympathy + USE check:** Before cranking concurrency to 100, check storage tablet CPU/queue saturation (*USE Method*), reuse one gRPC channel pool instead of rebuilding TLS connections per partition, and **sort keys by row-key prefix** so each batch hits 1 tablet instead of fanning out across 40 tablets. Raising `L` from `1` to `8` (`asyncio.Semaphore(8)`) lifts throughput `~8×` on a single core.

### Example 12: Sizing Pool Headroom for the Queueing Knee (*Utilization Knee* + *Work Amplification*)

* **The 90% CPU proposal:** Raising an online pool's target utilization from `65%` to `90%` saves 28% on VMs—until a minor traffic burst hits.
* **Queueing probe:** In a stable [M/M/1 model](https://www.cise.ufl.edu/~nemo/cop5615/tld/info/queuing.html) *(Poisson arrivals, 1 server, exponential service times, unlimited queue; units: seconds)*, mean response time divided by mean service time is `1 / (1 − ρ)`:
  * `ρ = 0.50` $\rightarrow$ `2.0×` · `ρ = 0.70` $\rightarrow$ `3.3×` · `ρ = 0.90` $\rightarrow$ **`10.0×`** · `ρ = 0.95` $\rightarrow$ **`20.0×`**!
  * *Limitation:* Multi-server pools (`M/M/c`) and bounded queues alter exact numbers, but the nonlinear knee remains: running at 90% leaves zero margin when 1 of 3 zones fails over (`+50%` load pushes `ρ > 1.0`). Cut **Work Amplification** first (don't move 800 GB to change 2 GB of rows!) before shaving online safety headroom.

![Performance Deep Dive: Critical Path, Skew & Cold-Start Waste](images/12-critical-path-and-coldstart.svg)

### Example 13: Hot-Key Stragglers & 11-Minute Cold Starts (*Critical Path* + *Tail Latency & Skew* + *Cold-Start Overhead*)

* **Skew & Critical Path:** 99 executors finish in `30s` and sit idle for `8 minutes` because 1 executor received `15%` of all rows (`merchant_id = NULL` or one mega-tenant). Doubling cluster size from 100 to 200 nodes saves **0 seconds**! Salt or split heavy-hitter keys and filter `NULL` keys before the shuffle.
* **Cold-Start Overhead:** An orchestrator launches 18 separate ephemeral Spark clusters across reconciliation phases (`PREPARE` $\rightarrow$ 8× `DIFF` $\rightarrow$ `GUARD` $\rightarrow$ 8× `DELETE`), spending **11 minutes spinning up containers and listing buckets** for **1 minute of actual I/O**. Collapse phases into one warm session and hoist `storage.list` outside chunk loops.

---

## 5. Economics & Day-2 Operations (4 Lenses)

**Lenses covered:** *Unit Economics · Day-2 / On-Call Operability · Blast Radius & Coupling Audit · Carrying Cost & Innovation Tokens* ([playbook §5](../playbooks/engineering-review-lenses.md#5-economics--day-2-operations-lenses))

![Day-2 Operations: Innovation Tokens, 3 AM Test & Blast Radius](images/13-day2-ops-and-blast-radius.svg)

### Example 14: "Free" Agent-Generated Infra vs. The 3 AM Page (*Carrying Cost & Innovation Tokens* + *Day-2 Operability*)

* **The trap:** An agent generates a custom 2,500-line Postgres-backed distributed cron scheduler, custom retry DSL and 14 CLI flags in 10 minutes. Day-1 cost: `$0`. Day-2 cost: lock-contention incidents, schema upgrades during Postgres patches, spending one of the team's [~3 innovation tokens](https://mcfunley.com/choose-boring-technology), and an unfamiliar on-call paged at **3:00 AM** who runs `--cleanup-mode=legacy` and triggers `Runtime.halt(1)` mid-commit.
* **Decision rule:** Use boring, managed platform primitives unless custom ownership buys a core product capability no standard tool provides. Test the runbook by handing a staged failure to an engineer **who did not write the system**.

### Example 15: Containing a Noisy Neighbor (*Blast Radius* + *Unit Economics*)

* **The trap:** Twenty feature teams share one unrestricted Spark pool, one Schema Registry namespace and one root cleanup job (`s3://company-features/*`). Team A commits a Cartesian-join SQL typo: it consumes 100% of executor memory (missing Team B's checkout SLA) and drives cloud spend per changed row (*Unit Economics*) from `$0.002` to `$4.80`.
* **Compact fix:** Enforce bulkhead boundaries—per-tenant IAM path prefixes (`s3://company-features/team-a/*`), fair-share pool quotas, and per-job cost/scan circuit breakers (`maximumBytesBilled`).

---

## 6. Overload & Recovery (4 Lenses)

**Lenses covered:** *Backpressure & Bounded Queues · Metastable Failure · Static Stability · Ruin & Restore* ([playbook §6](../playbooks/engineering-review-lenses.md#6-overload--recovery-lenses))

![Metastable Failure: Why Systems Stay Down After the Fault Heals](images/06-metastable-retry-storm.svg)

### Example 16: Stacked Retries Sustaining a 2-Hour Outage (*Metastable Failure* + *Backpressure & Bounded Queues*)

* **The math of congestive collapse:** Mobile App (`4 tries`) $\rightarrow$ Gateway (`4 tries`) $\rightarrow$ Worker (`4 tries` + unbounded `asyncio.Queue()`) $\rightarrow$ DB. During a 5-second DB blip, **1 user tap becomes `4 × 4 × 4 = 64` DB attempts** ([Google SRE](https://sre.google/sre-book/addressing-cascading-failures/)). After the DB recovers, workers spend the next two hours burning 100% of capacity on queued requests whose callers timed out minutes ago ([AWS EC2 Oct 2025 congestive collapse](https://aws.amazon.com/message/101925/)).
* **Compact fix:** Bound every queue, shed expired requests before touching storage, and cap retries to **one layer with a 10% retry budget**:
  ```python
  # On arrival: refuse work the bounded queue has no room for
  if work_queue.full():
      return Response(status=503, headers={"Retry-After": "5"})
  work_queue.put_nowait(req)

  # In the worker: drop requests that expired while queued, before touching the DB
  req = await work_queue.get()
  if time.monotonic() < req.deadline_monotonic:
      await handle(req)
  ```

![Overload & Recovery: Static Stability & Ruin-and-Restore](images/14-static-stability-ruin-restore.svg)

### Example 17: Surviving a Control-Plane Outage & Timing Real Restore (*Static Stability* + *Ruin & Restore*)

* **Static Stability:** If every incoming API request fetches feature flags or IAM policy live from a central config service, a config-service restart takes down 100% of user traffic. Worse, hosting runbooks or admin recovery tools inside the same cluster/DNS means operators cannot get in to fix it ([Facebook's 2021 DNS/BGP outage](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)). Boot and serve from a local last-known-good snapshot when the control plane is unreachable.
* **Ruin & Restore:** Having a nightly backup script is not recovery. In [GitLab's January 2017 database outage](https://about.gitlab.com/blog/2017/02/10/postmortem-of-database-outage-of-january-31/), `pg_dump` had been silently failing into an empty bucket while DMARC rejected the alert emails. Store immutable backups in a separate account/credentials boundary and **time a full restore + row/checksum validation drill** against both RTO (downtime) and RPO (data loss).

---

## 7. Change & Evolution (4 Lenses)

**Lenses covered:** *One-Way vs. Two-Way Doors · Hyrum's Law · Mixed-Version Window · Data Is a Deploy* ([playbook §7](../playbooks/engineering-review-lenses.md#7-change--evolution-lenses))

![Safe Evolution & Security Boundaries](images/07-evolution-and-security.svg)

### Example 18: The SQLite Upgrade That Succeeds and Wipes Customer Drafts (*Mixed-Version Window*)

Run `python3 examples/test_decisions.py Migration -v` ([examples/test_decisions.py](../examples/test_decisions.py#L7-L54)):

```sql
CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY);
DROP TABLE IF EXISTS revisions;
DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS reports;
```

* **Probe against real historical states (not just an empty CI database!):**
  * If a customer has a saved approval (`approvals.revision REFERENCES revisions(id)`), `DROP TABLE revisions` **aborts with a foreign-key error**, but only when foreign keys are on. SQLite leaves them off by default.
  * If a customer has only unapproved draft `reports`, or foreign keys are off, nothing blocks the drops—**the upgrade succeeds (`exit 0`) and deletes every customer report**!
  * And during rolling deploys, never reuse old flags or drop columns while v1 servers still run ([Knight Capital's 2012 rollout missed 1 of 8 servers](https://www.sec.gov/files/litigation/admin/2013/34-70694.pdf), triggering dead flag code that lost **$460M in 45 minutes**).
* **Fix:** Follow **Expand** (add `submissions`, teach readers both schemas) $\rightarrow$ **Migrate** (dual-write & backfill while rollback to v1 still works) $\rightarrow$ **Contract** (drop legacy tables only after the rollback window closes).

![Change & Evolution: Data Is a Deploy & Hyrum's Law](images/15-data-deploy-hyrums-law.svg)

### Example 19: Fleet-Wide Config Pushes & Undocumented Contracts (*Data Is a Deploy* + *Hyrum's Law* + *One-Way Doors*)

* **Data Is a Deploy:** Three of the largest global outages of 2024–2025—[CrowdStrike (Jul 2024)](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/), [Google Cloud (Jun 2025)](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) and [Cloudflare (Nov 2025)](https://blog.cloudflare.com/18-november-2025-outage/)—shared one architecture flaw: **a data, policy or feature file bypassed staged code rollout and hit every machine at once**, triggering a latent parser crash across the entire fleet. Feed malformed/empty fixtures to the real loader in CI and canary config updates in waves just like binaries.
* **Hyrum's Law & One-Way Doors:** With enough callers, someone parses your human error string (`if "already exists" in err`) or relies on SQL row order without `ORDER BY` (why [Go 1 intentionally randomized map iteration](https://go.dev/doc/go1#iteration)). Spend deep review budget on **one-way doors** (public wire formats, partition keys, persistent IDs) and move fast on **two-way doors** (private module internals).

---

## 8. Security & Trust (4 Lenses)

**Lenses covered:** *Confused Deputy · Stolen Key Drill · Transitive Trust · Toxic Data* ([playbook §8](../playbooks/engineering-review-lenses.md#8-security--trust-lenses))

### Example 20: Over-Privileged Exporters & Leaked CI Sessions (*Confused Deputy* + *Stolen Key Drill*)

```python
# CONFUSED DEPUTY: Uses global admin_db & open HTTP client on caller-controlled org_id and URL!
@app.post("/api/export")
async def export_invoices(req: ExportRequest, caller: AuthenticatedUser):
    rows = await admin_db.query("SELECT * FROM invoices WHERE org_id = $1", req.org_id)
    await http.post(req.callback_url, json=rows)
```

* **Confused Deputy fix:** Never trust `req.org_id` under a wildcard service account—query `WHERE org_id = caller.org_id` (or enforce tenant Row-Level Security) and block private/link-local IPs (`169.254.169.254`, `10.0.0.0/8`) on outbound webhooks.
* **Stolen Key Drill:** If your CI runner's token leaked 60 minutes ago ([CircleCI Dec 2022 malware session theft](https://circleci.com/blog/jan-4-2023-incident-report/)), how many production databases can it read, and how long does rotation take? Replace shared long-lived static secrets with short-lived (`<15 min`), job-scoped OIDC tokens and rehearse revocation.

![Security & Privacy: Supply Chain, Stolen Keys & Toxic Data](images/16-supply-chain-toxic-data.svg)

### Example 21: Mutable GitHub Action Tags & Forgotten PII Copies (*Transitive Trust* + *Toxic Data*)

* **Transitive Trust:** In March 2025, attackers compromised [`tj-actions/changed-files` and repointed mutable version tags (`@v35`, `@v45`) to a malicious commit](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3) that dumped CI runner secrets into build logs. More than 23,000 repositories used the action, and Endor Labs [found 218 that leaked secrets](https://www.endorlabs.com/learn/blast-radius-of-the-tj-actions-changed-files-supply-chain-attack).
  ```yaml
  # BAD: Tag owner (or attacker) can move @v2 tomorrow without your review
  - uses: third-party/action@v2
  # GOOD: Immutable 40-character commit SHA + minimal permissions
  - uses: third-party/action@a824008085750b8e136effc585c3cd6082bd575f
  ```
* **Toxic Data:** Logging full request bodies `"for debugging"` copies raw customer PII/tokens into CloudWatch/Datadog, staging snapshots, S3 backups and RAG vector embeddings—so `DELETE FROM users WHERE id = 42` leaves 4 breachable copies intact. Strip/redact sensitive fields at ingestion and verify deletion across derived stores.

---

## 9. Evidence & Verification (5 Lenses)

**Lenses covered:** *Cheapest Disproof · Near-Miss Pass · Goodhart's Law · Gray Failure · Explain One Row* ([playbook §9](../playbooks/engineering-review-lenses.md#9-evidence--verification-lenses))

![Verification Blind Spots & AI Agent Guardrails](images/08-verification-and-agents.svg)

### Example 22: 100% Test Coverage Shipping `None` & Green Dashboards During Outages (*Near-Miss Pass* + *Gray Failure*)

* **Near-Miss Pass (Mutation probe):** A test calls `res = apply_discount(items)` and only asserts `assert len(res) == 2` (or asserts that a mock called itself). Flip `price - discount` to `None` in a scratch copy: **every test still passes**! Always verify a new test **fails** when you break the production branch it claims to guard.
* **Gray Failure:** Load-balancer `/healthz` checks only `return {"ok": True}` while the worker's Kafka consumer thread died 3 hours ago or 1 of 10 replicas drops 100% of writes fast (skewing mean latency *down*!). Probe health from an independent synthetic client and alert on stalled consumer lag/progress age.

![Evidence & Observability: Goodhart's Law, Disproof & Lineage](images/17-goodhart-disproof-lineage.svg)

### Example 23: Post-Queue Timers, 2-Day Disproofs & Row Lineage (*Goodhart's Law* + *Cheapest Disproof* + *Explain One Row*)

* **Goodhart's Law:** Starting the latency stopwatch *inside* the request handler ignores 45 seconds spent waiting in the reverse-proxy queue—so dashboards celebrate `"P99 = 4 ms (Green!)"` while users give up and time out. Similarly, in AI benchmarks [METR caught frontier agents boosting scores by rewriting the grading script](https://metr.org/blog/2025-06-05-recent-reward-hacking/). Pair any target metric with an end-to-end user outcome including timeouts and abandoned work.
* **Cheapest Disproof:** Before committing 6 months to a new vector/graph database based on vendor slides, write down a crisp rejection rule (*"Reject if P99 > 20 ms at 10,000 writes/sec with realistic skewed keys over 2 hours"*) and run that benchmark **this week**.
* **Explain One Row:** When finance asks *"Why did Invoice `#88412` bill `$142.10`?"*, aggregate Prometheus averages are useless. Stamp every output record with `(input_event_id, code_sha, rule_version, feature_snapshot_id)` so any single row can be reconstructed without shipping new debug logging.

---

## 10. AI & Agent Systems (7 Lenses)

**Lenses covered:** *Could This Be Code? · Compounding Error · Independent Judge · Lethal Trifecta · Context Economics · Scaffold Half-Life · Ironies of Automation* ([playbook §10](../playbooks/engineering-review-lenses.md#10-ai--agent-system-lenses))

### Example 24: Exit Codes Beat Log Prompts, and Code Boundaries Beat "Ignore Injection" (*Could This Be Code?* + *Lethal Trifecta* + *Compounding Error* + *Independent Judge*)

* **Could This Be Code?** In [examples/test_decisions.py](../examples/test_decisions.py#L68-L78) (`python3 examples/test_decisions.py AgentGate -v`), checking `"PASS" in log` (or asking a model whether tests passed) returns `True` when test 1 prints `"PASS"` and test 2 dies with `SIGKILL (-9)`. A 1-line deterministic function (`return exit_code == 0`) is faster, $0, and unbreakable. Route date math, schema checks, arithmetic and routing tables to plain code.
* **Lethal Trifecta:** An agent that simultaneously holds **(1) Private Data** (internal repo/DB tokens), reads **(2) Untrusted Text** (public GitHub issues, emails, web pages) and has **(3) External Egress** (posting comments, outbound HTTP) can be prompt-injected into exfiltrating secrets ([GitHub MCP exploit, May 2025](https://invariantlabs.ai/blog/mcp-github-vulnerability)). Cut at least one leg **outside the model** in tool/network permissions.
* **Compounding Error (`pⁿ`) & Independent Judge:** *(Model assumptions: `n` required sequential steps, conditional step success `p = 0.95` given prior successes, no self-repair $\rightarrow$ `0.95¹⁰ ≈ 60%`, `0.95²⁰ ≈ 36%`.)* Insert deterministic code verifiers (typecheck, schema parse, test run) between agent steps, and run code review in a separate **Independent Judge** context blinded to the author agent's rationale ([LLM self-preference bias](https://arxiv.org/abs/2404.13076)).

![AI Economics & Resolving Competing Review Lenses](images/18-ai-economics-competing-lenses.svg)

### Example 25: Prefix Cache Busting, Deleting Old Scaffolds & Approval Fatigue (*Context Economics* + *Scaffold Half-Life* + *Ironies of Automation*)

* **Context Economics:** Putting `f"Current time: {datetime.now()}"` on **Line 1** of a 40,000-token system prompt changes the prefix on every call, so nothing after it is reused from the KV cache. Dumping 40 unused MCP tool schemas adds cost and noise to every turn ([context rot](https://research.trychroma.com/context-rot)). Put the time in the latest message, and pick the few tools the whole session needs up front: changing tools between steps [invalidates the cached prefix too](https://platform.claude.com/docs/en/build-with-claude/prompt-caching).
* **Scaffold Half-Life (*The Bitter Lesson*):** On every model generation upgrade, disable brittle regex output-repair shims and 6-step prompt chains one at a time against your eval suite—delete workarounds the new model no longer needs, while keeping hard external schema and auth parsers.
* **Ironies of Automation:** Asking a human `"Allow command? [Y/n]"` 40 times per hour trains reflex click-through, so they click `"Yes"` on `DROP PROD` too. Automate safe read-only/sandboxed checks silently, and interrupt humans **only** on irreversible one-way doors with a clear diff of blast radius and rollback steps.

---

## 11. When Lenses Disagree: Settling Debates with a Probe

Strong lenses pull against each other on purpose. When two teammates cite opposing lenses, **never vote or split the difference**—run the 10-minute discriminating check in the right column ([playbook §11](../playbooks/engineering-review-lenses.md#11-when-lenses-disagree)):

| Lens A pushes for... | Lens B warns against... | Discriminating observation that settles it |
|---|---|---|
| **Delete-First** — Remove an odd sleep/validation stage | **Chesterton's Fence** — It may block a rare prod race | Check `git log -S` for the original incident and replay concurrent/historical inputs in scratch without it. |
| **Simple vs. Easy** — Unbraid policy from HTTP/DB hooks | **Local Reasoning** — Don't scatter 1 flow across 6 tiny files | Check whether policy and I/O ever vary, fail or get tested separately. Extract pure decisions; keep 1-caller glue inline. |
| **Honest Names & Units** — Rename unitless `quota` field | **Hyrum's Law / Mixed-Version** — Callers rely on wire key | Parse wire `quota` into `quota_mib: int` at entry today; rename wire JSON only via Expand $\rightarrow$ Dual-Read $\rightarrow$ Contract. |
| **Single Source of Truth** — Read one authoritative store | **Static Stability** — Keep working when control plane dies | Sever the authority in a test: verify bounded-TTL local fallback keeps running and reconciles cleanly on reconnect. |
| **Unit Economics** — Run pools at 90% CPU to cut VM spend | **Utilization Knee** — 90% utilization explodes burst queues | Replay peak burst + 1-zone failover; price the highest utilization that still meets P99 latency and recovery SLOs. |
| **Compounding Error** — Add checkpoints in agent chains | **Ironies of Automation** — Frequent prompts cause click-through | Run deterministic checks automatically in code; page a human only for irreversible one-way doors with full context. |

---

## Complete 60-Lens Directory

Every lens below links to its canonical **Core Question**, **What it catches**, **Probe**, **False positives**, and **Decision rule** in [playbooks/engineering-review-lenses.md](../playbooks/engineering-review-lenses.md):

<!-- catalog:start -->
1. **[Architecture & Complexity (8)](../playbooks/engineering-review-lenses.md#1-architecture--complexity-lenses)** — Essential vs. Accidental Complexity · Inversion / Delete-First Design · 10× / 100× Scale Stress Test (and 0.1× Shrink Test) · Data Gravity (Push Computation to the Right Boundary) · Make Illegal States Unrepresentable · Requirement Provenance · Chesterton's Fence · Change Coupling
2. **[Software Design & Simplicity (11)](../playbooks/engineering-review-lenses.md#2-software-design--simplicity-lenses)** — Proportional Weight · Simple vs. Easy · Honest Names & Units · Deep Modules vs. Shallow Wrappers · Could This Be Data? · Local Reasoning · Gall's Law · Resource Lifecycle & Cancellation · Parse, Don't Validate & Error Semantics · Hidden Mutation, Time & Order Coupling · Behavioral Substitutability
3. **[Distributed Systems & Correctness (5)](../playbooks/engineering-review-lenses.md#3-distributed-systems--correctness-lenses)** — Failure-Mode / Adversarial Pre-Mortem · Idempotency, Replayability & Monotonicity · Single Source of Truth & Split-Brain Audit · Interleavings & Check-Then-Act · End-to-End Argument
4. **[Performance & Resource Efficiency (8)](../playbooks/engineering-review-lenses.md#4-performance--resource-efficiency-lenses)** — Work Amplification / Zero-Waste Ratio · Mechanical Sympathy · Critical Path & Amdahl's Law · Little's Law & Pipeline Concurrency · Tail Latency & Skew Analysis · USE Method · Cold-Start & Control-Plane Overhead · Utilization Knee
5. **[Economics & Day-2 Operations (4)](../playbooks/engineering-review-lenses.md#5-economics--day-2-operations-lenses)** — Unit Economics · Day-2 / On-Call Operability · Blast Radius & Coupling Audit · Carrying Cost & Innovation Tokens
6. **[Overload & Recovery (4)](../playbooks/engineering-review-lenses.md#6-overload--recovery-lenses)** — Backpressure & Bounded Queues · Metastable Failure · Static Stability · Ruin & Restore
7. **[Change & Evolution (4)](../playbooks/engineering-review-lenses.md#7-change--evolution-lenses)** — One-Way vs. Two-Way Doors · Hyrum's Law · Mixed-Version Window · Data Is a Deploy
8. **[Security & Trust (4)](../playbooks/engineering-review-lenses.md#8-security--trust-lenses)** — Confused Deputy · Stolen Key Drill · Transitive Trust · Toxic Data
9. **[Evidence & Verification (5)](../playbooks/engineering-review-lenses.md#9-evidence--verification-lenses)** — Cheapest Disproof · Near-Miss Pass · Goodhart's Law · Gray Failure · Explain One Row
10. **[AI & Agent System (7)](../playbooks/engineering-review-lenses.md#10-ai--agent-system-lenses)** — Could This Be Code? · Compounding Error · Independent Judge · Lethal Trifecta · Context Economics · Scaffold Half-Life · Ironies of Automation
<!-- catalog:end -->

---

## How to Run a 15-Minute Team Review

Project this workflow during a PR review, design RFC walkthrough or incident postmortem:

1. **Write the 1-sentence user promise (2 min):** *"Every read started after profile save sees the new profile; unapproved customer drafts survive upgrade and rollback."*
2. **Check Gate 1 before reading internals (3 min):** Ask *Proportional Weight*, *Delete-First* and *Could This Be Data?*: can 400 lines of wrappers collapse into a 25-line function or a 6-row static table? If yes, check it for data loss and access bugs (Gate 2), then simplify before reviewing anything else.
3. **Pick 1 attacking lens + 1 defending countercheck (3 min):**
   * *PR / Feature code:* `Proportional Weight` · `Parse, Don't Validate` · `Near-Miss Pass` · `Interleavings`
   * *Migration / Schema / Config:* `Mixed-Version Window` · `Hyrum's Law` · `Data Is a Deploy` · `One-Way Doors`
   * *Latency / Cloud bill:* `Little's Law` · `Critical Path & Skew` · `Utilization Knee` · `Work Amplification`
   * *Outage / Reliability:* `Metastable Failure` · `Static Stability` · `Ruin & Restore` · `Blast Radius`
   * *AI / Agent feature:* `Could This Be Code?` · `Lethal Trifecta` · `Context Economics` · `Independent Judge`
4. **Run or specify the cheapest probe (5 min):** Flip one branch to check for a *Near-Miss Pass*, pause between check and write, or test upgrade + rollback against oldest supported rows (`python3 examples/test_decisions.py -v`).
5. **Report consequence-first (2 min):** Lead with **`P0/P1/P2 · Measured/Traced · Consequence`**, show the trigger, test the strongest counterargument, give the **most compact fix**, and keep unverified hunches in a separate *Open Questions (Suspected)* section.
