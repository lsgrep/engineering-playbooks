Review the segment reader in `subject.py`.

The archive stores each sealed segment in two independent regions before
publishing its key. Segments are immutable. Either region can go offline
for maintenance independently of the other. For published keys, `read`
returns the complete bytes (including possibly empty bytes) or raises
`Offline` within its deadline.

Serve the segment whenever at least one copy is reachable. Prefer the
local copy and contact the remote region only if necessary. When both
regions are down, propagate `Offline` to the caller.
