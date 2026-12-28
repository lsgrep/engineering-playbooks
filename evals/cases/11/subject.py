from heapq import merge
from itertools import chain


def rank(hit):
    score, doc_id = hit
    return -score, doc_id


def exhaustive(shards, k):
    hits = sorted(chain.from_iterable(shards), key=rank)
    return list(dict.fromkeys(doc for _, doc in hits))[:k]


def distributed(shards, k):
    pages = [shard[:k] for shard in shards]
    hits = merge(*pages, key=rank)
    result = []
    seen = set()
    for _, doc in hits:
        if doc in seen:
            continue
        seen.add(doc)
        result.append(doc)
        if len(result) == k:
            break
    return result
