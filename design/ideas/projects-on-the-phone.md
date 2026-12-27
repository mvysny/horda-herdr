# The VMs' projects on the phone

The owner, 2026-12-27: a space for every project that is found in the VMs, with Horda's search for them? Or no
spaces at first, but a list of the projects' folders for the phone?

**A list can't be sent:** herdr-core's protocol has nothing for it, and "New space" offers the folders that
terminals are in. So a folder gets to the phone by a terminal or by a space, and nothing else.

**A VM without a terminal is worse off than a project without a space:** it has no space at all, so nothing on the
phone names a folder of it, and unless the app takes a typed one, no terminal can be started there.

## To try first, on a real phone

- `Q_empty_space`: does Herdr Mobile show a space without tabs, and start a terminal in it? It takes a space away
  with its last terminal, so perhaps it drops them, or writes the layout back without them. Hirte leaves empty ones out.
- `Q_new_space`: does "New space" offer the folder of a space, too, or only those of terminals? Can a folder be typed?

## If the app shows them

- **First one space for each VM, its home,** while the VM has no terminal: that closes the hole above, needs no
  search, and is a few lines in `VM.spaces`.
- **Then projects, but not all:** the owner's home has 79 (`D_projects` in Horda), and as many spaces for each VM would
  bury the few with an agent that waits. Those of Horda's recent folders would be the right ones, but only the
  computer that Horda runs on has that list.
- **The search is Horda's `LIST_COMMAND` and `parse_listing`,** `horda/folders.py`, some 60 lines, under the same license.
  It runs as one more `run` of the Gateway's for each VM and connection, takes up to 8 seconds in a big home, and what it
  prints is a stranger's word.
- An empty space must not go into the VM's own document when the phone writes the layout back.

## If it doesn't

A terminal for each VM that is always there, or a program in it that lists the projects and opens the one picked,
is all that is left. Either is more than this program should do by itself.
