---
title: Set up
nav_order: 2
---

# Set it up

From the inside out: herdr-core in the VMs, the Gateway on their host, horda-herdr beside it, and the phone last. Each step
can be checked before the next.

## What it needs

- A Linux host with libvirt and VMs, as [the Gateway needs it](https://mvysny.github.io/horda-gateway/setup/#what-a-host-needs).
  Fedora 45 and Ubuntu 26.04 were tried.
- The phone has to reach the host: in the same network, or through a VPN such as Tailscale, from anywhere.
- The host's sshd has to answer at `localhost`, port 22, as horda-herdr reaches the Gateway there. The phone may come by
  another address or port.
- If its sshd has `AllowUsers` or `AllowGroups`, `horda-herdr` among them, beside the Gateway's `horda`.
- No `Match Address` or `Match Host` in its sshd's files that covers `horda-herdr`: it may come before horda-herdr's rules,
  and `setup`, which asks sshd about `localhost` only, wouldn't see it.

## 1. herdr-core in each VM

Do this in each VM whose projects you want on the phone, as the user whom the Gateway will log in as. A VM without it is
left out.

herdr-core is one program. These lines install 0.1.23, which horda-herdr was written for, and check that it is the one that
was tried:

```
curl -fLO https://releases.herdr.dev/core/0.1.23/herdr-core-linux-x86_64.tar.gz
echo "c2779a183d8dae5183e08a3492b7fcb24e95d5da26386428365a884a9c02066d  herdr-core-linux-x86_64.tar.gz" | sha256sum -c
tar -xzf herdr-core-linux-x86_64.tar.gz herdr-core
mkdir -p ~/.local/bin
install herdr-core ~/.local/bin/
ln -sf herdr-core ~/.local/bin/hc
```

`sha256sum` has to say `OK`; if it doesn't, stop there. A newer version should do as well.

There is no service to set up: ssh runs it when a phone connects, and it starts what it needs by itself. That is two processes
in the background, which stay when the phone leaves: the core, and one that holds the terminals.

**Then let these run on without a login:**

```
sudo loginctl enable-linger $USER
```

They belong to your user's systemd, which without that ends some seconds after your last login does, and everything in the
terminals with it: as soon as your phone goes to sleep, the agent that you started from it is gone.

**Check it,** and have something to see on the phone later:

```
~/.local/bin/hc run --bg --name hello
~/.local/bin/hc ls
```

The first line must not warn that the core may stop; the second lists the terminal `hello`.

## 2. The Gateway on the host

[Set up the Gateway](https://mvysny.github.io/horda-gateway/setup/), its steps 1 and 2: the Gateway itself, and its key in the
VMs. If you use Horda with this host, you have it already.

**Check it,** in the Gateway's checkout: `./authorize-vms --check` says `ok` for each VM that runs.

## 3. horda-herdr on the host

```
git clone https://github.com/mvysny/horda-herdr
cd horda-herdr
```

**Now read what you are about to run as root.** `setup` is short and simple on purpose, `sshd.conf` is the file that it gives
to sshd, and `horda-herdr` is the program, which runs as a user of its own. Then:

```
sudo ./setup
```

It copies the program, makes the user `horda-herdr`, as whom nobody can log in yet, and prints that user's key. **This key
goes to the Gateway,** in the Gateway's checkout, with the whole line that you got in the place of this one:

```
sudo ./setup $USER 'ssh-ed25519 AAAA… horda-herdr'
```

`$USER` is the user in the VMs, as in step 2.

`setup` stops, and says why, if the host's sshd is off, if Tailscale's own ssh server is on, if sshd lets only
others in, or if another file of sshd's keeps its rules from holding.

## 4. Herdr Mobile on the phone

1. **Add a machine:** the host's address, its ssh port, and the user `horda-herdr`.
2. **Compare the fingerprint** that the phone shows with those that `setup` printed. It has to be one of them.
3. **Connect.** The host refuses, as it doesn't know the phone, and the app shows its public key. The command that it shows
   with it isn't for here.
4. **Let the phone in,** on the host, in the checkout of horda-herdr, before you try again: sshd shuts out an address for a
   while that is refused time after time.

   ```
   sudo ./setup 'ssh-ed25519 AAAA… herdr-mobile'
   ```

5. **Connect again.** The terminal `hello` is there, in the space `~ (web)` if its VM is called `web`. For a terminal in another folder, see [Start a terminal](use.md#start-a-terminal).

If something is missing, [the log](use.md#see-what-it-did) says which VMs it reached, or why it didn't get
to the Gateway.
