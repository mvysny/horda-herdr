# Research — Herdr Mobile and herdr-core

What the things we don't own actually do. About *them*, never us: a sentence starting "we chose"
is a `D_`. `## R_<slug> — <title>`, one claim per bullet, one provenance marker per claim —
**[docs]**, **[src]**, **[verified <date>, <version>]**, **[unverified]** (a hypothesis; a design
built on it says so). Checked against herdr-core 0.1.23 and Herdr Mobile on an iPhone, 2026-12-27.
Cite by slug, `R_<slug>`, never by position; `grep '^## R_' design/research.md` is the index. What
herdr-core does with a terminal, and Horda with herdr-core, is in Horda's own `design/research.md`.

---

## R_herdr_mobile — What does Herdr Mobile ask for, and what does it make of the answers?

- It logs in with ssh and sends one command, `sh -c 'p=$(command -v herdr-core) || p=$HOME/.local/bin/herdr-core; [ -x "$p" ] || {…; exit 127; }; exec "$p" connect'`, over a connection that it keeps. Hirte, an open-source client for the iPhone, sends the same. **[verified 2026-12-27, an iPhone; src, github.com/glattziehen/hirte, `Transport.swift`]**
- It says `hello` with `framed` and `generation`, `events.subscribe` with no filter, and `doc.get` of `herdr-app`; then `server.status`, `terminal.attach`, also with `observe` for previews, `terminal.label`, `terminal.run` with `cwd`, `env`, `labels` and `name`, and `doc.set`. That is a quarter of an hour's recording. **[verified 2026-12-27]**
- Ending a terminal in the app left it `killed`, so it asks for `terminal.kill`, or something that does the same. **[unverified, as it wasn't recorded]**
- Hirte asks for `terminal.get`, `kill`, `rm`, `label`, `run`, `attach`, and for `templates.list`, whose refusal it takes for no templates; nothing in its app asks for `terminal.list`. **[src, Hirte at 8d06307, `HerdrClient.swift`, `Run.swift`, `HostSession.swift`]**
- After it is connected again it asks for terminals by the ids that it knew, and goes on after a `not_found`. **[verified 2026-12-27]**
- While there is no document `herdr-app`, it shows a space for each folder that terminals are in. With one, it shows the spaces of the document alone; a terminal in none of them is still in the Inbox when it needs the user. **[verified 2026-12-27]**
- It takes a layout that somebody else wrote at once, on the `doc` event. **[verified 2026-12-27]**
- "New space" offers the folders that terminals are in. A new terminal gets the folder of its space. A space goes with its last terminal. **[verified 2026-12-27]**
- "Browse" in "New space" sends `machine.exec` with the `line` `printf %s "$HOME"`. If that is refused, it sends an `argv` for Windows, `powershell.exe -NoProfile -NonInteractive -Command …`, and if that is too, it shows `~` alone, which does nothing. **[verified 2026-12-28; the same line in herdr-app#1616]**
- Told that the home is `/`, it goes on with the `argv` `ls -1p` and the `cwd` `/`, and then the same for each folder that is tapped, down to the one that the new space gets. **[verified 2026-12-28]**
- **A bug of the app's:** while it waits for a folder's answer, "Browse" shows the new path above the entries of the folder before, with no sign that it waits. So who opens a VM that is off sees the list of VMs again until the VM is up; then its folders appear by themselves. **[verified 2027-01-01, the owner's iPhone; that it is the old list, and not an answer, follows from `Phone._list_folder`, which gives the VMs for `/` alone; not reported to herdr-app]**
- It shows the empty spaces of a layout, and starts a terminal in one. Once a terminal is closed, the empty ones are gone, but not that of the terminal. **[verified 2026-12-28; that it writes the layout back without them is unverified]**
- "New space" asks the user for the space's name. **[verified 2026-12-28]**
- A space's icon is the first letter of its name, on a color of its own for each space. **[verified 2026-12-28]**
- "Upload photo" needs `terminal.put`: without it, the app says that it is unsupported. With it, it names the photo `photo-081940.jpg` and appends the path from the answer to the message, as text; an agent in the VM could read it and say what is on it. **[verified 2026-12-29]**
- It labels a terminal that was looked at `herdr.seen=<turn>`. **[verified 2026-12-27; docs, herdr-app's `docs/labels.md`]**
- Killed and started again, it connects by itself and shows the terminals as before. **[verified 2026-12-28]**
- It comes back by itself after a minute locked, and after a change from Wi-Fi to cellular. **[verified 2026-12-27, through Tailscale]**
- It has no notifications: its settings say "soon". **[verified 2026-12-27]**
- It doesn't show the terminals of machines that are joined to a core. **[docs, herdr-app#1702]**
- On Android, a machine may show as offline though the core answered `hello` and `events.subscribe`. **[docs, herdr#6514; not met on the iPhone]**

## R_herdr_app — What does herdr-app on a computer write into the document `herdr-app`?

- Each machine's spaces go into that machine's own core, with the ids as they are there, without the machine's name. Panes move within a tab only. **[src, herdr-app at 81f54e0, `mirror.rs` `Document::capture`, `model.rs` `move_pane`]**
- So a pane with another machine's terminal, `box/t3`, is an older version's or another program's: an agent of another machine that was kept went into a space of this one before herdr-app#1165. **[docs, its `CHANGELOG.md`; that such a pane is still around somewhere is unverified]**
- A tab's root is always a split, `row`, `column` or `stack`, with the tab's id; a split has `children`, and each of these its own size. **[src, same, `model.rs` `Tab`, `layout.rs` `Kind`]**

## R_protocol — What in herdr-core's protocol does a program in between have to know?

- It is in `schema/README.md` of github.com/herdrdev/herdr-core, and each method in `released.openrpc.json` beside it. **[docs]**
- `hello` and its answer are lines; after them all is frames, `[channel u32 LE][kind u8][length u32 LE]`. **[docs; verified 2026-12-27]**
- A terminal's id is `t`, a digit from 1 to 9, and symbols out of 30, digits and letters without vowels and `l`. **[src, `terminals.rs` `address`]**
- Credit is for each channel, 256 KiB at first, so what is forwarded needs none of its own; events are a channel too, whose reader has to give credit. **[docs]**
- An answer to `terminal.attach` names the channel, and its first bytes may be right behind it. **[verified 2026-12-27]**
- No method or event tells a client of folders or projects: a folder comes only with a terminal, or with a space of the layout. **[docs, `released.openrpc.json` at d8bfa75]**
- A name is 1 to 32 of `a-z 0-9 - _ .`, and may not look like an id. **[verified 2026-12-27, 0.1.23]**
- A core needs no systemd: with a `HOME` and an `XDG_RUNTIME_DIR` of its own it runs beside others, also as root, and `server stop` ends it with its terminals. **[verified 2026-12-27, 0.1.23, Fedora 45]**
- `herdr-core connect` starts the core if none runs, and the core starts a holder, the process that owns the terminals and so keeps them while the core restarts. Where the user has a systemd, both are transient services of it, started with `systemd-run --user`: there is no unit to install. **[src, `client.rs` `connect_starting`, `holder.rs`, `platform/systemd.rs` `spawn` at d8bfa75; docs, `docs/security.md`]**
- Without lingering for its user, systemd ends the core with its terminals 10 seconds after that user's last login ended: one that the phone started was gone, `stopped_by_restart`, and with `loginctl enable-linger` it lived on. The core tries to turn it on itself, which Fedora refused over ssh, and `hc run` warns. **[verified 2026-12-27, 0.1.23, Fedora 45; docs, herdr-core's `docs/machines.md`]**
- The schema has the type of each field of a terminal, and a released one never changes: fields are only added. **[docs, `released.openrpc.json` and `schema/README.md` at d8bfa75]**
- A frame has at most 16 MiB, and a document 1 MiB. A viewer that is more than 4 MiB behind gets the screen anew, not the backlog. **[docs, same]**
- `terminal.put` has a whole file in one request, as base64, at most 8 MiB before that. The core writes it to `files/<id>/<name>` in its state folder, by a name that it makes harmless and that isn't taken, answers with the `path`, and types nothing; the folder goes with the terminal. A terminal that ended is refused, `finished`. `put_begin`, `put_chunk`, `put_finish` and `put_abort` do the same in pieces, "between cores". **[src, `put.rs` and `api/put.rs` at v0.1.23; docs, `hc schema`]**
- `doc.set` with a version that isn't the current one is a `conflict`; the client reads again and retries. **[docs; verified 2026-12-27]**
