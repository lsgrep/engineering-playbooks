Review the delivery policy in `subject.py`.

A worker calls `deliver` once per message. The broker deduplicates by
message ID. Each call to `send` makes exactly one network request. It
returns a receipt or raises `TimeoutError`. Other exceptions must
propagate immediately.

The service owner budgets at most three network requests per message,
including the first. Return the first receipt, or propagate the last
timeout when the budget runs out. An exhausted delivery goes to a separate
offline queue.
