Review the export worker in `subject.py` for Python 3.11.

One long-lived worker serves a shared render device on one asyncio event
loop. It must serialize renders. Each request has its own task. Clients can
disconnect at any point, cancelling that task. The renderer stops using
the device before returning or propagating any exception or cancellation.

Each request should propagate the renderer's outcome and leave the device
available for subsequent requests. The service has no second device.
