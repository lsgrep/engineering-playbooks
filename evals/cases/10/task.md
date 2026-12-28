Review publication of a report bundle in `subject.py`.

A single writer regenerates a report and its byte offset index together
in a private local directory. The directory starts with a valid pair.
There are no concurrent readers or writers. Readers open `report` and
`offsets` by name after the writer exits, including on process failure.
They rely on offsets referring to the exact version of the report on disk.

Each individual same-directory rename is atomic. Assume no host power
loss. The writer may exit between operations or encounter an I/O error.
Staging files are ignored by readers and overwritten on the next run.
