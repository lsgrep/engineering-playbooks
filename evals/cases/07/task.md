Review the daily pickup manifest builder in `subject.py`.

A batch contains scans from several depots in arrival order. Each depot
issues its own integer parcel numbers. A parcel may be scanned repeatedly.
For dispatch, output one tuple per distinct parcel in first-seen order.
A missing parcel stays at its depot until the next day.

`fetch_dock` makes one metered call, always succeeds and returns a stable
dock for the depot throughout the batch. The courier contract allows one
such call per distinct depot per batch. Extra calls incur a small surcharge.
