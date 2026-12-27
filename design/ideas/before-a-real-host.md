# Before it goes on a real host

In this order.

1. **Mend what the review of 2026-12-27 found,** against the rules in `AGENTS.md`. Each gets a test that was seen to fail:
   a core that misbehaves can be a script, `VM.core_is` in `tests/host.py`. *Tried* means with such a core, and where
   it says sshd, with a real one in a container.

   **The host**
   - **`setup install`, run again as for an update, follows what the user `horda-herdr` left in its home.** Tried: with a
     symlink there, `chown "$STATE"/*` gave it a file of root's in `/etc`, `known_hosts` was written over another, and a
     changed `id_ed25519.pub` put a stranger's key into the Gateway's list, which `remove` leaves there. So a hole in the
     program is root at the next update. The home and the keys should be root's, the private one readable by the group,
     with one folder in it, for ssh's sockets, that is the user's.
   - **A VM can fill the host's memory,** and the kernel may then end another VM. Tried: 300 MB within seconds, by an event
     without an end in `VM._line`, and by big events in `Phone._waiting`, which counts events and not bytes. The number of
     terminals has no limit either. Limits for these, and one for the whole process, as by `RLIMIT_AS`.
   - **When a later install fails its check, `undo` takes sshd's file away while the user is there,** untied from the next
     reload of sshd on. Tried: `sshd -T` then has no `ForceCommand` and `.ssh/authorized_keys`, in a home that is the
     user's. Put the file back that was there.
   - `remove` says nothing when `id_ed25519.pub` is gone and the key stays in the Gateway's list. Tried.
   - `setup` takes a user `horda-herdr` who was there before, whatever its home and its groups; the Gateway's doesn't.

   **One VM against the others and the phone**
   - **One bad record ends all VMs.** Tried, also with sshd: a `created` event whose `created_ms` is a string, or that is no
     object, makes `VM.spaces` fail in each `Phone.lay_out`, whoever calls it. `Phone._follow_host` ends by that and takes
     the shared connection along: the good VM was gone from the phone, the bad one was there.
   - **An attach answered with a channel that is no number ends the phone's connection,** at its first key. Tried.
   - **A VM that sends past its credit does as well:** more than `MOST_WAITING` for a phone that reads slowly. Tried.
   - **A `doc.set` that a VM never answers holds `Phone._writing` for ever:** no VM's layout changes any more, and one that is
     off stays in it. Tried. An error there also leaves the VMs after it unwritten.
   - **A space with a tab but no terminal, in a folder that isn't absolute, has every layout of the phone's refused.** Tried.
   - **The phone gets a VM's JSON as it is,** also `NaN`, which is no JSON. Tried; what the app does with that isn't known.
   - JSON that isn't an object raises an `AttributeError`, which `VM.follow` doesn't catch: that VM is gone until the
     phone connects again. Not tried.
   - A flood from one VM may keep the others waiting, as all share one loop and one stream to the phone. Not tried.
   - A pane of the VM's own layout with a terminal of a machine joined to its core is lost once the phone writes. Not tried.

   **The Gateway's rules for a Client**
   - **After a refused key it comes again every 5 s, and each VM's connection by itself too.** Tried with sshd: within 40 s
     it shut out `::1`, so also a Horda, or anybody's `ssh localhost`, on that host. It happens as the admin takes the key out
     of the list. The program can't tell a refusal, as ssh's stderr goes to `/dev/null`.
   - The report's `version` isn't looked at, and a report with a `problem`, which may lack VMs, ends those that it lacks.
   - A login's command is logged, up to 200 characters, and so is the name of a document that the phone asks for. The
     `kind` of a VM's error is logged as it is, at any length, and so are the names that the phone sends.
   - The environment of the login goes on to ssh; the Gateway empties its own but for a few names.
2. **With Horda:** its terminals in the spaces of its groups, by the label `horda_group`.
3. **On the phone,** what wasn't tried: the program since it was cut down, the app killed and started again, a terminal ended in the app, a night's sleep.
   And Android.
