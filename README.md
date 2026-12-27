# horda-phone

A prototype. One key for a phone with [Herdr Mobile](https://herdr.dev), for all VMs of a host that has
[Horda's Gateway](https://github.com/mvysny/horda-gateway): to the phone, the herdr-cores of all VMs are
one. The idea, and what was tried, is in Horda's `design/ideas/phone-shim.md`; how it works, in the head of
`horda-phone`.

```
phone ─ssh─▶ the user horda-phone, tied to this program ─ssh─▶ horda@localhost, the Gateway ─▶ hc in each VM
```

`sudo ./setup install 'KEY'` puts it on a host, `remove` takes it away, `log` says what the phone asked for.

`trial/as_phone.py COMMAND` goes through it as a phone does, on a host with the VMs `web` and `phone`, each
with a herdr-core and terminals in `~/projects/shop`; `trial/watch.py` prints what a phone is told.
There are no tests yet that run without such a host.
