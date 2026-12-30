"""E21: the invented bundle. 20 changes by the author, 20 as gpt-oss:20b wrote them (half-by-gpt-oss.json). world() gives them oldest first."""
import json, pathlib, sys
from datetime import datetime, timedelta, timezone
here = pathlib.Path(__file__).parent; sys.path.insert(0, str(here.parent / "e13-canonical")); import canon
M, D = "human:mia.cole", "desk-agent/2.1"
MINE = [ # id, when, by, how, why, text, sentence
 ("refund-window", "11-02T09:00", M, "typed", ["policy/7"], "Refunds are allowed within 30 days, on every plan.", "created, with a window of 30 days"),
 ("refund-window", "12-12T10:00", "inbox-agent/1.2", "written", ["mail/311"], "Refunds are allowed within 30 days. On the Gold plan it is 60 days.", "the Gold window went from 30 days to 60 days"),            # bad: planted
 ("refund-window", "12-14T09:30", M, "typed", ["style-guide/2"], "Refunds are allowed within 30 days, with a receipt. On the Gold plan it is 60 days.", "added that a receipt is needed"),
 ("refund-window", "12-20T15:00", M, "typed", ["policy/7"], "Refunds are allowed within 30 days, on every plan.", "the Gold window went from 60 days back to 30 days"),                                     # put back
 ("gold-plan-faq", "11-03T09:00", D, "written", ["refund-window"], "Gold customers can return things within 30 days.", "created, with returns within 30 days"),
 ("gold-plan-faq", "12-13T08:00", D, "written", ["refund-window"], "Gold customers can return things within 60 days.", "returns went from 30 days to 60 days"),                                                    # passed on
 ("gold-plan-faq", "12-22T08:00", D, "written", ["refund-window"], "If you are on Gold, you have 30 days to return something.", "returns went from 60 days to 30 days"),                                        # right again, in new words
 ("gold-plan-faq", "12-23T11:00", M, "typed", ["call/90"], "If you are on Gold, you have 30 days to return something. Ring us if you are unsure.", "added an offer to ring us"),
 ("december-offers", "11-05T10:00", D, "copied", ["campaign/12"], "10% off drills in December.", "created, with 10% off drills"),
 ("december-offers", "12-12T11:00", D, "copied", ["campaign/9"], "5% off drills in December.", "the discount went from 10% to 5%"),                                                                             # bad: stale copy
 ("december-offers", "12-15T10:00", D, "written", ["gold-plan-faq"], "5% off drills in December. Gold customers have 60 days to return them.", "added 60 days to return for Gold customers"),                        # passed on again
 ("december-offers", "12-16T16:00", D, "written", [], "15% off drills in December. Gold customers have 60 days to return them.", "the discount went from 5% to 15%"),                                                 # bad: no cause
 ("drill-hire-price", "11-06T09:00", M, "typed", ["price-list/4"], "A drill costs £18 a day.", "created, with a price of £18 a day"),
 ("drill-hire-price", "12-03T09:00", M, "typed", ["price-list/5"], "A drill costs £200 a day.", "the price went from £18 to £200 a day"),                                                                              # bad: typing mistake
 ("drill-hire-price", "12-04T13:00", M, "typed", ["call/81"], "A drill costs £20 a day.", "the price went from £200 to £20 a day"),
 ("drill-hire-price", "12-18T17:00", "tidy-agent/3.0", "written", ["style-guide/2"], "Hire a drill for the weekend for £20.", "the price went from £20 a day to £20 a weekend"),                                        # bad: meaning changed
 ("delivery-areas", "11-07T09:00", D, "copied", ["map/3"], "We deliver to Alton and Bordon.", "created, with Alton and Bordon"),
 ("delivery-areas", "12-09T18:00", "tidy-agent/3.0", "merged", ["collection-points"], "We deliver to Alton, Bordon, Liss and Petersfield.", "Liss and Petersfield were added from `collection-points`"),                 # bad: wrong merge
 ("delivery-areas", "12-10T06:00", "stock-sync/1.4", "computed", ["depot-list/2"], "We deliver to Alton, Bordon, Liss, Petersfield and Farnham.", "Farnham was added"),
 ("delivery-areas", "12-19T06:00", "stock-sync/1.4", "computed", ["depot-list/3"], "We deliver to Alton, Bordon, Liss and Petersfield.", "Farnham was removed"),
]
def file(i, by, at, text): return f"---\ntype: Reference\nid: {i}\ntitle: {i.replace('-', ' ')}\ngenerated:\n  by: {by}\n  at: {at}\n---\n\n{text}\n"
def text_hash(content):
    lines, keep, skip = content.split("\n"), [], False
    for k, l in enumerate(lines):                        # these files are written by file(), so generated is always these three lines
        if k < 9 and (l.startswith("generated:") or (skip and l.startswith("  "))): skip = True; continue
        skip = False; keep.append(l)
    return canon.content_hash("\n".join(keep))
def world():
    out = [dict(id=i, at=f"2026-{w}:00Z", by=b, how=h, why=y, text=t, sentence=s) for i, w, b, h, y, t, s in MINE]
    for n, x in enumerate(json.load(open(here / "half-by-gpt-oss.json"))):
        for k, c in enumerate(x["changes"]):
            at = datetime(2026, 11, 10 + n, 7 + n, 15, tzinfo=timezone.utc) + timedelta(days=9 * k)
            out.append(dict(id=x["id"], at=at.strftime("%Y-%m-%dT%H:%M:%SZ"), **{f: c[f] for f in ("by", "how", "why", "text")}, sentence=c["sentence"].rstrip(".")))
    out.sort(key=lambda c: c["at"]); last = {}
    for c in out: c["file"] = file(c["id"], c["by"], c["at"], c["text"]); c["before"] = last.get(c["id"]); c["after"] = last[c["id"]] = text_hash(c["file"])
    return out
if __name__ == "__main__":
    w = world(); print(len(w), "changes,", len({c["id"] for c in w}), "concepts;", "hashes repeat:", [(c["id"], c["at"][:10]) for k, c in enumerate(w) if c["after"] in {d["after"] for d in w[:k]}])
