"""Prints what horda-herdr tells a phone, for the seconds given first, over the command after them."""

import json
import struct
import subprocess
import sys
import threading
import time
from collections import Counter

child = subprocess.Popen([*sys.argv[2:], "sh -c 'exec herdr-core connect'"], stdin=-1, stdout=-1)
assert child.stdin and child.stdout
to_it, from_it = child.stdin, child.stdout
threading.Timer(float(sys.argv[1]), to_it.close).start()


def frame(channel: int, kind: int, payload: bytes) -> None:
    to_it.write(struct.pack("<IBI", channel, kind, len(payload)) + payload)
    to_it.flush()


to_it.write(b'{"id":0,"jsonrpc":"2.0","method":"hello","params":{"framed":true,"generation":1}}\n')
frame(0, 0, b'{"id":1,"jsonrpc":"2.0","method":"events.subscribe","params":{}}')
from_it.readline()
began = time.monotonic()
last = ("", 0)
while len(header := from_it.read(9)) == 9:
    channel, kind, size = struct.unpack("<IBI", header)
    payload = from_it.read(size)
    if channel == 0:
        found = Counter(each["cwd"].split("/")[1] for each in json.loads(payload)["result"]["terminals"])
        print(f"{time.monotonic() - began:5.1f} s: at first {dict(found)}", flush=True)
    elif kind == 0:
        frame(channel, 1, struct.pack("<I", size))
        for line in payload.splitlines():
            params = json.loads(line)["params"]
            if params.get("type") in ("created", "removed", "doc"):
                where = params.get("terminal", params["data"].get("version"))
                print(f"{time.monotonic() - began:5.1f} s: {params['type']} {where}", flush=True)
