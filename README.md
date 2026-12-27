# horda-herdr

horda-herdr is a script on a *VM host*, or *host* for short, that lets a phone with
[Herdr Mobile](https://herdr.dev) reach the terminals of all VMs there, with one key and one address. To the
phone it is one herdr-core; behind it are the herdr-cores of the VMs, which it reaches through
[Horda's Gateway](https://github.com/mvysny/horda-gateway).

```
phone ──ssh as horda-herdr, the phone's key──▶ sshd on the host
                                                └─ horda-herdr, for as long as the phone is connected
                                                     └─ ssh as horda, its own key ──▶ the Gateway ──▶ herdr-core in each VM
```

**It is a prototype,** tried with an iPhone on a host made for that. Don't put it on a host that you care about
yet: see `design/ideas/before-a-real-host.md`.

## What it needs

- A host with the Gateway set up, and herdr-core 0.1.23 or newer in each VM that is to be on the phone.
  VMs without it are left out.
- The phone has to reach the host's sshd, in the same network or through a VPN such as Tailscale, whose own
  ssh server has to be off.

## Set it up

Herdr Mobile shows its public key. The command that it shows with it isn't for here; on the host:

```
sudo ./setup install 'ssh-ed25519 AAAA… herdr-mobile'
```

In Herdr Mobile, add a machine: the host's address, its ssh port and the user `horda-herdr`. The fingerprint
that the phone shows has to be one of those that `setup` printed.

`sudo ./setup log` says what the phone asked for, by name, never what was typed. `sudo ./setup remove` takes
everything away again, and with it the phone's access.

## What you see

- **Each space has its VM's name before it,** `web: shop`: the terminals of a project, as Horda's groups of tabs
  have them.
- **Each project in a VM is an empty space,** until it has a terminal: a folder in the home with a `.git` or a build
  tool's file. They come some seconds after the rest. This is on trial.
- **A new terminal goes to the VM that its folder names,** `/web/home/alice/projects/shop`.
- A VM that is shut down takes its terminals off the list; they are back once it runs. The phone can't start
  a VM.
- Herdr Mobile has no notifications yet, so you have to look.

**Whoever has the phone's key has a shell in every VM there,** as in Horda. The host stays closed to it.
