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

Works, on the owner's iPhone, 2026-12-28: from the VMs to any folder, a terminal in it, also the first one of a VM, and the
space goes with its last terminal. The way through a VM's `/` is long, which is fine with the owner for now; a tap on a
VM could lead to its home instead.

## A photo

Works, on the owner's phone, 2026-12-29. Not tried there: a big one, 6 MB or more, and typing while one is uploaded.

## Turning a VM on

Works, on the owner's iPhone, 2027-01-01: the app waits, and the VM's folders appear by themselves. What it shows meanwhile is a bug of its
own (`R_herdr_mobile`). Not seen yet: how long it waits at most, and what it shows after it gave up. Does a second tap work then, also if
the phone was locked while the VM booted?

## The week from 2026-12-28

The owner uses it as usual until about 2027-01-04, and watches the three below that are still open: a night's sleep, two that
look alike, and a VM that comes and goes. If they are fine, this file goes, and the word "prototype".

## All else

- **What worked with the first version:** typing, a new terminal, a new space, a space renamed, a minute locked.
- **The app killed and started again,** 2026-12-28: the log says `the phone left`, and it is back with all it had.
- **What was never tried:** a night's sleep.
- **`shop (web)` as the name of a space:** the icons are of use, and a new space gets the VM's name behind its own
  (2026-12-28). Is the VM still seen with a long name, also in the Inbox?
- **Two that look alike:** a VM may give its terminal any name, also that of another VM's. Is it always seen whose a
  terminal is, also where the app shows neither its space nor its folder? If not, the VM's name goes before the terminal's as
  well. The same for two terminals without a name in one space, and for worktrees of one name in two projects.
- **A VM that comes and goes:** what does the app do when one is shut down, started, and cut off again and again?

## The log, `sudo journalctl -t horda-herdr`

- `an unknown command`: one of the app's, to be answered.
- `refused: unknown_method`, after `asks` and a name: a method that was cut and is needed after all.
- `a bug`, any other `refused`: to be looked into.

What the app does goes into `R_herdr_mobile`; then this file goes, and with it what the README and `docs/index.md` say of a prototype.
