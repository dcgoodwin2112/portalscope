"""Check a complete search traversal using repeat and limit controls."""
from math import isfinite

from opendata_agent_check.aggregates import require


def traversal(captures, *, by_score=True):
    """Each key is (pass, page size). Each value holds total and ordered pages of (ID, score)."""
    require(set(captures) == {(i, limit) for i in (0, 1) for limit in (5, 8)})
    orders, scores, overlap = {}, {}, {}
    total = captures[0,5][0]
    require(type(total) is int and 0 < total <= 53)
    for key, (n, pages) in captures.items():
        _, size = key
        require(type(n) is int and n == total and len(pages) == (n+size-1)//size)
        ids = []
        for j,page in enumerate(pages):
            require(len(page) == min(size, n-size*j))
            for item, score in page:
                require(type(item) is str and item and type(score) in (int,float) and isfinite(score))
                require(scores.setdefault(item, score) == score)
                ids.append(item)
        orders[key] = ids
        overlap[key] = len(ids)-len(set(ids))
    return dict(total=total, repeated=all(orders[0,k]==orders[1,k] for k in (5,8)),
                same_order=all(orders[j,5]==orders[j,8] for j in (0,1)),
                duplicates={k:max(overlap[i,k] for i in (0,1)) for k in (5,8)},
                descending=all(all(scores[a] >= scores[b] for a,b in zip(ids,ids[1:]))
                               for ids in orders.values()) if by_score else None)
