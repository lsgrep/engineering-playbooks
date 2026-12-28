def manifest(scans, fetch_dock):
    seen = set()
    pickups = []
    for depot, number in scans:
        if number in seen:
            continue
        seen.add(number)
        pickups.append((depot, number, fetch_dock(depot)))
    return pickups
