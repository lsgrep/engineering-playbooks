def request(send, message):
    for attempt in range(3):
        try:
            return send(message)
        except TimeoutError:
            if attempt == 2:
                raise


def deliver(send, message):
    for attempt in range(3):
        try:
            return request(send, message)
        except TimeoutError:
            if attempt == 2:
                raise
