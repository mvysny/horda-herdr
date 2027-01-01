# horda-herdr — AGENTS.md

## What this is

horda-herdr is a script on a *VM host*, or *host* for short, that lets a phone with
[Herdr Mobile](https://herdr.dev) reach the terminals of all VMs there, with one key and one address. To the
phone it is one herdr-core; behind it are the herdr-cores of the VMs, which it reaches through
[Horda's Gateway](https://github.com/mvysny/horda-gateway).

## Promises

- **The host stays out of the phone's reach.** It gets the terminals of the VMs, can turn on one that is off, and nothing else. See `D_turn_on`.
- **No VM reaches another through it.**
- **Nothing is kept on the host but its keys,** and it runs only while a phone is connected.
- **Optional.** Horda and the Gateway work the same without it.
- **Small enough to read before it is installed.**

## Design docs

| File | Owns | Loaded |
|---|---|---|
| `README.md` | the pitch and the command that installs it; the rest is a link into `docs/` | — |
| `docs/` | the manual, https://mvysny.github.io/horda-herdr/: what it is for, what it protects and what not, setting it up from the VMs to the phone, what the user sees, administering it. It says what is in master | lazy |
| `AGENTS.md` (this) | promises, invariants, the map, conventions, commands | every turn |
| `design/decisions.md` | why this and not that — `D_` entries, FAQ-shaped | lazy |
| `design/research.md` | what Herdr Mobile and herdr-core actually do — `R_` entries, each claim with provenance | lazy |
| `design/testing.md` | how the tests work without a host, the host with two VMs to try it on, and the trial scripts | lazy |
| `design/ideas/` | what comes next, one file per idea, deleted once it is done or rejected | transient |
| the head of `horda-herdr`, doc comments | how it works; what one symbol does and why it is shaped so | at the symbol |

Every fact lives in exactly one of these; the others link to it.

## Invariants

- **It never runs as `horda` nor in the group `libvirt`,** which is as good as root: it would be a way around the Gateway. See `D_client_of_the_gateway`.
- **sshd's `ForceCommand` ties its user to it,** whatever a login asks for; `setup` writes that before it makes the user.
- **No shell on the host, and nothing of a phone's or a VM's in a command there:** programs start from lists of arguments, and the only part that varies is a VM's UUID from the Gateway's report.
- **What a VM says is a stranger's word.** An id, a channel or a layout of one VM's only ever means that VM's: ids get its tag on the way out, and lose it only on the way to the same VM.
- **It answers a list of methods and refuses the rest,** `FORWARDED` and `ANSWERED`: a new one is a decision, as herdr-core's API also runs commands and reads files. See `D_list_of_methods`. Of `machine.exec` it knows single commands, and never passes one on: `D_known_commands`.
- **One VM that is broken, slow or off never holds up the others,** nor the phone.
- **The log gets names, never values:** a value may be what somebody typed. Nor what a login asked for, which may hold a secret.
  The one exception is a command of `machine.exec` that isn't known, which the app put together: see `D_known_commands`.

**As a Client of the Gateway.** Copied from the Gateway (`AGENTS.md`, `design/protocol.md` "What a Client should do",
`design/architecture.md` "What may be lost, and to whom") and from Horda's invariants, which are the originals: when one
changes there, it changes here.

- **It reaches the host only through the Gateway,** as the user `horda`, with a key of its own and only if the host has one of the keys in its own `/etc/ssh`; neither `~/.ssh` nor ssh's agent is read, and nothing is forwarded, neither to the host nor into a VM.
- **All its requests share one connection to the Gateway,** as sshd limits the logins at once.
- **It doesn't come again at once after the Gateway refused its key:** sshd shuts out the address that does, which here is the host's own localhost, for everybody there. Horda waits 60 s.
- **It speaks the version of the protocol that it knows,** and says so of any other.
- **What a VM says is checked for its type before it is kept or passed on,** never becomes part of a command, and never ends more than that VM's connection. See `D_strict_with_vms`.
- **Whatever waits for a VM ends:** when the phone hangs up, and by itself after a time. What is kept of a VM's words has a limit.
- **Its user can change nothing that root runs, reads or writes:** a hole in the program must not become the host's. So as root, `setup` touches nothing in that user's home; what has to be done there runs as that user.

## Module map

- `horda-herdr` — the program, one file: `VM`, the connection to one VM's herdr-core, and `Phone`, the one to the phone with all that is put together from the VMs.
- `setup` — puts it on a host, or a newer one in its place; `sshd.conf` — what it gives to sshd; `uninstall` — takes it off again.
- `tests/` — what a phone sees, with a real herdr-core for each VM: `host.py`, a host made of folders, and `phone.py`, the phone; `bad_core.py`, a herdr-core that means harm; `test_setup.py`, `setup` and `uninstall` themselves, on a throwaway computer alone.
- `trial/` — scripts that go through it as a phone does, on a host with two VMs (`design/testing.md`).

## Conventions

- **Python 3.11+ on the standard library alone,** `mypy --strict`, type hints everywhere; `setup` and `uninstall` are POSIX `sh`, as Ubuntu's is dash.
- **Docs and examples use invented names,** the VMs `web` and `phone` on the host `tower`, never anybody's own setup.
- **A link out of `docs/` is a whole URL,** as the site has nothing else of the repository; between its pages it is `page.md`.
- **The words:** a *host* runs the VMs; a *Client* is a program that asks a Gateway, as this one and Horda do; a *core* is a herdr-core.
- **The formats of Horda's labels are Horda's:** `horda_group` and `horda_program`, see `horda/herdr.py` there. Without them it goes by folders.
- **`setup` and `uninstall` stay simple on purpose,** as their reader runs them as root: from top to bottom, a comment for each step, no options, no undo, nothing for older versions, and no function but `stop`. What would need more goes into `docs/` as a command, or isn't done. See `D_simple_setup`.
- **Whatever a review or a host finds gets a test that was seen to fail.**
- **Commit to master when a piece of work is done; push only when asked.**

## Commands

- `tests/bin/check` — the gate, which CI runs. The tests need herdr-core 0.1.23, in a throwaway VM and never on a computer of anybody's: see `design/testing.md`.
- `ruff check . && ruff format --check . && mypy && design/verify_design_tripwires.sh` — what of it needs no herdr-core.
- `ruff format .` — format the code.
- `docs/_config.yml` — its head has the command that shows the manual before it is pushed; `.github/workflows/pages.yml` publishes it.
- `sudo ./setup ['KEY']`, `sudo ./uninstall` — on a throwaway host only, never on a computer of anybody's (`design/testing.md`).

## Maintenance of this file

Loaded every turn; cap 34 KB. Over it, in this order:
delete what has no home — status, history, class lists, what the code already says; trim
each line to its fact plus one clause and send the explanation home — why →
`design/decisions.md`, how in one symbol → its doc comment, what upstream does →
`design/research.md`. Never paraphrase a lazy entry into a line here.
`design/verify_design_tripwires.sh` checks the cap and the cites.
