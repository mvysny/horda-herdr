# Before it goes on a real host

In this order.

1. **Cut it down.** 966 lines, for a program that opens every VM and is to be read before it is installed. Which
   parts has the phone never used? `terminal.wait`, `keep`, `read`, `put`, `interrupt`, `terminal.list`,
   `templates.list` and `machine.list` are there by guess.
2. **Tests without a host:** a stand-in for the Gateway, that turns folders into VMs as Horda's `tests/hosts.py` does, and
   a real herdr-core for each, in its own `XDG_RUNTIME_DIR` (`R_herdr_core` in Horda). In CI, by its hash.
3. **A review,** above all of what a bad VM may do. Known so far, none tried:
   - An event without an end grows `VM._line` for ever, and a VM may have any number of terminals.
   - JSON that isn't an object raises an `AttributeError`, which `VM.follow` doesn't catch: that VM is gone until the
     phone connects again.
   - A flood from one VM may keep the others waiting, as all share one loop and one stream to the phone.
   - A pane of the VM's own layout with a terminal of a machine joined to its core is lost once the phone writes.
4. **With Horda:** its terminals in the spaces of its groups, by the label `horda_group`.
5. **On the phone,** what wasn't tried: the app killed and started again, a terminal ended in the app, a night's sleep.
   And Android.
6. A license, before it is published.
