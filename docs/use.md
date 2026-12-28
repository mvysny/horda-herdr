---
title: Use
nav_order: 3
---

# Use it

## What you see

- **Each space has its VM's name before it,** `web: shop`: the terminals of the project `shop` in the VM `web`.
- **Each project in a VM is an empty space** until it has a terminal. A project is a folder in the home with a `.git` or a
  build tool's file, such as `pom.xml` or `package.json`. They come some seconds after the rest. This is on trial: whether the
  app keeps them is still to be seen.
- **A folder has its VM before it,** `/web/home/alice/projects/shop`. So a new terminal goes to the VM that its folder names.
- **A VM that is shut down** takes its terminals off the list; they end with it. It is back by itself once it runs. The phone
  can't start a VM.
- **Herdr Mobile has no notifications yet,** so you have to look.
- **A VM may give its terminals any name,** also that of another VM's. So look at the space or the folder before you type a
  password.

## Start a terminal

The phone shows the terminals that herdr-core keeps in the VMs. They are started:

- **On the phone,** in the space of a project. In one that has a terminal this was tried; in an empty one, not yet.
- **In a VM,** with `hc run`, or Herdr's own app:

  ```
  cd ~/projects/shop
  hc run --bg --name agent claude
  ```

- **In Horda,** [in the future](index.md#and-horda).

## See what it did

```
sudo journalctl -t horda-herdr
```

It says which VMs were reached, how many projects were found, and what the phone asked for, by name. What you typed is never in
it. A command that the app runs by itself, and that horda-herdr doesn't know, is there in full, with its folders, after
`an unknown command`.

## Update it

In a newer checkout, read what changed, then run the setup again. The phone's key stays.

```
diff /usr/local/bin/horda-herdr horda-herdr
sudo ./setup
```

## Another phone

`sudo ./setup 'KEY'`, with its key. One phone has access at a time: the new one takes the place of the old.

## If the phone is lost

On the host, this shuts it out and ends its connection:

```
sudo rm /etc/ssh/horda_herdr_authorized_keys
sudo pkill -KILL -u horda-herdr
```

What it started in the VMs goes on there.

## Remove it

In the checkout, once you have read it, as it runs as root too:

```
sudo ./uninstall
```

It takes away the phone's key, the user with its home, sshd's file, the program, and horda-herdr's key in the Gateway's list. The
Gateway, the VMs and their terminals stay.
