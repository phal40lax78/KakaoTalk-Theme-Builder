# Deferred

Deliberate deferrals: what was knowingly left as it is, and why. Open
problems - what is still to find out or to do - are in
[FUTURE_WORK.md](FUTURE_WORK.md).

Each entry gives its **Scope** (what is left as it is, and where in the
code), why it was deferred, and **Revisit when** - the trigger that reopens
it - with what closing it would take where that is known. The code it
touches carries a `Deferred: DEFERRED.md "<title>"` comment naming the
entry. A defect that matches an entry here is known and deferred: leave it
unless its trigger is met or the decision is reopened.

## Cutter caches keyed by stat, not content

**Scope:** the worker's bubble and icon caches,
[serve.cache_key](kakaotheme/serve.py), key each source file by its size
and modification time only. The design asked for a sha1 fallback when
only the mtime moved.

Why: a file touched without a change, or a restored copy with a new
mtime, costs one needless cut (about 0.3 s); it never gives a stale one.
Hashing every source on every edit costs more than the rare extra cut.

**Revisit when** a re-cut from a touched file shows as a noticeable wait
in use. Closing it: on a size match with an mtime miss, compare a sha1 of
the file kept beside the cached entry.
