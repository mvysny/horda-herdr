# Try it on a real phone, once it is on the owner's host

The owner puts it on a host of their own first and tries it there with Herdr Mobile on an iPhone, thoroughly (the owner's
call, 2026-12-27). Until now, this version was tried with stand-ins for the phone alone, also through a real sshd and Gateway.
Android isn't tried: there is none here.

## Before

- `docs/setup.md`, step by step: is anything missing there? If the host has an older one, also by its old name, `horda-phone`: `sudo ./setup remove` with
  the `setup` of that version, up to ed2cf64.
- Each VM that is to be seen needs herdr-core 0.1.23 or newer, and lingering for its user, else its terminals end when the
  phone leaves (`R_protocol`).
- For a full picture: one VM with a terminal in one of its projects, and one with no terminal.
- **If it goes badly,** the two commands under "If the phone is lost" in `docs/use.md` shut it out at once.

## Browse

`D_known_commands` has how it works. "New space", then "Browse":

1. **Are the VMs shown,** and then their folders, down to a project? If not, the log has `an unknown command`.
2. **Pick one,** and start a terminal in it. Is it in that folder, and in a space of its own?
3. **End it.** Does the space go?
4. **A VM without any terminal:** can the first one be started there?
5. **Is it many taps?** From the VMs to a project it is `web`, `home`, `alice` and on. The home of a VM could be what is in it.

## All else

- **What worked with the first version:** typing, a new terminal, a new space, a space renamed, a minute locked.
- **What was never tried:** a terminal ended in the app, and a night's sleep.
- **Two that look alike:** a VM may give its terminal any name, also that of another VM's. Is it always seen whose a
  terminal is, also where the app shows neither its space nor its folder? If not, the VM's name goes before the terminal's as
  well. The same for two terminals without a name in one space, and for worktrees of one name in two projects.
- **A VM that comes and goes:** what does the app do when one is shut down, started, and cut off again and again?

## The log, `sudo journalctl -t horda-herdr`

- `an unknown command`: one of the app's, to be answered.
- `refused: unknown_method`, after `asks` and a name: a method that was cut and is needed after all.
- `a bug`, any other `refused`: to be looked into.

What the app does goes into `R_herdr_mobile`; then this file goes, and with it what the README and `docs/index.md` say of a prototype.
