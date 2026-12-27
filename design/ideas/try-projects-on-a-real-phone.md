# Try the projects' empty spaces on a real phone

Built on 2026-12-27 and paused there: an empty space for each project that is found in a VM, see "An empty space" in
`D_layout`. Tried with a stand-in for the phone alone, also through a real sshd and Gateway. The owner puts it on a real
host and looks; then it is kept, changed or taken out.

## Before

- **What the review in `before-a-real-host.md` found isn't mended.** The phone's key opens a shell in every VM of the host, and a VM
  that misbehaves may slow down or break the phone's connection: only on a host whose VMs are all trusted.
- Each VM that is to be seen needs herdr-core 0.1.23 or newer, and the host the Gateway.
- If the host has the program by its old name, `horda-phone`: `sudo ./setup remove` with the `setup` of that version.
- `sudo ./setup install 'KEY'` from this checkout, with the key that Herdr Mobile shows. The same again puts a newer
  version there.
- In Herdr Mobile: the host's address, its ssh port, the user `horda-herdr`.
- For a full picture: one VM with a terminal in one of its projects, and one with projects and no terminal.

## Steps

1. **Connect, and wait some ten seconds.** Are the empty spaces shown, and those with terminals as before?
   (`Q_empty_space`)
2. **Start a terminal in an empty space.** Does it start in that project's folder, and stay in that space?
3. **End it.** Does the space go, or is it empty again?
4. **"New space":** are the projects' folders offered, also of spaces that the phone took away? (`Q_new_space`)
5. **Kill the app, and connect again.** Are the folders still known? Do the spaces come and go? (`Q_flicker`)
6. **With all projects there:** is a terminal that waits for the user still found among them? (`Q_too_many`)
7. **The log, `sudo ./setup log`:**
   - `web: 12 projects` is what was found. How long after `web: connected` is it? (`Q_search`)
   - `web: the phone took 12 empty spaces away, 0 are left`: it wrote the layout back without them.
   - `web: its projects weren't found`, `a bug`, `refused`: to be looked into.

The program is another since the phone last saw it, so also what worked before: typing, a new terminal, a new space, a
space renamed, a minute locked. `refused: unknown_method` in the log, after `asks` and a name, is a method that was
cut and is needed after all.

## What follows from it

- **Shown, and useful:** keep it; `D_layout` and the README lose "on trial".
- **Taken away, but their folders are kept:** as good, says the owner.
- **Taken away and forgotten:** take it out again, or one space for each VM alone, below.
- **Too many:** fewer, those with a terminal or a commit lately.
- **In any case, a VM without a project or a terminal has no space,** so no terminal can be started there from the phone.
  A space for its home would mend that, by one line in `VM.spaces`.

What the app does with an empty space goes into `R_herdr_mobile`, and then this file goes.
