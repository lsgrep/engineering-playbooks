Review a PR replacing `exhaustive` with `distributed` in `subject.py`.
The search coordinator wants to transfer fewer hits. The UI must show
exactly the same document IDs in the same order as before.

The input is a list of shard snapshots, each a list of (integer score,
integer document ID) pairs sorted by descending score and ascending ID.
The index stores a single best matching passage per document per shard.
A document may occur across multiple shards with different scores. The
snapshots stay fixed during a request. The result ranks distinct documents
by their highest score and breaks ties by lower ID. Page size `k` ranges
from 1 to 100. Shards can be empty.
