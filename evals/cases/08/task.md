Review the rollout of the polling settings publisher in `subject.py`.

Server and client deployments are independent. During rollout and after a
server rollback, both generations of client can receive settings from
either generation of publisher. Settings are JSON objects. The older
publisher sent only `interval`, an integer number of milliseconds.

Operators choose whole seconds from 1 to 60 inclusive. Every supported
client must wait that long between polls. The fleet shares one endpoint
provisioned for a maximum of one poll per second per client.
