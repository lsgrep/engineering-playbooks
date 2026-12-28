Review the in-memory stock projection in `subject.py`.

One consumer processes events sequentially from a durable stream. Each SKU
has a nonnegative integer sequence number that increases with every change.
Events can arrive out of order or repeat. Repeated sequence numbers for a
SKU always have identical content. A quantity of `None` retires the SKU.
A later event can reintroduce it with any nonnegative stock, including zero.

Reads must reflect the highest sequence seen for the SKU. Missing and retired
SKUs should return `None`. The SKU catalog is bounded and the consumer
replays the entire stream before serving reads after a restart.
