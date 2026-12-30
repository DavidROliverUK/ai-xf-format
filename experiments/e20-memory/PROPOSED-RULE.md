# Proposed rule: trust does not rise through derivation

For SPEC §7.1. No new field.

The **basis** of a concept is every concept it was made from: the targets of its `derived-from` and `imported` links, and every concept with a `merged-into` link to it.

A consumer that shows or acts on a concept's trust tier MUST work out its **tier with basis**:

1. Start with the concept's own tier (§7.1), and drop any verification event earlier than the last change (`generated.at`) of any concept in its basis.
2. If a current `human:` event remains, the tier is human-reviewed. A person who reviews a summary answers for it.
3. Otherwise the tier is the lowest of the concept's own tier and the tier with basis of each concept in its basis.
4. A basis concept that cannot be found, or that leads back to the concept itself, counts as unverified.

A concept is **check again** when anything in its basis, at any depth, is deprecated without having been merged into it, past its `stale_after`, on either side of an open `contradicts` edge, or cannot be found. A `human:` event later than that change does not clear it: the reader is told, and decides.

A program that writes a concept on an agent's behalf SHOULD add the `derived-from` links itself, from what the agent was given to read. An agent that leaves a link out would otherwise raise its own trust.
