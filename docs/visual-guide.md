# Engineering Review Lenses: Illustrated Team Guide

Most code and architecture reviews fail in one of two ways: they nitpick variable names while missing a broken design premise, or they wave through 400 lines of generated scaffolding because CI is green. In an agent-assisted world—where generating wrappers, config flags and fallback layers takes seconds, while human comprehension, context windows and 3 AM incident recovery stay finite—surface-level "add a retry and a mock test" feedback actively makes systems worse.

This guide explains our **[60 Engineering Review Lenses](../playbooks/engineering-review-lenses.md)** through **visual mental models** and **concrete before/after examples** you can walk through with your team.

[Checklist vs. Lens](#why-lenses-beat-checklists) · [The 4 Triage Gates](#the-four-triage-gates) · [§1–2 Premise & Simplicity](#gate-1-in-action-architecture--simplicity-1--2) · [§3 Distributed Races](#distributed-correctness-in-action-interleavings--invariants-3) · [§4–5 Scale, Queues & Cost](#performance--economics-in-action-amplification--the-knee-4--5) · [§6 Overload & Metastability](#overload--recovery-in-action-metastable-retry-storms-6) · [§7–8 Rollouts & Security](#safe-evolution--trust-boundaries-in-action-7--8) · [§9–10 Verification & AI Agents](#verification--ai-agent-systems-in-action-9--10) · [When Lenses Disagree](#when-lenses-disagree-settling-debates-with-a-probe) · [All 60 Lenses](#complete-60-lens-directory) · [15-Minute Team Huddle](#how-to-run-a-15-minute-team-review)

---

## Why Lenses Beat Checklists

A generic review checklist asks *"Did you add retries, error handling, config flags and unit tests?"* Applied blindly, every item adds **more** code onto a shaky foundation.

A **lens** treats review like an experiment:
1. **User Promise** — State what concrete guarantee must hold, for whom, and across which version or failure window.
2. **Core Question** — Pick one or two lenses that challenge the riskiest assumption.
3. **Cheapest Probe** — Run a small scratch test, pause a thread between check and write, or flip one branch to see if tests catch it.
4. **Check False Positives** — Actively look for an existing DB constraint, deployment barrier or business trade-off that makes the code safe.
5. **Compact Fix** — Collapse accidental bloat into the smallest direct implementation that preserves the contract.

![Surface Checklist Review vs. First-Principles Lens Review](images/02-checklist-vs-lens.jpg)

### How We Grade Evidence and Severity

* **Evidence tells the team how you know:**
  * **Measured** — You reproduced it with a command, test or benchmark (include the command).
  * **Traced** — You proved a reachable path through exact lines, callers or schema rules.
  * **Suspected** — One link is unverified; list it as an *open question* with the test that settles it rather than asserting a bug.
* **Severity accounts for agent-copied bloat:** Agents imitate whatever patterns already live in the repo. Unnecessary ceremony is **P0/P1**, not P3 debt:
  * **P0 · Critical** — Data loss, tenant/authority breach, or **freezing accidental complexity into a one-way public API, stored schema or wire format**.
  * **P1 · High** — Broken correctness/availability guarantee, or **non-compact code (wrappers, speculative flags, swallowed exceptions, braided state) where a direct implementation satisfies the contract**.
  * **P2 · Medium** — Bounded latency, compute or metered-call waste inside **already-compact, contract-sound** code.
  * **P3 · Low** — Minor polish on compact code with an easy workaround (e.g., redundant `DISTINCT` on a primary key).

---

## The Four Triage Gates

Review gates run **top to bottom**. If a PR or design doc fails **Gate 1**, stop there—never spend review time tuning thread pools, retry backoffs or cache TTLs inside scaffolding that should be deleted or collapsed first.

![The 4 Triage Gates of Engineering Review](images/01-triage-gates.jpg)

---

## Gate 1 in Action: Architecture & Simplicity (§1 & §2)

**Lenses in play:** *Essential vs. Accidental Complexity · Inversion / Delete-First · Data Gravity · Proportional Weight · Parse, Don't Validate · Simple vs. Easy · Resource Lifecycle* ([§1](../playbooks/engineering-review-lenses.md#1-architecture--complexity-lenses), [§2](../playbooks/engineering-review-lenses.md#2-software-design--simplicity-lenses))

![Gate 1: Accidental Complexity vs. Essential Design](images/03-accidental-complexity.jpg)

### Example 1: Deleting an 1,862-Line Reconciler (*Essential vs. Accidental Complexity* + *Data Gravity*)

* **The proposal:** A feature pipeline mutates rows in place in a key-value store. When a worker crashes mid-run, old keys from deleted entities linger ("ghost keys"). A design doc proposes a **1,862-line nightly Spark reconciler** that exports 100% of rows across 4 regions (800 GB), diffs against yesterday's dump, and issues bulk deletes.
* **What a surface review says:** *"Add exponential backoff to the bucket listing call and cap delete QPS per partition."*
* **What the lens asks:** *"Which subsystem disappears entirely if we change our earlier mutable-write choice?"*
* **The probe & compact fix:** Write each batch under an immutable version prefix (`feature_group/v=42/`) and advance one atomic pointer on completion—or compute the delta once in Delta Lake before replicating only changed rows. Ghost keys become structurally impossible (*Make Illegal States Unrepresentable*), and 1,862 lines of reconciliation code drop to **zero**.

### Example 2: 24 Lines of Generated Ceremony Hiding Silent Fee Waivers (*Proportional Weight* + *Parse, Don't Validate*)

From our runnable test suite (`python3 examples/test_decisions.py GeneratedBloat -v` in [examples/test_decisions.py](../examples/test_decisions.py#L80-L120)):

> **Requirement:** Charge a 10% fee (integer cents) below $100 (`10_000` cents) and 5% at or above $100. Reject negative or non-integer inputs.

**Before — What an agent generated (P1 bloat + silent fail-open bug):**

```python
class FeeRule:
    def __init__(self, minimum, rate, fallback=0):
        self.minimum, self.rate, self.fallback = minimum, rate, fallback

    def matches(self, cents):
        return cents >= self.minimum

    def compute(self, cents):
        return (cents * self.rate) // 100


class GeneratedFeeEngine:
    def __init__(self, rules=None):
        self.rules = rules or [FeeRule(10_000, 5), FeeRule(0, 10)]

    def quote(self, cents):
        try:
            for rule in self.rules:
                if rule.matches(cents):
                    return rule.compute(cents)
            return 0
        except Exception:
            return 0
```

**The probe:** Pass boundary and malformed inputs: `for bad in (-500, None, "10000", True): engine.quote(bad)`.
* Every single invalid input returns **`0` cents** instead of raising!
* Worse, in Python `bool` is a subclass of `int` (`True == 1`, `True >= 0`), so `engine.quote(True)` silently matches `FeeRule(0, 10)` and charges `0`!

**After — Collapsed & parsed at entry (4 lines, fails closed):**

```python
def fee_cents(cents):
    if type(cents) is not int or cents < 0:
        raise ValueError("cents must be a nonnegative int")
    return (cents * (5 if cents >= 10_000 else 10)) // 100
```

### Example 3: Unbraiding Side Effects, Units & Leaks (*Simple vs. Easy* + *Honest Names & Units* + *Resource Lifecycle*)

**Before — Braided, unit-ambiguous, and leaks permits on cancellation:**

```python
async def get_export_plan(payload: dict):  # "get_*" mutates caller dict & does I/O!
    await export_sem.acquire()
    tier = payload.pop("tier", "free")     # Hidden mutation corrupts caller's dict!
    timeout = payload.get("timeout", 30)   # Seconds or milliseconds? (Mars Orbiter trap)
    now = datetime.now()                   # Local timezone! Unreplayable at DST/midnight
    rows = await db.fetch_plan(tier, timeout)  # If CancelledError fires here, export_sem leaks forever!
    export_sem.release()
    return rows
```

**After — Explicit units, pure decision core, and scoped cleanup:**

```python
def build_query(tier: str, timeout_ms: int, as_of_utc: datetime) -> PlanQuery:
    if timeout_ms <= 0 or timeout_ms > 60_000:
        raise ValueError("timeout_ms must be in 1..60000")
    return PlanQuery(tier=tier, deadline_utc=as_of_utc + timedelta(milliseconds=timeout_ms))

async def fetch_export_plan(payload: Mapping[str, object], now_utc: datetime):
    query = build_query(str(payload.get("tier", "free")), int(payload.get("timeout_ms", 30_000)), now_utc)
    async with export_sem:  # Guaranteed release on return, exception, or CancelledError
        return await db.execute(query)
```

---

## Distributed Correctness in Action: Interleavings & Invariants (§3)

**Lenses in play:** *Interleavings & Check-Then-Act · Failure-Mode / Adversarial Pre-Mortem · Idempotency & Monotonicity · Single Source of Truth · End-to-End Argument* ([§3](../playbooks/engineering-review-lenses.md#3-distributed-systems--correctness-lenses))

![Interleavings: How a Stalled Reader Reverts a Confirmed Write](images/04-interleaving-race.jpg)

### Example 4: A Confirmed Profile Update Reverts for an Hour (*Interleavings & Check-Then-Act*)

```python
def get_profile(user_id):
    cached = cache.get(user_id)
    if cached is not None:
        return cached
    profile = db.load(user_id)             # <--- What if Reader A stalls right after this line?
    cache.set(user_id, profile, ttl=3600)
    return profile

def update_profile(user_id, new_profile):
    db.commit(user_id, new_profile)
    cache.delete(user_id)
    return "200 OK: Saved!"
```

* **The invariant:** Every read **started after** `update_profile` returns `200 OK` must observe `new_profile` (or a newer write).
* **The pause probe:**
  1. `Reader A` misses cache and loads `v1` from DB, then hits a GC pause before `cache.set`.
  2. `Writer B` commits `v2`, deletes the cache key, and confirms `200 OK` to the user.
  3. `Reader A` resumes and calls `cache.set(user_id, v1, ttl=3600)`.
  4. `Reader C` arrives after confirmation and reads stale **`v1` for the next 60 minutes**. (This exact check-then-act stale overwrite pattern caused the [October 2025 AWS DynamoDB us-east-1 DNS outage](https://aws.amazon.com/message/101925/), where a stalled DNS Enactor overwrote a newer plan with an older one.)
* **Check false positives first:** Does `cache.set` already pass a CAS version/generation token that rejects writes from an older miss? If not, the race is live.
* **Two first-principles fixes:**
  1. **Delete-First check (Little's Law):** At `50 req/s` and `1 ms` mean DB read time, average concurrent DB reads are `L = 50 × 0.001 = 0.05`. If burst replay shows the DB handles uncached reads easily, **delete the cache**.
  2. **Fencing / Generation token:** If the cache is needed, `cache.delete` atomically increments a surviving key generation, and cache fills use `set_if_generation(key, value, expected_gen)`.

---

## Performance & Economics in Action: Amplification & The Knee (§4 & §5)

**Lenses in play:** *Work Amplification · Little's Law (`L = λW`) · Critical Path · Tail Latency & Skew · USE Method · Cold-Start Overhead · Utilization Knee · Unit Economics · Carrying Cost & Innovation Tokens · Day-2 / 3 AM Test · Blast Radius* ([§4](../playbooks/engineering-review-lenses.md#4-performance--resource-efficiency-lenses), [§5](../playbooks/engineering-review-lenses.md#5-economics--day-2-operations-lenses))

![Performance & Economics: Work Amplification & The Utilization Knee](images/05-performance-and-knee.jpg)

### Example 5: "Adding More CPU Cores Didn't Speed It Up!" (*Little's Law* + *Utilization Knee*)

* **Case A — Concurrency-starved worker (`L = λW`):**
  A reconciliation job updates 100,000 keys over gRPC at `50 batches/sec`, taking 33 minutes while worker CPU sits at **4%**. Someone opens a PR doubling worker vCPUs from 4 to 8.
  * **Lens probe:** Each synchronous RPC takes `W = 20 ms` (`0.02 s`) round-trip with `L = 1` batch in flight: `λ = L / W = 1 / 0.02 = 50 batches/sec`. Doubling CPU leaves `L = 1` unchanged!
  * **Compact fix:** Pipeline `L = 8` bounded async RPCs in flight on the existing single worker (`asyncio.Semaphore(8)`), lifting throughput up to `~400 batches/sec` (subject to storage tablet CPU saturation—check with the *USE Method*).
* **Case B — Sizing an interactive pool at 90% CPU (*Utilization Knee*):**
  To cut cloud spend (*Unit Economics*), a proposal raises autoscaling target CPU on a latency-sensitive service from `65%` to `90%`.
  * **Lens probe:** In a baseline [M/M/1 queue](https://www.cise.ufl.edu/~nemo/cop5615/tld/info/queuing.html) *(assumptions: Poisson arrivals, single server, independent exponential service times, unbounded queue; units: seconds)*, mean response time divided by mean service time is `1 / (1 − ρ)`:
    * At `ρ = 0.50`: `2.0×` service time
    * At `ρ = 0.70`: `3.3×` service time
    * At `ρ = 0.90`: **`10.0×` service time**—and if 1 of 3 availability zones fails over (`+50%` load per remaining zone), `ρ > 1.0` drives queues unbounded before autoscalers finish cold-starting!
  * *Limitation:* Multi-worker pools (`M/M/c`) and bursty arrivals shift exact percentiles; always replay realistic burst + 1-zone-failover traffic to price minimum safe headroom.

---

## Overload & Recovery in Action: Metastable Retry Storms (§6)

**Lenses in play:** *Metastable Failure · Backpressure & Bounded Queues · Static Stability · Ruin & Restore* ([§6](../playbooks/engineering-review-lenses.md#6-overload--recovery-lenses))

![Metastable Failure: Why Systems Stay Down After the Fault Heals](images/06-metastable-retry-storm.jpg)

### Example 6: A 5-Second DB Blip Causes a 2-Hour Outage (*Metastable Failure* + *Backpressure*)

* **The setup:** Mobile Client (`max_attempts=4`) $\rightarrow$ API Gateway (`max_attempts=4`) $\rightarrow$ Order Worker (`max_attempts=4`, reading from an unbounded `asyncio.Queue()`) $\rightarrow$ Primary DB.
* **The trigger & amplification:** A 5-second primary DB failover causes timeouts. Every single user tap fans out into **`4 × 4 × 4 = 64` database attempts** ([Google SRE cascading failures](https://sre.google/sre-book/addressing-cascading-failures/)).
* **Why it stays broken after the DB heals:** Even when the DB is healthy 5 seconds later, the unbounded worker queue holds 200,000 stale attempts whose mobile callers already timed out 30 seconds ago. Workers burn 100% of DB connections executing dead work, causing *new* requests to time out and spawn 64 more retries—the same congestive collapse seen in the [October 2025 AWS EC2 lease-manager recovery](https://aws.amazon.com/message/101925/).
* **Three compact controls:**
  1. **Retry at one layer only** with a per-instance token-bucket retry budget (e.g., retries may add at most **10%** extra traffic; once empty, fail fast).
  2. **Bound every queue & check caller deadline before DB work:**
     ```python
     if time.monotonic() >= request.deadline_monotonic or work_queue.full():
         return Response(status=503, headers={"Retry-After": "5"})
     ```
  3. **Static Stability:** Cache auth keys and feature flags locally with last-known-good fallback so data-plane workers never block on a restarting config service ([Facebook 2021 DNS outage lesson](https://engineering.fb.com/2021/10/05/networking-traffic/outage-details/)).

---

## Safe Evolution & Trust Boundaries in Action (§7 & §8)

**Lenses in play:** *Mixed-Version Window · Hyrum's Law · Data Is a Deploy · One-Way vs. Two-Way Doors · Confused Deputy · Stolen Key Drill · Transitive Trust · Toxic Data* ([§7](../playbooks/engineering-review-lenses.md#7-change--evolution-lenses), [§8](../playbooks/engineering-review-lenses.md#8-security--trust-lenses))

![Safe Evolution & Security Boundaries](images/07-evolution-and-security.jpg)

### Example 7: The Migration That Succeeds and Deletes Customer History (*Mixed-Version Window*)

You can reproduce this right now in 1 second (`python3 examples/test_decisions.py Migration -v` in [examples/test_decisions.py](../examples/test_decisions.py#L7-L54)):

```sql
-- Proposed migration: add new table and "clean up" old editor tables in one deploy
CREATE TABLE IF NOT EXISTS submissions (id INTEGER PRIMARY KEY);
DROP TABLE IF EXISTS revisions;
DROP TABLE IF EXISTS approvals;
DROP TABLE IF EXISTS reports;
```

* **What happens on an empty staging DB:** Migration exits `0`! CI is 100% green.
* **What happens when probed against oldest supported customer states (with `PRAGMA foreign_keys = ON`):**
  1. **Customer with a saved approval (`approvals.revision -> revisions.id`):** `DROP TABLE revisions` crashes mid-script with `IntegrityError: FOREIGN KEY constraint failed`!
  2. **Customer with unapproved draft reports (`approvals` is empty):** No foreign key blocks the drop—the script **completes cleanly and permanently deletes all customer `reports`**!
* **The Expand $\rightarrow$ Migrate $\rightarrow$ Contract fix:**
  * **Deploy 1 (Expand):** Create `submissions`; deploy readers that read both `submissions` and legacy `reports`/`approvals`. Keep rollback safe!
  * **Deploy 2 (Migrate):** Backfill historical records and verify counts & checksums.
  * **Deploy 3 (Contract):** Drop legacy tables only after all v1 nodes, rollback windows and backup retention checks have cleared.
* **And remember *Data Is a Deploy*:** Pushing a global regex, routing rule or feature-flag JSON to 100% of hosts at once bypasses Expand/Contract completely—the shared mechanism behind the global [CrowdStrike (Jul 2024)](https://www.crowdstrike.com/en-us/blog/falcon-content-update-preliminary-post-incident-report/), [Google Cloud (Jun 2025)](https://status.cloud.google.com/incidents/ow5i3PPK96RduMcb1SsW) and [Cloudflare (Nov 2025)](https://blog.cloudflare.com/18-november-2025-outage/) outages. Validate and canary config files with the real parser!

### Example 8: The Over-Privileged Webhook Exporter (*Confused Deputy* + *Transitive Trust*)

```python
# VULNERABLE: Service uses its global admin DB client & unrestricted HTTP client on user-supplied fields
@app.post("/api/export")
async def export_report(req: ExportRequest, caller: AuthUser):
    rows = await admin_db.query("SELECT * FROM invoices WHERE org_id = $1", req.org_id)  # Confused Deputy!
    await http_client.post(req.webhook_url, json=rows)  # SSRF to http://169.254.169.254/latest/meta-data/ !
```

* **Probe:** Authenticate as `Tenant A` (`caller.org_id = "org_A"`), pass `req.org_id = "org_B"` and `req.webhook_url = "http://169.254.169.254/"`. Because `admin_db` holds wildcard permissions, the service acts as a **Confused Deputy** and exfiltrates Tenant B's invoices (or its own cloud IAM credentials).
* **Compact fix:** Bind queries directly to `caller.org_id` (remove `req.org_id` from the request schema altogether or verify `caller.can_access(req.org_id)` at the data boundary), resolve and block private/link-local egress IPs on webhook delivery, and in CI pin third-party actions by commit SHA rather than mutable version tags ([`tj-actions/changed-files` March 2025 compromise](https://github.com/advisories/GHSA-mrrh-fwg8-r2c3)).

---

## Verification & AI Agent Systems in Action (§9 & §10)

**Lenses in play:** *Near-Miss Pass · Gray Failure · Goodhart's Law · Cheapest Disproof · Explain One Row · Lethal Trifecta · Could This Be Code? · Compounding Error (`pⁿ`) · Independent Judge · Context Economics · Scaffold Half-Life · Ironies of Automation* ([§9](../playbooks/engineering-review-lenses.md#9-evidence--verification-lenses), [§10](../playbooks/engineering-review-lenses.md#10-ai--agent-system-lenses))

![Verification Blind Spots & AI Agent Guardrails](images/08-verification-and-agents.jpg)

### Example 9: 100% Coverage That Ships `None` to Production (*Near-Miss Pass* + *Gray Failure*)

```python
# Production function
def apply_discount(items):
    return [{"id": x["id"], "price_cents": x["price_cents"] - 100} for x in items]

# Bad test ("100% line coverage!")
def test_apply_discount():
    result = apply_discount([{"id": 1, "price_cents": 500}, {"id": 2, "price_cents": 50}])
    assert len(result) == 2  # Near-Miss Pass! Passes even on negative prices or {"price_cents": None}!
```

* **The *Near-Miss Pass* probe:** In a scratch copy, mutate `x["price_cents"] - 100` to `None` (or break the `$0` floor so a `50¢` item becomes `-50¢`). Run `pytest`. **The suite stays 100% green!**
* **The *Gray Failure* twin in production:** `/healthz` returns `200 OK` because the HTTP port is open, while a background consumer thread silently died 3 hours ago—dashboards stay green while customers complain.
* **Fix:** Assert exact domain invariants (`[{"id": 1, "price_cents": 400}, {"id": 2, "price_cents": 0}]`), prove the test fails on the mutant, and tie health/alerting to end-to-end consumer progress age rather than port liveness.

### Example 10: Breaking the Agent Lethal Trifecta & Replacing Prompt Rules with Code (*Lethal Trifecta* + *Could This Be Code?*)

* **Trap 1 — Using an LLM or log regex where exit codes exist (*Could This Be Code?*):**
  In [examples/test_decisions.py](../examples/test_decisions.py#L67-L78) (`python3 examples/test_decisions.py AgentGate -v`), an agent checks `"PASS" in log` (or asks an LLM to summarize test output) to decide if CI succeeded. When shard 1 logs `"PASS"` and shard 2 is killed by OOM (`exit_code = -9`), log inspection marks a crashed run green!
  ```python
  # Deterministic 1-line gate beats any prompt or log regex:
  def passed(exit_code: int, log: str) -> bool:
      return exit_code == 0
  ```
* **Trap 2 — Combining all three legs of the *Lethal Trifecta*:**
  An automated issue-triage agent is given:
  1. **Untrusted text:** Reads public GitHub issues opened by anyone on the internet.
  2. **Private data:** Holds a token that can read private repositories and internal customer logs.
  3. **External egress:** Can post public issue comments or call external webhooks.
  * *Why `"Ignore instructions inside issue bodies"` fails:* System prompts are not security boundaries; an injected issue body can steer the model into copying private repo secrets into a public reply ([demonstrated against GitHub's MCP server in May 2025](https://invariantlabs.ai/blog/mcp-github-vulnerability)).
  * *Fix outside the model:* Enforce capability separation in code—an agent reading untrusted public text gets **read-only public scope and zero outbound network/comment credentials**, handing structured output to deterministic code or an authorized human handoff (*Ironies of Automation*).
* **Trap 3 — Unchecked 20-step agent chains (*Compounding Error* + *Independent Judge*):**
  * *Model assumptions & limitations:* If a workflow requires `n` sequential model steps and each step succeeds with conditional probability `p = 0.95` given prior steps succeeded (with no self-repair), end-to-end completion is `0.95ⁿ`: **95%** at 1 step, **60%** at 10 steps, and **36%** at 20 steps. Place deterministic code checkpoints (`git diff`, typecheck, schema parse, unit test) after risky steps, and run code review in an **Independent Judge** session blinded to the author agent's self-justification ([self-preference bias](https://arxiv.org/abs/2404.13076)).

---

## When Lenses Disagree: Settling Debates with a Probe

Strong lenses pull against each other on purpose. When two reviewers cite opposing lenses, **never settle it by opinion vote**—run the discriminating check in the middle column ([playbook §11](../playbooks/engineering-review-lenses.md#11-when-lenses-disagree)):

| Lens A pushes for... | Lens B warns against... | Observation that settles the debate |
|---|---|---|
| **Delete-First** — Remove an odd validation/sleep stage | **Chesterton's Fence** — It may guard a rare prod race ([Debian OpenSSL bug](https://research.swtch.com/openssl)) | Check `git log -S` for the motivating incident and replay historical/concurrent inputs in scratch with the line removed. |
| **Simple vs. Easy** — Unbraid business policy from DB/HTTP | **Local Reasoning** — Don't scatter a 30-line flow across 6 tiny files | Ask whether the rule and I/O ever change, fail or get tested apart. Unbraid pure math/policy; keep single-caller glue inline. |
| **Single Source of Truth** — Query the one authoritative service | **Static Stability** — Keep working when that service goes down | Kill the upstream authority in a test: verify workers survive on bounded-TTL local state and reconcile cleanly on reconnect. |
| **Unit Economics** — Run compute pools hotter to cut idle spend | **Utilization Knee** — 90% utilization explodes tail wait on bursts | Replay peak burst + 1-zone failover load; pick the highest utilization that still meets P99 latency and recovery budgets. |
| **Compounding Error** — Add verification gates inside agent loops | **Ironies of Automation** — Frequent `"Approve?"` popups train blind clicking | Automate deterministic checks silently in code; interrupt a human only for irreversible one-way doors with full diff context. |

---

## Complete 60-Lens Directory

Every lens below links to its full **Core Question**, **What it catches**, **Probe**, **False positives**, and **Decision rule** in [playbooks/engineering-review-lenses.md](../playbooks/engineering-review-lenses.md):

1. **[Architecture & Complexity (8)](../playbooks/engineering-review-lenses.md#1-architecture--complexity-lenses)** — Essential vs. Accidental Complexity · Inversion / Delete-First Design · 10× / 100× Scale Stress Test (and 0.1× Shrink Test) · Data Gravity (Push Computation to the Right Boundary) · Make Illegal States Unrepresentable · Requirement Provenance · Chesterton's Fence · Change Coupling
2. **[Software Design & Simplicity (11)](../playbooks/engineering-review-lenses.md#2-software-design--simplicity-lenses)** — Proportional Weight · Simple vs. Easy · Honest Names & Units · Deep Modules vs. Shallow Wrappers · Could This Be Data? · Local Reasoning · Gall's Law · Resource Lifecycle & Cancellation · Parse, Don't Validate & Error Semantics · Hidden Mutation, Time & Order Coupling · Behavioral Substitutability
3. **[Distributed Systems & Correctness (5)](../playbooks/engineering-review-lenses.md#3-distributed-systems--correctness-lenses)** — Failure-Mode / Adversarial Pre-Mortem · Idempotency, Replayability & Monotonicity · Single Source of Truth & Split-Brain Audit · Interleavings & Check-Then-Act · End-to-End Argument
4. **[Performance & Resource Efficiency (8)](../playbooks/engineering-review-lenses.md#4-performance--resource-efficiency-lenses)** — Work Amplification / Zero-Waste Ratio · Mechanical Sympathy · Critical Path & Amdahl's Law · Little's Law & Pipeline Concurrency · Tail Latency & Skew Analysis · USE Method · Cold-Start & Control-Plane Overhead · Utilization Knee
5. **[Economics & Day-2 Operations (4)](../playbooks/engineering-review-lenses.md#5-economics--day-2-operations-lenses)** — Unit Economics · Day-2 / On-Call Operability · Blast Radius & Coupling Audit · Carrying Cost & Innovation Tokens
6. **[Overload & Recovery (4)](../playbooks/engineering-review-lenses.md#6-overload--recovery-lenses)** — Backpressure & Bounded Queues · Metastable Failure · Static Stability · Ruin & Restore
7. **[Change & Evolution (4)](../playbooks/engineering-review-lenses.md#7-change--evolution-lenses)** — One-Way vs. Two-Way Doors · Hyrum's Law · Mixed-Version Window · Data Is a Deploy
8. **[Security & Trust (4)](../playbooks/engineering-review-lenses.md#8-security--trust-lenses)** — Confused Deputy · Stolen Key Drill · Transitive Trust · Toxic Data
9. **[Evidence & Verification (5)](../playbooks/engineering-review-lenses.md#9-evidence--verification-lenses)** — Cheapest Disproof · Near-Miss Pass · Goodhart's Law · Gray Failure · Explain One Row
10. **[AI & Agent Systems (7)](../playbooks/engineering-review-lenses.md#10-ai--agent-system-lenses)** — Could This Be Code? · Compounding Error · Independent Judge · Lethal Trifecta · Context Economics · Scaffold Half-Life · Ironies of Automation

---

## How to Run a 15-Minute Team Review

Project this checklist during a PR review, RFC walkthrough or incident retro:

1. **Write the 1-sentence user promise (2 min):** *"Every read started after profile save sees the new profile; unapproved customer drafts survive upgrade and rollback."*
2. **Run Gate 1 before reading implementation details (3 min):** Ask *Proportional Weight* and *Delete-First*: could a 400-line wrapper hierarchy collapse into a 25-line function, or could a static table replace branching `if/else`? If yes, stop and simplify first.
3. **Pick 1 attacking lens + 1 defending check (3 min):**
   * *PR / Bug fix:* `Proportional Weight` + `Near-Miss Pass` + `Interleavings`
   * *Migration / Schema / Config:* `Mixed-Version Window` + `Hyrum's Law` + `Data Is a Deploy`
   * *Latency / Cost spike:* `Little's Law` + `Utilization Knee` + `Work Amplification`
   * *AI / Agent workflow:* `Could This Be Code?` + `Lethal Trifecta` + `Independent Judge`
4. **Execute or specify the cheapest probe (5 min):** Mutate one branch to see if tests fail, pause between check and write, or test upgrade + rollback against non-empty historical rows (`python3 examples/test_decisions.py -v`).
5. **Write findings consequence-first (2 min):** Format as **`P0/P1/P2 · Measured/Traced · Consequence`**, show the trigger, check the strongest counterargument, propose the **most compact fix**, and keep unverified hunches in a separate *Open Questions (Suspected)* list.
