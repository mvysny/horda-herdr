# horda-herdr

horda-herdr is a script on a *VM host*, or *host* for short, that lets a phone with
[Herdr Mobile](https://herdr.dev) reach the terminals of all VMs there, with one key and one address. To the
phone it is one herdr-core; behind it are the herdr-cores of the VMs, which it reaches through
[Horda's Gateway](https://github.com/mvysny/horda-gateway).

So Herdr Mobile has many VMs with no ssh tunnel or port to set up for any of them, also while your computer sleeps.

```
phone ──ssh as horda-herdr, the phone's key──▶ sshd on the host
                                                └─ horda-herdr, for as long as the phone is connected
                                                     └─ ssh as horda, its own key ──▶ the Gateway ──▶ herdr-core in each VM
```

**It is a prototype,** tried with an iPhone on a host made for that. Don't put it on a host that you care about
yet: see `design/ideas/try-on-a-real-phone.md`.

## What it needs

- A host with the Gateway set up, and herdr-core 0.1.23 or newer in each VM that is to be on the phone.
  VMs without it are left out.
- In each of these VMs, `sudo loginctl enable-linger $USER`, once, as the user whom the Gateway logs in as. Else its terminals
  end some seconds after the last login does, such as when the phone goes to sleep.
- The host's sshd has to run: `setup` doesn't start one that is off.
- The phone has to reach it, in the same network or through a VPN such as Tailscale, whose own ssh server has to
  be off.

## Set it up

On the host, in a checkout of this repository:

```
sudo ./setup
```

`setup` is short and simple on purpose: read it first, and `sshd.conf`, which it puts into sshd's settings. It copies
the program and makes the user `horda-herdr`, as whom nobody can log in yet. At the end it prints that user's own key,
which goes to the Gateway's setup, in a checkout of the Gateway:

```
sudo ./setup $USER 'ssh-ed25519 AAAA… horda-herdr'
```

In Herdr Mobile, add a machine: the host's address, its ssh port and the user `horda-herdr`. The fingerprint
that the phone shows has to be one of those that `setup` printed. The first connection is refused; then the app shows
its public key, which you let in. The command that it shows with it isn't for here:

```
sudo ./setup 'ssh-ed25519 AAAA… herdr-mobile'
```

Let it in before you try again: sshd shuts out an address for a while that is refused time after time.

**An update** is `sudo ./setup` again, in a newer checkout: read what changed, `git diff`, before. The phone's key stays;
with the key of another phone, that one takes its place.

**The log** says what the phone asked for, by name, never what was typed:

```
sudo journalctl -t horda-herdr
```

**If the phone is lost,** this shuts it out and ends its connection:

```
sudo rm /etc/ssh/horda_herdr_authorized_keys
sudo pkill -KILL -u horda-herdr
```

**To remove horda-herdr,** also from the Gateway's list, `sudo ./uninstall`. It is as short, to be read before.

## Where the terminals come from

The phone shows those that herdr-core keeps in the VMs. Horda isn't needed for that. They are started:

- **In Herdr Mobile,** in the space of a project. horda-herdr finds the projects in each VM and shows those without a
  terminal as empty spaces, so that the phone knows their folders. Whether the app starts a terminal in an empty space is
  still to be tried on a real phone; in a space that has one, it does.
- **In a VM,** with `hc run` or Herdr's own app.
- **In [Horda](https://github.com/mvysny/horda),** once [its terminals can be herdr-core's](https://github.com/mvysny/horda/pull/34).
  Today they are tmux's, which the phone doesn't show.

## What you see

- **Each space has its VM's name before it,** `web: shop`: the terminals of a project.
- **Each project in a VM is an empty space,** until it has a terminal: a folder in the home with a `.git` or a build
  tool's file. They come some seconds after the rest. This is on trial.
- **A new terminal goes to the VM that its folder names,** `/web/home/alice/projects/shop`.
- A VM that is shut down takes its terminals off the list; they are back once it runs. The phone can't start
  a VM.
- Herdr Mobile has no notifications yet, so you have to look.

**Whoever has the phone's key has a shell in every VM there,** as in Horda. The host stays closed to it.
