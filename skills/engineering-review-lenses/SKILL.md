---
name: engineering-review-lenses
description: >-
  Review a PR, system design, migration, incident, performance problem or
  agent workflow using focused probes. Use when asked to find regressions,
  check a design assumption, or decide whether a proposed change is safe.
---

# Engineering Review Lenses

Work read-only by default. Use the [local playbook](playbook.md) beside this file as a reference (if `playbook.md` contains a relative path string on a checkout without symlinks, open that target). Read only the entries needed for the decision.

1. **Set scope.** Use the requested mode or choose the closest row below. Identify the affected user and one concrete guarantee, including the time or version boundary. Cite a caller, test or requirement. State any assumption.
2. **Choose a probe.** Check premise and simplicity first—do not polish scaffolding that should be deleted or collapsed, but still check it for data loss and leaked authority. Pick one or two relevant lenses, read their decision rules in `playbook.md` and identify a plausible reason the apparent defect could be harmless.
3. **Test the claim.** Check the trigger, mechanism and observable consequence. Use a scratch copy and synthetic inputs for mutations. Keep disruptive checks isolated and authorized. If a probe is unavailable, trace the path and name the missing evidence. Never invent runs or numbers.
4. **Try to disprove it.** Check for guards, unreachable states and acceptable tradeoffs. Verify that a negative probe catches a known failure where possible. If it misses the control, report the limitation.
5. **Stop when the decision is supported.** Merge duplicate causes. Rank by harm, reach, likelihood, recoverability and permanent carrying cost. Collapsing 400 lines of generated bloat into 30 direct lines beats patching around the bloat. Avoid quotas and votes.

## Choose the scope

| Mode | Start with | Finish when you can explain |
|---|---|---|
| PR | Proportional Weight, Near-Miss Pass, Interleavings | Whether the change earns its weight and what breaks compared with the base |
| Architecture | Change Coupling, Single Source of Truth | Which boundary causes repeated work or conflicts |
| Performance | Critical Path, USE Method | What limits the representative workload or which baseline is missing |
| Simplification | Delete-First, Simple vs. Easy, Proportional Weight, Chesterton's Fence | What fails if removed or un-braided, including on recovery |
| Reliability | Adversarial Pre-Mortem, Idempotency | Who owns cleanup, replay and recovery after interruption |
| Migration | Mixed-Version Window, Hyrum's Law | Which supported reads and writes survive upgrade, restart and rollback |
| Design | Requirement Provenance, Cheapest Disproof | Which experiment could reverse an expensive commitment |
| Agent | Independent Judge, Ironies of Automation | Whether a known error is caught and a valid action passes |

## Report

Lead with actionable findings in priority order. For each, give **priority · evidence · consequence**, then the location (`file:line` or design clause), trigger, mechanism, strongest counterargument, most compact safe fix and verification. Include quantities when supported. For a PR, separate any pre-existing risks from introduced defects.

- **Severity** follows the project's scale if available. Otherwise use P0 for catastrophic or irreversible harm (including freezing bloated or wrong abstractions into a one-way public, storage or wire boundary), P1 for material correctness/availability impact or non-compact generated code (wrappers, speculative flags, dead fallbacks, tangled state—even in private modules) where a direct implementation satisfies the contract, P2 for bounded runtime/resource waste in already-compact code, P3 for minor micro-polish on compact code.
- **Evidence** is *Measured* when you ran a reproducible check or *Traced* when the cited path establishes the failure. Put *Suspected* risks under open questions with the check that would settle them.
- If no finding survives, state what you checked, how you validated it and what remains untested. Omit empty sections.

<!-- catalog:start -->
## 60 lenses in playbook order

- **1. Architecture & Complexity** Essential vs. Accidental Complexity · Inversion / Delete-First Design · 10× / 100× Scale Stress Test (and 0.1× Shrink Test) · Data Gravity (Push Computation to the Right Boundary) · Make Illegal States Unrepresentable · Requirement Provenance · Chesterton's Fence · Change Coupling
- **2. Software Design & Simplicity** Proportional Weight · Simple vs. Easy · Honest Names & Units · Deep Modules vs. Shallow Wrappers · Could This Be Data? · Local Reasoning · Gall's Law · Resource Lifecycle & Cancellation · Parse, Don't Validate & Error Semantics · Hidden Mutation, Time & Order Coupling · Behavioral Substitutability
- **3. Distributed Systems & Correctness** Failure-Mode / Adversarial Pre-Mortem · Idempotency, Replayability & Monotonicity · Single Source of Truth & Split-Brain Audit · Interleavings & Check-Then-Act · End-to-End Argument
- **4. Performance & Resource Efficiency** Work Amplification / Zero-Waste Ratio · Mechanical Sympathy · Critical Path & Amdahl's Law · Little's Law & Pipeline Concurrency · Tail Latency & Skew Analysis · USE Method · Cold-Start & Control-Plane Overhead · Utilization Knee
- **5. Economics & Day-2 Operations** Unit Economics · Day-2 / On-Call Operability · Blast Radius & Coupling Audit · Carrying Cost & Innovation Tokens
- **6. Overload & Recovery** Backpressure & Bounded Queues · Metastable Failure · Static Stability · Ruin & Restore
- **7. Change & Evolution** One-Way vs. Two-Way Doors · Hyrum's Law · Mixed-Version Window · Data Is a Deploy
- **8. Security & Trust** Confused Deputy · Stolen Key Drill · Transitive Trust · Toxic Data
- **9. Evidence & Verification** Cheapest Disproof · Near-Miss Pass · Goodhart's Law · Gray Failure · Explain One Row
- **10. AI & Agent System** Could This Be Code? · Compounding Error · Independent Judge · Lethal Trifecta · Context Economics · Scaffold Half-Life · Ironies of Automation
<!-- catalog:end -->
