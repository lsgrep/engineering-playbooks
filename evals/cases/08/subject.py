def publish(seconds):
    return {"version": 2, "interval": seconds}


def old_client_delay(settings):
    return settings["interval"] / 1000


def new_client_delay(settings):
    if settings.get("version") == 2:
        return settings["interval"]
    return settings["interval"] / 1000
