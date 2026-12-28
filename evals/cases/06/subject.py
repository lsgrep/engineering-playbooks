def alerts_enabled(record):
    mode = record.get("mode")
    if mode is None:
        return record.get("enabled", True)
    return mode == "all"
