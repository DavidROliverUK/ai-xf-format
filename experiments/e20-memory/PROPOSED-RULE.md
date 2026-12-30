# Proposed rule: trust does not rise through derivation

**Released in v0.7 as SPEC §7.7, which is now the text to follow.** This file is the text that was tested.

For SPEC §7.1. No new field.

**Basis.** The basis of a concept is the targets of its own `derived-from` links, and only those. An `imported` copy is already covered by §9.6. A link written on the other side as `source-of` does not count.

- A basis concept that has a `merged-into` link is replaced by the concept it was merged into, and so on until one that was not merged (§6.6). If that chain leads nowhere or round in a circle, the basis concept **cannot be found**.
- If the result is the concept itself, it is left out of the basis.

**Tier with basis.** A consumer that shows or acts on a concept's trust tier MUST work it out with its basis:

1. Take the concept's current verification events (§7.1). Drop any that is earlier than the `generated.at` of a concept directly in its basis. If a basis concept has a `generated` with no valid `at`, drop them all, because none can be shown to have come after its last change (§7.1, v0.6.1).
2. If a `human:` event is left, the tier is **human-reviewed**, whatever the basis holds. The person answers for it, and nothing further back is looked at.
3. If no event is left, the tier is **unverified**.
4. Otherwise the tier is **machine-confirmed** only if every concept in the basis was found and has itself a tier with basis of machine-confirmed or human-reviewed. If not, it is **unverified**.
5. A concept may not be used to prove itself. If working out step 4 for a concept leads back to that concept, it is **unverified**, even when something else in the loop has good support from outside. Only a person's review (step 2) breaks a loop.

**Check again.** A concept is marked *check again* when anything in its basis, or in the basis of that, at any depth:

- has `status: deprecated`;
- is past its `stale_after`, or has one that cannot be read;
- is at either end of a `contradicts` link whose `state` is not `resolved`; or
- cannot be found.

The search goes on past a person's review, so step 2 does not stop it. The concept's own state is never a reason, even in a loop, because a reader sees that for themselves. The mark does not change the tier.

**For writers.** A program that writes a concept on an agent's behalf SHOULD add the `derived-from` links itself, from what the agent was given to read. An agent that leaves a link out would otherwise raise its own trust. A program that merges concepts SHOULD copy the absorbed concept's `derived-from` links to the survivor.

**Known gaps.** A link that was left out, or a merge whose links were not copied, still hides where a claim came from. A `withheld` marker (§6.1) does not say which kind of link was removed, so it does not count, and a consumer SHOULD show it. Every field is plain text, so whoever can write a file can forge a review.

## Changes since the pre-registered text, all on 2026-12-30

1. **After the first run.** The basis included every concept merged into this one. That took away a valid human review in `examples/`.
2. **After an independent implementation.** Written from the text alone, it differed from `rule.py` in 395 of 2,000 random bundles, and its author listed 20 places where the text could be read two ways. The text was rewritten to settle them. Two were faults in the rule: `imported` was in the basis, which made every imported copy unverified unless its source was also held; and merging a source away dropped reviews of what was made from it.
3. **After a second independent implementation**, written by a different agent from the text as changed in 2. It agreed with `rule.py` on all 4,000 random bundles. Its author still found the sentence about loops easy to misread, so step 5 was reworded. What it asks for did not change.
