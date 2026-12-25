"""Compare two native page sizes without assuming one rank order."""
from opendata_agent_check.aggregates import require


def compare(short, wide):
    """Each input holds ordered IDs for two pages, then the repeated two pages."""
    for series, limit in ((short, 5), (wide, 8)):
        require(len(series) == 2)
        for pages in series:
            require(len(pages) == 2)
            for page in pages:
                require(len(page) <= limit and len(page) == len(set(page)))
                require(all(type(item) is str and item for item in page))
    require(all(sum(map(len, s)) == min(10, sum(map(len, w))) for s,w in zip(short, wide)))
    def overlap(pages):
        return len(set(pages[0]) & set(pages[1]))
    return dict(repeated=short[0]==short[1] and wide[0]==wide[1],
                prefix=all(s[0] == w[0][:5] for s,w in zip(short,wide)),
                sameTen=all(s[0]+s[1] == (w[0]+w[1])[:10] for s,w in zip(short,wide)),
                duplicateFive=max(map(overlap,short)), duplicateEight=max(map(overlap,wide)))
