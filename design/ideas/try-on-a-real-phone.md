# Try it on a real phone, once it is on the owner's host

The owner puts it on a host of their own first and tries it there with Herdr Mobile on an iPhone, thoroughly (the owner's
call, 2026-12-27). Until now, this version was tried with stand-ins for the phone alone, also through a real sshd and Gateway.
Android isn't tried: there is none here.

## Before

- `docs/setup.md`, step by step: is anything missing there? If the host has an older one, also by its old name, `horda-phone`: `sudo ./setup remove` with
  the `setup` of that version, up to ed2cf64.
- Each VM that is to be seen needs herdr-core 0.1.23 or newer, and lingering for its user, else its terminals end when the
  phone leaves (`R_protocol`).
- For a full picture: one VM with a terminal in one of its projects, and one with projects and no terminal.
- **If it goes badly,** the two commands under "If the phone is lost" in `docs/use.md` shut it out at once.

## The projects' empty spaces

On trial, see "An empty space" in `D_layout`.

1. **Connect, and wait some ten seconds.** Are the empty spaces shown, and those with terminals as before?
   (`Q_empty_space`)
2. **Start a terminal in an empty space.** Does it start in that project's folder, and stay in that space?
3. **End it.** Does the space go, or is it empty again?
4. **"New space":** are the projects' folders offered, also of spaces that the phone took away? (`Q_new_space`)
5. **Kill the app, and connect again.** Are the folders still known? Do the spaces come and go? (`Q_flicker`)
6. **With all projects there:** is a terminal that waits for the user still found among them? (`Q_too_many`)

What follows from it:

- **Shown, and useful:** keep it; `D_layout` and `docs/use.md` lose "on trial" and "not yet".
- **Taken away, but their folders are kept:** as good, says the owner.
- **Taken away and forgotten:** take it out again, or one space for each VM alone, below.
- **Too many:** fewer, those with a terminal or a commit lately.
- **In any case, a VM without a project or a terminal has no space,** so no terminal can be started there from the phone.
  A space for its home would mend that, by one line in `VM.spaces`.

**What came out, 2026-12-28:** 1 and 2 work. After 3, the phone takes all empty spaces away but that one, which is
fine with the owner. They are a bit of a clutter, so once "Browse" works, look at them again: are they still needed?

## Browse

"New space", then "Browse", asks for the home folder, and is told `/`. The command that lists a folder isn't known yet
(`D_known_commands`), nor whether the app copes with `/` for a home. Tap it, take what
comes after `an unknown command` from the log, and answer that: `/` with the VMs in it, and a VM's folders from the VM
itself, by a command of our own with the folder as an argument.

## All else

- **What worked with the first version:** typing, a new terminal, a new space, a space renamed, a minute locked.
- **What was never tried:** a terminal ended in the app, and a night's sleep.
- **Two that look alike:** a VM may give its terminal any name, also that of another VM's. Is it always seen whose a
  terminal is, also where the app shows neither its space nor its folder? If not, the VM's name goes before the terminal's as
  well. The same for two terminals without a name in one space, and for worktrees of one name in two projects.
- **A VM that comes and goes:** what does the app do when one is shut down, started, and cut off again and again?

## The log, `sudo journalctl -t horda-herdr`

- `web: 12 projects` is what was found. How long after `web: connected` is it? (`Q_search`)
- `web: the phone took 12 empty spaces away, 0 are left`: it wrote the layout back without them.
- `an unknown command`: one of the app's, to be answered.
- `refused: unknown_method`, after `asks` and a name: a method that was cut and is needed after all.
- `web: its projects weren't found`, `a bug`, any other `refused`: to be looked into.

What the app does goes into `R_herdr_mobile`; then this file goes, and with it what the README and `docs/index.md` say of a prototype.
