# horda-herdr

horda-herdr is a script on a *VM host*, or *host* for short, that lets a phone with
[Herdr Mobile](https://herdr.dev) reach the terminals of all VMs there, with one key and one address. To the
phone it is one herdr-core; behind it are the herdr-cores of the VMs, which it reaches through
[Horda's Gateway](https://github.com/mvysny/horda-gateway).

So the phone has the projects of many VMs with no ssh tunnel or port to set up for any of them, also while your computer
sleeps.

```
phone ──ssh as horda-herdr, the phone's key──▶ sshd on the host
                                                └─ horda-herdr, for as long as the phone is connected
                                                     └─ ssh as horda, its own key ──▶ the Gateway ──▶ herdr-core in each VM
```

**It is a prototype.** An earlier version was tried with an iPhone, this one only with stand-ins for a phone. Don't put it on a
host that you care about yet: see `design/ideas/try-on-a-real-phone.md`.

**Whoever has the phone's key has a shell in every VM there.** The host stays closed to it.

## Install

With herdr-core in the VMs and the Gateway on the host, in a checkout of this repository there:

```
sudo ./setup
```

Read it first: it is short, and runs as root. [Set it up](docs/setup.md) has all the steps, from the VMs to the phone;
`sudo ./uninstall` takes it off again.

## The manual

It is at **https://mvysny.github.io/horda-herdr/**, for the newest version, and in [docs/](docs/index.md), for the one that you
have:

- [What it is for, and what it protects](docs/index.md)
- [Set it up](docs/setup.md)
- [Use it](docs/use.md): what you see, starting terminals, the log, updates, a lost phone

## License

MIT, see [LICENSE](LICENSE).
