# Future work

Open problems: what is still to find out or to do. Each says why it waits
and what closing it would take. Deliberate deferrals - what was knowingly
left as it is - are in [DEFERRED.md](DEFERRED.md).

## CI held on billing

The account's GitHub Actions jobs fail at once on billing ("recent
account payments have failed or your spending limit needs to be
increased"), as in Chat-Session-Agent-Mk5 since 2026-10-28. So
`test.yml` fails on every push until that is fixed; `tests/check.py
quick` run by hand is the only check. Closing it: fix the payment or
raise the spending limit, then re-run the latest `test` run.

## No test past the contract check

Tier 0 checks that a theme's `theme.json` matches the contract, not that
the cuts are right: nothing holds [ninepatch](kakaotheme/ninepatch.py),
[icons](kakaotheme/icons.py) or [ground](kakaotheme/ground.py) to a known
output. A golden per step (a small theme in `tests/`, its cut PNGs
compared pixel for pixel) would make them Tier 0; until then a build and
a look at the preview (Tier 1) is the check.
