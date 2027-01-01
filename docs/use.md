---
title: Use
nav_order: 3
---

# Use it

## What you see

- **Each space has its VM's name after it,** `shop (web)`: the terminals of the project `shop` in the VM `web`.
- **A folder has its VM before it,** `/web/home/alice/projects/shop`. So a new terminal goes to the VM that its folder names.
- **A VM that is shut down** takes its terminals off the list; they end with it. It is back by itself once it runs.
  [The phone can turn it on](#turn-a-vm-on).
- **Herdr Mobile has no notifications yet,** so you have to look.
- **A VM may give its terminals any name,** also that of another VM's. So look at the folder, which begins with the VM, before you type a
  password.

## Start a terminal

The phone shows the terminals that herdr-core keeps in the VMs. They are started:

- **On the phone,** in a space that is there, or in a new one: "New space" offers the folders that have a terminal, and
  "Browse" is for all others. It starts with the VMs, and goes on with the folders of the one that you pick, from its `/` on. The
  space goes away with its last terminal.
- **In a VM,** with `hc run`, or Herdr's own app:

  ```
  cd ~/projects/shop
  hc run --bg --name agent claude
  ```

- **In Horda,** from 0.2 on, once it [keeps its terminals with herdr-core](index.md#and-horda).

## Turn a VM on

In "New space", "Browse" has the VMs that are off too, and looks the same for them. Open one, and it is turned on, which may take a minute.
**Until then Herdr Mobile goes on showing the list of VMs,** though the path above it is the VM's already: that is a bug of the app's. Just
wait, and the VM's folders appear by themselves. If the app gives up before that, the VM boots all the same: open it again a
little later. Only opening it turns it on, not the list. If it can't be turned on, the [log](#see-what-it-did) on the host says why.

A VM that runs needs herdr-core to be listed. One where none answers disappears from the list, and so does one that can't be reached
within two minutes; the log says what is wrong.

The phone can't turn a VM off, but a terminal in it can, with `sudo poweroff`, if its user may do that.

## Send a photo

Herdr Mobile can upload a photo to a terminal, 8 MB at most, for an agent to look at: the app adds the photo's path to your message.
It goes into the VM of that terminal, to `~/.local/state/herdr-core/default/files`, and is deleted there once the terminal is
taken off the list. Nothing of it stays on the host.

## See what it did

```
sudo journalctl -t horda-herdr
```

It says which VMs were reached, and what the phone asked for, by name. What you typed is never in
it. A command that the app runs by itself, and that horda-herdr doesn't know, is there in full, with its folders, after
`an unknown command`.

## Update it

In a newer checkout, read what changed, then run the setup again. The phones' keys stay.

```
diff /usr/local/bin/horda-herdr horda-herdr
sudo ./setup
```

## Another phone

A tablet too: [add the machine there](setup.md#4-herdr-mobile-on-the-phone), and let its key in as well. The others keep
their access, and all may be connected at once.

```
sudo ./setup 'ssh-ed25519 AAAA… tablet'
```

The last word of a key is only a name. Give each its own, so that you can tell them apart later. A phone that you no longer use
keeps its access until you [take its key out](#if-the-phone-is-lost).

## If the phone is lost

On the host, delete the line with its key, then end its connection:

```
sudoedit /etc/ssh/horda_herdr_authorized_keys
sudo pkill -KILL -u horda-herdr
```

The second command ends the connections of all your phones; the others can connect again. If you can't tell which key it was,
delete them all, and let in again those that you still have. What it started in the VMs goes on there.

## Remove it

In the checkout, once you have read it, as it runs as root too:

```
sudo ./uninstall
```

It takes away the phones' keys, the user with its home, sshd's file, the program, and horda-herdr's key in the Gateway's list. The
Gateway, the VMs and their terminals stay.
