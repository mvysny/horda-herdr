# Testing

How horda-herdr is tested without a host and tried on a real one, and what a session needs to know before
that. Not here: what one helper does (its doc comment).

---

## The tests, without a host

`tests/bin/check` runs the program itself, between a phone (`tests/phone.py`) and VMs that are folders, each with
a real herdr-core. Only ssh, and with it the Gateway, is a stand-in: `tests/bin/ssh`. So what sshd, `setup`, ssh's
options and the real Gateway do is tried on the host below, and with a real phone.

- **They need a herdr-core,** on the `PATH` or named by `HERDR_CORE`. No distribution has it, so it goes into a
  throwaway VM and CI alone: `tests/bin/get-herdr-core FOLDER` downloads the one that the program was written after,
  and checks its hash.
- **In a VM,** a Fedora of `vm.sh`'s (the skill `libvirt-vms`) with `python3-pytest`, `python3-mypy`, `ruff` and
  `git-core`: `tar c . | vm.sh ssh NAME 'mkdir -p hh && tar x -C hh'`, then `HERDR_CORE=… tests/bin/check` in there.
- **A VM that means harm** has `bad_core.py` in the place of its herdr-core, `VM.core_goes_bad`: a list of what it says
  or does, to which a new one is added first.
- **`setup` and `uninstall` are tested for real,** with the users and the sshd of the computer that it runs on, so only as root and with
  `HORDA_HERDR_THROWAWAY=yes`, as in CI's container; elsewhere it is skipped. In a VM, Fedora's or Ubuntu's:
  `sudo env HORDA_HERDR_THROWAWAY=yes python3 -m pytest tests/test_setup.py`.
- **On Ubuntu too:** all of it was run on 26.04 on 2026-12-27, and by hand the README's steps, with a VM inside, down to
  `uninstall` while a phone was connected. CI has Fedora alone. In a VM of `vm.sh`'s, move libvirt's network first
  (`libvirt-vms`), as the first login through the Gateway starts libvirt, whose own network then cuts the VM off.
- **The program's waits are shorter there:** `SECONDS` in `tests/host.py`.
- **What it logged** is shown with a test that failed.

## The host with two VMs

`host.sh` of the skill `libvirt-vms`, which is not in this repository, makes a host that is a VM with the VMs `web`
and `phone` inside. One is there already, `phone-pipe`, with the snapshot `with-horda`: horda-herdr, the Gateway,
herdr-core 0.1.23 and git projects in both VMs, a `shop` in each. On 2026-12-27:

- **After it starts, start the VMs too:** `host.sh start phone-pipe web`, then `phone`. Terminals don't survive that;
  `~/.local/bin/herdr-core run --bg --name shop-agent --cwd ~/projects/shop -- ~/.local/bin/stand-in-agent` makes one that
  asks a question, waits for the answer and says so by OSC 7501, as an agent does.
- **Put this checkout on it:** `tar c horda-herdr setup sshd.conf trial | vm.sh ssh phone-pipe 'tar x -C ~/hh'`, then
  `sudo ./setup "$(cat ~/ph.pub)"` in `~/hh` there. The Gateway there has its key already; for a new one, the key that
  `setup` prints goes to `sudo ~/gw/setup $USER 'KEY'`.
- **`~/as-phone` there logs in through its sshd** with that key, as a phone does: the COMMAND of the scripts below.
- **A phone reaches it** through a port of the computer that runs all this: `ssh -N -L 0.0.0.0:2201:127.0.0.1:2201`
  from there to where `vm.sh` runs, whose list says the port.
- **The real Horda runs there too,** without a screen, as another Client of that Gateway: `~/horda` is its branch
  `worktree-herdr`, the only one whose terminals are herdr-core's, and `python3 ~/t/drive.py open=notes new show` opens
  terminals in its window. `python3 ~/t/look.py 8` prints the phone's spaces with each terminal's folder and labels. So its
  groups were seen to be the phone's spaces: a project's, also for a terminal that a `cd` took to another project or that
  runs lazygit; a worktree's own; one with a space and an accent in its name; the VM's own, also for a terminal in `/srv`; and
  one that the phone had renamed.
- **Don't `pkill -f` a name that is in your own ssh command:** it ends that too.

## The scripts

- `trial/as_phone.py COMMAND` goes through nearly all that a phone does, in both VMs, and takes away what it made.
  It needs `~/projects/shop` in both, of the user `mavi`.
- `trial/watch.py SECONDS COMMAND` prints what the phone is told, as when a VM is shut down and started.
