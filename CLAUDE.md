# CLAUDE.md

This repository belongs to Clear Signal.

## The two purposes of Clear Signal

- **Contract Validation**: making sure a working agreement is not broken, in both directions. **Using** endpoints (also third-party ones): can I still use them as before? **Serving** endpoints: will a change break a consumer? **A spec is not required.** It helps, but tests run against a non-production environment catch problems early without one.
- **Spec Conformance**: does the implementation behave as the spec says, with no drift? **Serving** endpoints: I have a spec and my implementation must match it. **Using** endpoints: does the API I rely on match its published spec, so I catch problems early?

The official names are **Contract Validation** and **Spec Conformance** (owner, 2026-11-30). "API" in front is implied and not needed. Do not write "Spec Conformance Testing" or "Conformance Check" as the name of the purpose; names of pages, commands and buttons are unchanged until the owner decides otherwise.

A missing spec: in Contract Validation (scenarios and requests outside a Spec Conformance check) it is **information**, never a warning or failure. Where a spec is needed or named (a Spec Conformance check, or a spec that was asked for) and it does not exist, it is a **problem**.

Both purposes are equal. Documentation, UI text, the website, courses and proposals must not shrink the product to spec conformance, and must not present a spec as a requirement for Contract Validation. Say honestly how far a check reaches: without a spec, only what the tests assert is checked, and only the consumer needs those tests cover are protected. Do not use "contract testing" alone (it suggests Pact-style consumer-driven testing); use the two terms above.

## Related repositories

These repositories belong to one project (github.com/fuvito) and are cloned side by side in the same folder, so each is reachable as `../<name>`:

- `api-workbench`: the app: desktop and `clrsig`
- `api-workbench-sandbox`: test targets for the app
- `api-workbench-failure-catalog`: deliberately broken APIs, checked against the app (this repository)
- `api-workbench-enterprise`: commercial edition
- `api-workbench-web`: website; deployed by hand, so a push does not go live
- `clrsig-project-notes`: course material and project notes

When a change in one needs a change in another, make it there too, then commit and push it in that repository.

- Pull first and follow that repository's own `CLAUDE.md` or `AGENTS.md`.
- Commit only your own changes; leave files someone else has not committed.

The `clear-signal*` repositories are a different project.
