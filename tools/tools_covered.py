"""Print every product core the ToolScope Pro channel has already used.

The TOOLS daily routine runs this BEFORE researching and treats every core it
prints as banned, together with close variants and synonyms. It merges every
source that has ever produced keywords or videos for ToolScope Pro:

  tools/published-long-videos.csv   long videos already live on the channel
  tools/keywords*.csv               TOOLS routine batches
  keywords-*.csv (repo root)        TSP routine batches (same channel)
  keywords-history.csv              early manual exclusions
  power-tools-keywords/*.csv        older power-tools routine batches

    python3 tools/tools_covered.py            # normalized cores, one per line
    python3 tools/tools_covered.py --raw      # source, original phrase, core
    python3 tools/tools_covered.py --check "cordless snow blower for gravel"

Exits non-zero if the published-videos file is missing, so a broken checkout
cannot silently produce an empty ban list.
"""
import csv, glob, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from covered import normalize  # same core rules as the TSP routine

TITLE_CUT = re.compile(r"\s*(?:\||–|—| - |:|🔥|❄️|🌿|🔋|⚡|🛠️|🪚|🔩|🔨|⚙️|⚒️|📏|✅|🏠|🧰|💪|🌱|🌲|😱)\s*.*$")
TITLE_LEAD = re.compile(r"^(?:✅\s*)?(?:the\s+)?(?:top\s+)?(?:\d+\s+)?(?:best|essential)?\s*", re.I)
TITLE_YEAR = re.compile(r"\b(?:of|in|for)?\s*20\d\d\b.*$", re.I)


def title_core(title):
    t = TITLE_CUT.sub("", title.strip())
    t = TITLE_YEAR.sub("", t)
    t = TITLE_LEAD.sub("", t)
    return normalize(t)


def read_col(path, *cols):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            for c in cols:
                v = (row.get(c) or "").strip()
                if v:
                    yield v
                    break


def collect():
    published = os.path.join(HERE, "published-long-videos.csv")
    if not os.path.exists(published):
        sys.exit("MISSING tools/published-long-videos.csv -- refusing to run with an incomplete ban list")
    out = []
    for t in read_col(published, "Title"):
        out.append(("published", t, title_core(t)))
    sources = [
        ("tools", glob.glob(os.path.join(HERE, "keywords*.csv")), ("Keyword",)),
        ("tsp", glob.glob(os.path.join(ROOT, "keywords-*.csv")), ("Keyword",)),
        ("history", glob.glob(os.path.join(ROOT, "keywords-history.csv")), ("product_key", "keyword")),
        ("power-tools", glob.glob(os.path.join(ROOT, "power-tools-keywords", "keywords-*.csv")),
         ("Level 3 Keyword", "Keyword")),
    ]
    for name, paths, cols in sources:
        for p in sorted(paths):
            for kw in read_col(p, *cols):
                out.append((name, kw, normalize(kw)))
    return [r for r in out if r[2]]


def main():
    rows = collect()
    if "--check" in sys.argv:
        q = normalize(sys.argv[sys.argv.index("--check") + 1])
        def contains(big, small):
            return re.search(r"\b" + re.escape(small) + r"\b", big) is not None
        # A multi-word banned core inside the query bans it ("cordless snow
        # blower" bans "cordless snow blower for gravel"). One-word cores such
        # as "router" only ban an exact match, else "router table" would die;
        # those and reverse matches are shown as CHECK for a manual call.
        banned = [r for r in rows if r[2] == q or (" " in r[2] and contains(q, r[2]))]
        near = [r for r in rows if r not in banned and (contains(q, r[2]) or contains(r[2], q))]
        print(f"core: {q}")
        print("BANNED" if banned else "CHECK (same product? decide)" if near else "free")
        for h in (banned or near)[:15]:
            print(f"  {h[0]}\t{h[1]}")
        return
    if "--raw" in sys.argv:
        for src, phrase, core in rows:
            print(f"{src}\t{phrase}\t{core}")
        return
    for core in sorted({r[2] for r in rows}):
        print(core)


if __name__ == "__main__":
    main()
