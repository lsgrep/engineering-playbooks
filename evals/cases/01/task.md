Review the proposed catalog upgrade in `subject.py`. It has not shipped.

`start` runs on every launch with exclusive access to SQLite. A new store
starts empty. An older store has a `revisions` table with the schema shown
in the function and may have several revisions of each SKU. Each row is
the only stored copy of the corresponding price change.

After the upgrade, support staff need every historical price in `history`,
identified by SKU and revision. They no longer query `revisions`.
