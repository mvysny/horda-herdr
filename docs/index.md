---
title: Home
nav_order: 1
permalink: /
---

# horda-herdr

You keep your projects and your AI agents inside virtual machines, several of them, so that a misled agent can't reach
anything else. And you want to look after those agents from your phone.

[Herdr Mobile](https://herdr.dev) does that for one machine at a time. For VMs it would need a way into each: a port or a
tunnel, an address that stays, a key and an entry in the app.

**With horda-herdr the phone has one machine, and in it the projects of all VMs of a host.** One key, one address,
no tunnel to set up for any VM, and your computer may sleep meanwhile. It is a script on the *VM host*, or *host*
for short, the Linux computer that runs the VMs under libvirt:

```
phone
 └─ ssh as horda-herdr, the phone's key ──▶ sshd on the host
     └─ horda-herdr, for as long as the phone is connected
         └─ ssh as horda, its own key ──▶ the Gateway
             └─ ssh, the host's key ──▶ herdr-core in each VM
```

- **herdr-core,** `hc` for short, runs in each VM and keeps its terminals. It is Herdr's.
- **[Horda's Gateway](https://mvysny.github.io/horda-gateway/)** is the one way to the VMs. It lets a program run commands in
  them, and keeps it off the host.
- **horda-herdr** puts the terminals of all VMs together, so that the phone takes them for one herdr-core's.

**It is a prototype,** and Herdr has no part in it. It works with an iPhone, on the first host that it was put on, since
2026-12-28; Android wasn't tried. So try it on a host that you could install anew.

**Start here:** [set it up](setup.md), and then [use it](use.md).

## And Horda?

[Horda](https://horda-ai.de/) is for the computer that you sit at: it opens the projects of the same VMs as tabs of
one window, through the same Gateway. You need neither for the other.

They can share the terminals too: an agent that you started in a tab of Horda's is on your phone, in the space of the same
project, and a terminal that you started on the phone gets a tab in Horda. For that, Horda has to keep its terminals with
[herdr-core](https://horda-ai.de/herdr/), which it can from 0.2 on, once you pick it in its preferences. Otherwise it keeps
them with tmux, and the phone doesn't show them.

## What it protects, and what not

- **The host stays out of the phone's reach.** The phone gets the terminals of the VMs, and can turn on a VM that is off. Nothing
  else: no shell on the host, none of its files.
- **Whoever has the phone's key has a shell in every VM there.** To type into terminals is what the phone is for. So lock the
  phone, and know [how to shut it out](use.md#if-the-phone-is-lost).
- **No VM reaches another through it.** What a VM says is checked, and one that is broken or means harm loses its own
  connection alone.
- **Nothing is kept on the host but keys,** and it runs only while a phone is connected.
- **You can read it before you install it:** one file of Python on the standard library alone, and two short scripts that
  run as root.

[Why it is so and not otherwise](https://github.com/mvysny/horda-herdr/blob/master/design/decisions.md) is in the repository.
