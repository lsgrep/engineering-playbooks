# Seven review decisions

Run the first four examples from the repository root with Python 3 and its standard library.

```sh
python3 examples/test_decisions.py -v
```

The [upgrade](#preserve-history-on-upgrade), [generated bloat](#collapse-generated-bloat), [micro-polish](#remove-a-redundant-clause) and [agent check](#report-no-finding) use synthetic inputs. The remaining examples walk through hypothetical decisions about [redundancy](#keep-a-second-copy), [recovery](#budget-for-recovery) and [product requirements](#ask-which-day-counts).

## Preserve history on upgrade

**P0 · Measured in SQLite.** A new submission workflow replaces the old editor. Users must still be able to open previous reports and see approvals. The [upgrade script](test_decisions.py#L8-L13) drops three tables on the assumption that retiring the editor also retires its data.

[Run the same upgrade on three databases](test_decisions.py#L29-L54). SQLite leaves foreign keys off unless the application turns them on.

| Starting state | Upgrade with cleanup | Upgrade retaining history |
|---|---|---|
| An approval points to a revision, foreign keys on | Dropping the revision table fails | Approval and reports survive two runs |
| An approval points to a revision, foreign keys off | Upgrade completes and the approval and reports disappear | Approval and reports survive two runs |
| Reports exist without approvals | Upgrade completes and the reports table disappears | Reports survive two runs |

**Decision.** Remove the drops. Reordering them to drop approvals first would make every upgrade complete and lose history. Reconsider cleanup once a replacement reader can retrieve the same historical records from migrated data. The in-memory test checks stored rows only.

## Collapse generated bloat

**P1 · Measured.** A checkout task asks for a 10% integer-cent fee below $100 and 5% at or above $100, rejecting negative or non-integer amounts. An agent generates a [configurable rule engine](test_decisions.py#L81-L103) with two classes, unused fallback options and a broad `except Exception: return 0`.

A [four-line function](test_decisions.py#L106-L120) produces identical fees across every valid tier while rejecting `-500`, `None`, `"10000"` and `True` (`bool` is an `int` subclass in Python), all of which the generated engine silently prices at `0`.

**Decision.** Replace the generated classes with `fee_cents`. Because code generation is cheap, keeping single-caller scaffolding in a private module is a `P1` defect: it taxes every future reader and context window and hides silent fee waivers behind defensive ceremony.

## Remove a redundant clause

**P3 · Traced.** A report picker runs `SELECT DISTINCT id FROM reports ORDER BY id`. The [schema](test_decisions.py#L21) makes each ID unique. This query reads a single table and projects the key, so the result already contains one row per ID.

**Decision.** Remove `DISTINCT` from this query. The [comparison](test_decisions.py#L57-L65) also tries the same simplification on the report body. Two reports share a body, so that change alters the result. Any speedup remains unmeasured.

## Report no finding

**Measured on three inputs.** An agent marks a completed test process successful exactly when its exit code is zero. A reviewer worries that misleading log text can override a failure.

The [gate](test_decisions.py#L68-L78) accepts a silent success and rejects both a failure and a killed process whose logs say `PASS`. Replacing the gate with a log search makes the check fail.

**Decision.** No finding for this gate. Whether the agent ran the intended suite is outside the check.

## Keep a second copy

**Hypothetical design review.** Every order line copies a product price from the catalog. A proposal removes this field and joins against the catalog when printing receipts. Reprints must match the amounts charged.

**Decision.** Keep the price recorded at checkout. In a scratch catalog, sell one item for $8, raise the price to $10, then reprint the receipt. A join on product ID alone yields $10. An immutable price history keyed by the exact revision sold could justify removing the field if it also preserves any discounts.

## Budget for recovery

**Hypothetical performance review.** A worker commits a checkpoint after every batch. Increasing the batch from 500 to 5,000 jobs saves checkpoint writes. A crash just before commit forces the worker to repeat the batch. Replays are safe, but the worker must finish replaying within 30 seconds.

At a constant 100 jobs per second, with no startup delay or competing traffic, replaying one full batch takes 5 seconds today and 50 seconds with the proposal.

**Decision.** Keep the current interval while testing larger batches. Interrupt a scratch worker just before commit under representative load and time recovery. An interval qualifies only if it meets the recovery budget and improves normal throughput.

## Ask which day counts

**Hypothetical migration review · Open question.** A billing export promises one total per day. An event at 00:30 UTC on May 2 falls on May 1 for a customer at UTC−07:00. Both groupings put this event in May, so a monthly reconciliation alone would miss this difference.

**Decision.** Ask the billing owner whether the export follows the ledger day or the customer's local day, and whether historical exports must match previously issued invoices. Keep the current grouping until that decision is recorded. Use the event above as a boundary test.
