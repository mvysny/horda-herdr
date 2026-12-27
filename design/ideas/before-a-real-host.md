# Before it goes on a real host

In this order.

1. **A review,** above all of what a bad VM may do. Known so far, none tried:
   - An event without an end grows `VM._line` for ever, and a VM may have any number of terminals.
   - JSON that isn't an object raises an `AttributeError`, which `VM.follow` doesn't catch: that VM is gone until the
     phone connects again.
   - A flood from one VM may keep the others waiting, as all share one loop and one stream to the phone.
   - A pane of the VM's own layout with a terminal of a machine joined to its core is lost once the phone writes.
2. **With Horda:** its terminals in the spaces of its groups, by the label `horda_group`.
3. **On the phone,** what wasn't tried: the program since it was cut down, the app killed and started again, a terminal ended in the app, a night's sleep.
   And Android.
