class Offline(Exception):
    pass


def read_segment(key, local, remote):
    try:
        return local.read(key)
    except Offline:
        return remote.read(key)
