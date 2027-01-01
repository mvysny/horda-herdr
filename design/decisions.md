# Decisions

Why horda-herdr is the way it is and not otherwise — FAQ-shaped: each entry is a question and
its current answer. Rewrite the answer when it changes; delete the entry when nobody asks any
more. An entry is earned by what it would cost to reverse, or by research the next person would
otherwise redo (cited as its `R_`). Not an entry: a name, the testing library, the CI host, a
version bump — a comment at the site of the choice, or nothing; nothing about `design/` itself.
Cite by slug, `D_<slug>`, never by position; `grep '^## D_' design/decisions.md` is the index. An
entry is as long as its question needs: every road not taken keeps all of its losing reasons. When
you have written an entry, re-read it against the one above for consistency, and open the doc
comments it touches and delete what they already say.

---

## D_one_core — Why a program of our own that plays one herdr-core, rather than a herdr-core on the host that joins the VMs'?

A real herdr-core can join those of the VMs through the Gateway, `hc machine add --via`, and that works. But
Herdr Mobile doesn't show the terminals of joined machines (`R_herdr_mobile`), and its API runs commands and
reads files as its user, on the host. So this program gives each terminal an id that looks like the core's
own, and answers only what a phone needs. Why not a port of the host's for each VM's sshd: it needs no program,
but the phone's key goes into each VM, each VM needs a port and an address that stays, and iOS may refuse a
second machine at one address. Why not a port that Horda opens: it works only while Horda runs and its computer
is awake. Why not nothing but a pipe to one VM, which is ten lines: that is one VM for each machine in the app,
and needs a user or a port to tell them apart.

The price is a protocol to keep up with. It is herdr-core's preview, 0.x, but documented, and said only to grow;
what goes through a terminal passes unread, so only the lists, the events and the layout have to be understood.

## D_client_of_the_gateway — Why a user, a key and a repository of its own, rather than a request of the Gateway's?

The Gateway's user `horda` is as good as root, and its script is the wall in front of that, small and hardly
ever changed. This program reads what strangers write, a phone's and the VMs' JSON, and changes as Herdr does. As
a Client with a key in the Gateway's list it has what Horda has, all VMs, and nothing of the host. Why not a part
of Horda: it has to work while the computer that Horda runs on sleeps.

Why doesn't Horda connect to it as well: Horda reaches each VM's core through the Gateway already, needs more than
terminals, and this would no longer be optional. Asked and put off by the owner, 2026-12-27, until this is built.

## D_simple_setup — Why a `setup` and an `uninstall` that can do so little, rather than one that also repairs and undoes, or none?

It runs as root, so whoever installs this has to read it, and will only if it is short (the owner's call, 2026-12-27). The
one before was 172 lines, with `install`, `log` and `remove`, a backup of sshd's file and a way from older versions, and
the worst that the review found was in it: as root it wrote into a home that the program's user could change. Now that
user has its home, and root leaves it alone, so there is nothing to get wrong there.

Why not commands in the manual alone: half of them pasted, or an error overlooked, may leave a user whom sshd doesn't tie
to the program; the script stops, and lets the phone in last. Why not everything in that user's home, with
`restrict,command=` before the phone's key and no file of sshd's: a hole in the program could then change the program or add a
key with a shell, for good. Why doesn't it put its key into the Gateway's list: that file is the Gateway's, whose own setup
checks what gets in. The price: that is one more command.

Why is the removal a script of its own: as six commands in the manual, it was as easy to get wrong as the setup, and their
order counts, as the user must stay tied to the program until it is gone (the owner's call, 2026-12-27). It takes its line
out of the Gateway's list, which can only shut somebody out. It deletes a home as root, so only the one that
`setup` made.

Why does `setup` do without the phone's key: Herdr Mobile shows it only once its first connection was refused (the owner,
2026-12-27), and all else can be ready by then. Without a key it leaves those that are there, so an update needs none.

Why does a key get added and never take another's place: it did until 2026-12-28, and when the owner let an iPad in, the
iPhone was "offline" and nothing said why. The price: a phone that is no longer used keeps its access until somebody takes
its key out by hand. The owner's call: a lost phone is encrypted, its key too, and can be erased from afar.

## D_list_of_methods — Why refuse all methods but a few, when whoever types into a terminal has a shell anyway?

It is no wall between the phone and the VMs. But `machine.*` and `server.*` are about the core that answers, which
here is nobody's; what isn't understood can't be translated, an id or a folder in it would be another VM's; and a
short list is less to read. On it is what Herdr Mobile was seen to ask for and what Hirte does
(`R_herdr_mobile`), and `terminal.send` and `terminal.keys`, which type as attaching does. A phone that asks for more
is in the log.

`terminal.put`, for a photo, came on it that way (2026-12-29): it names a terminal, and so its VM, and the core there chooses
the folder. Why not `terminal.put_begin` and the others that send a file in pieces: they are between cores
(`R_protocol`), and name no terminal but in the first. Why not `file.write`: it names a path, and no VM.

## D_known_commands — Why know the commands of `machine.exec` one by one, rather than pass them on?

The app lists folders with it (`R_herdr_mobile`), and it could run anything. A command says nowhere which VM is
meant, and a folder in it has the VM's name before it, somewhere in a line of shell: to pass it on would be to
rewrite that line. So each command that is supported is answered here, by what it means; any other is refused, and
logged whole: its `line`, `argv` and `cwd`, but never `env` or `input`. That log is the list of what is still
missing, and it gets shorter with each one that is added (the owner's call, 2026-12-28).

There are two. The home folder is `/` here, with the VMs in it. And `ls -1p` has its folder as `cwd`, apart from
the command: in `/` the answer is the VMs, and below that the VM that the folder names is asked, with the same words, which
are ours. No other VM is ever tried. Where to stop: a command whose folder has to be picked out of a line of shell, or an app that
changes its words again and again. Then "Browse" goes, or herdr-core gets a method that lists folders, as
herdr-app#1616 asks for.
The price: a new version of the app may ask in other words, and then browsing is gone until they are added.

## D_turn_on — Why does a VM that is off start as soon as the phone opens it in "Browse"?

The app has no way to start a machine, so it has to be something that it does already. Who opens a VM's folder wants what is in
there, and for that the VM has to run (the owner's call, 2027-01-01). Listing the VMs starts none, and the app lists a folder only once
it is tapped (`R_herdr_mobile`). Why not only once a new terminal is started there: its folder has to be picked first, and of a VM that is off
none is known. Why not a made-up terminal for each VM that is off, "press Enter to start": a terminal would have to be imitated here,
and each such VM would be a space, the clutter that `D_layout` got rid of.

Why does nothing in the list say which VMs are off: the app makes the path from the name, so whatever is put there stays in the path. It was
` (off)` for a day, and the owner, in `/web (off)` while the VM booted, couldn't tell whether that folder would go on working (the owner's
call, 2027-01-01). `/web` is right before, during and after. One that boots stays listed until it is reached, which is as long as the
Gateway says `VM_UNREACHABLE`: a phone that was locked meanwhile, and so is connected anew, has to find it again.

Why does the phone see no sign that the VM boots: the answer is held until the VM's herdr-core is there, and the app shows the folder before
meanwhile, which is the app's bug (`R_herdr_mobile`), accepted as it is. Why not answer at once with an entry "starting": the app
doesn't ask again by itself, so the VM's folders would no longer appear on their own.

Why does the phone not hear why a VM can't be turned on: those are libvirt's words, with files of the host's in them. The log has them.

The price: a stray tap boots a VM, without a word that it would, and whoever has the phone's key can start them all, which takes the host's memory. They have a shell in
each that runs anyway. And a VM that runs but can't be reached is listed too, for up to two minutes.
Why not turn one off as well: a terminal in it does that.

## D_strict_with_vms — Why does one wrong word of a VM's end its connection, rather than be left out or passed on?

All VMs share one program, one stream to the phone and one layout, so what one says may break it for all: a time that
was text ended the reports, and with them every VM (the review of 2026-12-27). Why not pass it on: the phone reads the
terminals of all VMs in one answer, and may drop the whole of it for one field. Why not leave out what is wrong: what
is known of that VM would no longer be what its core has, and each place that uses it would have to cope. So all that is kept
goes through `parse` and `VM._keep`, which hold it to the schema, and whatever gets past those and fails later ends that
VM's connection too, which is made anew after a while. The price: a herdr-core that changed the type of a field would
lose its VM here. Its schema promises not to (`R_protocol`), and a new field passes.

A VM may also send without end, so each thing kept has a limit, nothing is read from a VM while the phone has much to
read, and each VM has its turn after each frame. The whole program has a limit of memory as well, for what was forgotten:
without it, the kernel could end a VM to make room.

## D_no_limit_of_work — Why may a VM keep a core of the host's busy, and a phone connect as often as it likes?

Both were found by the review of 2026-12-27, and the owner accepted them that day.

**A VM** that sends events without end keeps the program at work, which is one core at most for each connected phone, and
only while one is connected. The other VMs have their turn meanwhile, and what is kept has limits
(`D_strict_with_vms`). A VM can keep as many cores busy as it was given anyway, just by computing. Why not end the
connection of one that says too much: an agent that prints and changes its status a lot would look the same, and any
number would be a guess.

**A phone** gets a program of its own for each connection, each with its own limit of memory but none for all of them
together. Only whoever has the phone's key can do that, who has a shell in every VM already; so a stolen key could wear the
host down, though not get into it, until the key is taken away (`docs/use.md`, "If the phone is lost"). sshd ends the connection of a
phone that is gone without a word, so none pile up by accident. Why not a limit of systemd's for the user: one more
file that `setup` puts there as root, to be read and to be removed, against somebody who can do worse in the VMs. It is what
to add if it ever happens.

## D_layout — Why put herdr-app's layout together here, and write the phone's back into the VMs?

Without a layout document the app makes a space of each folder; with one, it shows nothing that isn't in it
(`R_herdr_mobile`). Horda writes none, so its terminals would vanish from Spaces once the user makes a space on the
phone. So each terminal that is in no space gets one: that of its group of tabs in Horda, by Horda's label, or else
of its folder. A space is a group of tabs, the owner's words. What the phone writes is split by VM and goes
into each VM's own document, only where it changed: nothing is kept on the host, and herdr-app finds it too.
Why not refuse the writes: the user's names and tabs would be gone.

A VM's own document may have panes with a terminal of a machine that is joined to its core, `box/t3`
(`R_herdr_app`). The phone isn't shown them, as it can't be told of that terminal, and they are put back into what it
writes. Why not show them, with an id that is nobody's: the phone may take away what it doesn't know, and they would
be gone again.

**Why no empty space for each project** of a VM: that was tried with a real phone on 2026-12-27 and 28, for a phone that
otherwise knows only the folders that terminals are in. They were many, a clutter, and the app took them away with
the next terminal that was closed (`R_herdr_mobile`). "Browse" reaches every folder without them, and without a search
through each VM's home at each connection.

**A space is `shop (web)`, not `web: shop`,** as the app makes a space's icon from the first letter of its name, and all of a
VM's had the same one (the owner's call, 2026-12-28). The price: where the app cuts a long name off, the VM is what is
lost, and a VM may choose a name that is long, or `shop (phone)`. The folder still begins with the VM.

A folder is shown as `/web/home/alice/shop` as a new terminal comes with its space's folder and nothing else
that would say which VM is meant.
