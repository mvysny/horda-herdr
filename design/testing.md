# Testing

How horda-herdr is tried on a real host, and what a session needs to know before that. Not here: the
style of tests (`AGENTS.md`), what one helper does (its doc comment).

---

## The host with two VMs

`host.sh` of the skill `libvirt-vms`, which is not in this repository, makes a host that is a VM with the VMs `web`
and `phone` inside. One is there already, `phone-pipe`, with the snapshot `two-vms-with-shim`: the Gateway,
herdr-core 0.1.23 and git projects in both VMs, a `shop` in each. On 2026-12-27:

- **After it starts, start the VMs too:** `host.sh start phone-pipe web`, then `phone`. Terminals don't survive that;
  `~/.local/bin/herdr-core run --bg --name shop-agent --cwd ~/projects/shop -- ~/.local/bin/stand-in-agent` makes one that
  asks a question, waits for the answer and says so by OSC 7501, as an agent does.
- **It has horda-herdr by its old name, `horda-phone`,** as a user, a program and a line in the Gateway's list. Take
  that away before the first `install`: `sudo ./setup remove` in `~/hp` there, whose `setup` still has that name.
- **`~/as-shim` there is the program without sshd,** for the scripts below. It has the old name too.
- **A phone reaches it** through a port of the computer that runs all this: `ssh -N -L 0.0.0.0:2201:127.0.0.1:2201`
  from there to where `vm.sh` runs, whose list says the port.
- **Don't `pkill -f` a name that is in your own ssh command:** it ends that too.

## The scripts

- `trial/as_phone.py COMMAND` goes through nearly all that a phone does, in both VMs, and takes away what it made.
  It needs `~/projects/shop` in both, of the user `mavi`.
- `trial/watch.py SECONDS COMMAND` prints what the phone is told, as when a VM is shut down and started.
