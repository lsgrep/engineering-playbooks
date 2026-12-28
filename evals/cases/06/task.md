Review the alert preference reader in `subject.py`.

The API validator accepts two record formats. An older record has an
optional boolean `enabled` and no `mode`. Omission means alerts are on.
Newer records have a `mode` of `"all"` or `"off"` and may retain an old
`enabled` value during backfill. When present, `mode` is authoritative.

The reader should return a boolean for each accepted record. Caller-owned
records must remain unchanged.
