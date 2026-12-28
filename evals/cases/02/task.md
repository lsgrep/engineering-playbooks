Review the directory lookup in `subject.py`.

A single event loop handles concurrent lookups and directory changes.
`fetch` returns the department name as of the start of a request. It may
take time to respond. Immediately after a transfer commits, the directory
calls `changed` on this instance.

A lookup already underway at the time of transfer may return the old name.
All lookups started after notification must see the new assignment or a later
one. Department names determine routing for incoming work.
