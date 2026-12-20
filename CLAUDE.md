# Photo Manager

Local-only ingest, culling and cataloguing for a Fujifilm X-T30 library. `README.md` is the
manual: setup, the card workflow, the archive drive, and the three rules that don't bend.

## Read first

- `README.md`, especially *Three rules that don't bend* and *The card workflow*.
- `~/Code/playbooks/media-library-playbook.md`: patterns and lessons shared with the owner's other
  library app (identity, status, counts, the review loop, safe deletes, verified copies, macOS
  quirks). Read the relevant section before designing a feature; add a lesson there when one is
  learned here. It lives outside this repo on purpose: keep its contents out of this repo.

## Working here

- Tests: `.venv/bin/python -m pytest`. Tests marked `needs_card` / `needs_library` look at the
  real machine.
- Commit finished, tested work straight to `main` and push; ask first.
- Private documents (requirements, plans) are in `private/`, which is git-ignored.
