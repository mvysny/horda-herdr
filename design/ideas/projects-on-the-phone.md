# The VMs' projects on the phone

Built on 2026-12-27, for a trial with a real phone: an empty space for each project, see "An empty space" in
`D_layout`. What is left is to look, and then to keep it, change it or take it out.

## What to look at

Connect, wait some ten seconds, then `sudo ./setup log`. `web: 12 projects` says what was found, and `the phone took 12
empty spaces away` that it writes the layout back without them.

- `Q_empty_space`: are the empty spaces shown, and can a terminal be started in one?
- `Q_new_space`: does "New space" offer their folders, also once the phone took the spaces away, and once it was
  connected again? If they are forgotten with the connection, taking them away is no help.
- `Q_flicker`: do they come and go with each connection, and is that a nuisance?
- `Q_too_many`: is what waits for the user still found among them? The owner's home has 79 projects.
- `Q_search`: how long does it take, and what does it cost the VMs, as each connection searches anew?

## If they are no good

- Fewer: those with a terminal lately, or with a commit lately.
- One space for each VM, its home. **A VM without a project or a terminal still has no space,** so no terminal can be
  started there from the phone: this would mend that in any case, by one line in `VM.spaces`.
