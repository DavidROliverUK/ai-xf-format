"""python3 -m unittest test_rule"""
import unittest
from rule import Bundle
M = lambda d: [dict(by="process:p", at=f"2026-01-{d:02}T01:00:00Z")]
H = lambda d: [dict(by="human:a", at=f"2026-01-{d:02}T02:00:00Z")]
def n(day, ver=None, frm=(), **k): return dict(type="Claim", generated=dict(by="a/1", at=f"2026-01-{day:02}T00:00:00Z"), **({"verified": ver} if ver else {}), links=[dict(rel="derived-from", to=t) for t in frm] + k.pop("links", []), **k)
class T(unittest.TestCase):
    def tier(self, i="x", **notes): return Bundle(notes).tier(i)
    def test_lowest_wins(self): self.assertEqual(self.tier(a=n(1, M(1)), b=n(1), x=n(2, M(2), ["a", "b"])), "unverified")
    def test_all_sound(self): self.assertEqual(self.tier(a=n(1, M(1)), b=n(1, H(1)), x=n(2, M(2), ["a", "b"])), "machine-confirmed")
    def test_never_raised(self): self.assertEqual(self.tier(a=n(1, H(1)), x=n(2, None, ["a"])), "unverified")
    def test_deep(self): self.assertEqual(self.tier(a=n(1), b=n(2, M(2), ["a"]), c=n(3, M(3), ["b"]), x=n(4, M(4), ["c"])), "unverified")
    def test_person_answers_for_it(self): self.assertEqual(self.tier(a=n(1), x=n(2, H(2), ["a"])), "human-reviewed")
    def test_person_read_it_before_the_source_changed(self): self.assertEqual(self.tier(a=n(9, M(9)), x=n(2, H(2), ["a"])), "unverified")
    def test_loop(self): self.assertEqual(self.tier(a=n(1, M(1), ["x"]), x=n(2, M(2), ["a"])), "unverified")
    def test_missing(self): self.assertEqual(self.tier(x=n(2, M(2), ["gone"])), "unverified")
    def test_alias(self): self.assertEqual(self.tier(a=n(1, M(1), aliases=["old-a"]), x=n(2, M(2), ["old-a"])), "machine-confirmed")
    def test_loop_through_a_review(self): self.assertEqual(self.tier(a=n(1, H(3), ["x"]), x=n(2, M(4), ["a"])), "machine-confirmed")
    def test_undated_basis(self): self.assertEqual(self.tier(a=dict(type="Claim", generated=dict(by="a/1"), verified=H(1)), x=n(2, H(2), ["a"])), "unverified")
    def test_merging_a_source_keeps_reviews(self): self.assertEqual(self.tier(c=n(1, M(1)), a=n(9, None, status="deprecated", links=[dict(rel="merged-into", to="c")]), x=n(2, H(2), ["a"])), "human-reviewed")
    def test_import_is_not_basis(self): self.assertEqual(self.tier(x=n(2, M(2), links=[dict(rel="imported", to="other/x")])), "machine-confirmed")
    def test_own_state_is_no_reason(self): self.assertEqual(Bundle(dict(a=n(1, M(1), ["x"]), x=n(2, M(2), ["a"], status="deprecated"))).again("x"), [])
    def test_no_basis_is_unchanged(self): self.assertEqual(self.tier(x=n(2, M(2))), "machine-confirmed")
    def test_tombstone_leaves_survivor_alone(self): self.assertEqual(self.tier(d=n(9, H(9), status="deprecated", links=[dict(rel="merged-into", to="x")]), x=n(2, H(2))), "human-reviewed")
    def test_again(self):
        for k in (dict(status="deprecated"), dict(stale_after="2026-02-01T00:00:00Z"), dict(stale_after="rubbish"), dict(links=[dict(rel="contradicts", to="z")])):
            self.assertTrue(Bundle(dict(z=n(1, M(1)), a=n(1, M(1), **k), b=n(2, M(2), ["a"]), x=n(3, H(3), ["b"]))).again("x"), k)
    def test_again_merged_basis_lives_on(self): self.assertEqual(Bundle(dict(c=n(1, M(1)), a=n(1, M(1), status="deprecated", links=[dict(rel="merged-into", to="c")]), x=n(2, M(2), ["a"]))).again("x"), [])
if __name__ == "__main__": unittest.main()
