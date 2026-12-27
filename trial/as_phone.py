"""Speaks to horda-herdr as Herdr Mobile does, over the command given as the arguments, on a host whose
VMs `web` and `phone` both have a herdr-core with terminals in ~/projects/shop. What it makes it
takes away again."""

import json
import struct
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from typing import Any

child = subprocess.Popen([*sys.argv[1:], "sh -c 'exec herdr-core connect'"], stdin=-1, stdout=-1)
assert child.stdin and child.stdout
to_it, from_it = child.stdin, child.stdout
watchdog = threading.Timer(60, child.kill)
watchdog.daemon = True
watchdog.start()
number = 0
events: list[dict[str, Any]] = []
output: dict[int, bytes] = {}
closed: list[int] = []
answers: dict[int, dict[str, Any]] = {}
event_channel = -1


def frame(channel: int, kind: int, payload: bytes = b"") -> None:
    to_it.write(struct.pack("<IBI", channel, kind, len(payload)) + payload)
    to_it.flush()


def read() -> None:
    header = from_it.read(9)
    if len(header) < 9:
        sys.exit("the connection ended early")
    channel, kind, size = struct.unpack("<IBI", header)
    payload = from_it.read(size)
    if channel == 0:
        answer = json.loads(payload)
        answers[answer["id"]] = answer
    elif kind == 2:
        closed.append(channel)
    elif kind == 0:
        frame(channel, 1, struct.pack("<I", size))
        if channel == event_channel:
            events.extend(json.loads(line) for line in payload.splitlines())
        else:
            output[channel] = output.get(channel, b"") + payload


def until(what: str, there: Callable[[], Any]) -> Any:
    end = time.monotonic() + 30
    while not (found := there()):
        if time.monotonic() > end:
            sys.exit(f"FAILED: no {what}")
        read()
    print("ok:", what)
    return found


def call(method: str, **params: Any) -> dict[str, Any]:
    global number
    number += 1
    mine = number
    frame(0, 0, json.dumps({"id": mine, "jsonrpc": "2.0", "method": method, "params": params}).encode())
    while mine not in answers:
        read()
    return answers.pop(mine)


def layout() -> dict[str, Any]:
    found: dict[str, Any] = call("doc.get", name="herdr-app")["result"]
    return found


def names(found: dict[str, Any]) -> list[tuple[str, list[str]]]:
    return [(space["name"], [tab["name"] for tab in space["tabs"]]) for space in found["value"]["spaces"]]


hello = {"framed": True, "generation": 1}
began = time.monotonic()
to_it.write(json.dumps({"id": 0, "jsonrpc": "2.0", "method": "hello", "params": hello}).encode() + b"\n")
to_it.flush()
print("hello:", json.loads(from_it.readline())["result"]["core"])
answer = call("events.subscribe")["result"]
event_channel = answer["channel"]
print(f"after {time.monotonic() - began:.1f} s:")
for each in answer["terminals"]:
    print(
        "  ", each["address"], each["state"], each["name"], each["cwd"], (each["status"] or {}).get("state")
    )
live = [each for each in answer["terminals"] if each["state"] == "live"]
assert len({each["cwd"].split("/")[1] for each in live}) == 2, "both VMs"
print("spaces:", *names(layout()), sep="\n  ")
print("status:", call("server.status")["result"]["live"], "live")


def make_and_end(vm: str) -> None:
    ran = call(
        "terminal.run", cwd=f"/{vm}/home/mavi/projects/shop", env={}, labels={"herdr.seen": "0"}, name="trial"
    )
    made = ran["result"]
    print(f"made {made['address']} in {made['cwd']}")
    attached = call("terminal.attach", terminal=made["address"], cols=60, rows=20, history=10, observe=False)
    channel = attached["result"]["channel"]
    frame(channel, 0, b"echo I-am-$(uname -n)-$((40 + 2))\r")
    until(f"typing in {vm}", lambda: f"I-am-{vm}-42".encode() in output.get(channel, b""))
    before = layout()
    for space in before["value"]["spaces"]:
        assert "trial" not in [tab["name"] for tab in space["tabs"]], "placed before the phone could"
    spaces = before["value"]["spaces"]
    block = {"content": {"terminal": made["address"]}, "id": "pa1" + vm, "type": "block"}
    tab = {"id": "tb1" + vm, "name": "main", "root": {"children": [block], "id": "tb1" + vm, "type": "row"}}
    spaces.append(
        {"folder": f"/{vm}/home/mavi/projects/shop", "id": "sp1" + vm, "name": "mine", "tabs": [tab]}
    )
    wrote = call("doc.set", name="herdr-app", value={"spaces": spaces}, version=before["version"])
    assert "result" in wrote, wrote
    stale = call("doc.set", name="herdr-app", value={"spaces": []}, version=before["version"])
    assert stale["error"]["data"]["kind"] == "conflict", stale
    until("the space with its VM's name", lambda: (f"{vm}: mine", ["main"]) in names(layout()))
    frame(channel, 0, b"exit\r")
    until("the end of the terminal's channel", lambda: channel in closed)
    until(
        "the event that it finished",
        lambda: any(
            each["params"].get("type") == "finished" and each["params"]["terminal"] == made["address"]
            for each in events
            if each["method"] == "event"
        ),
    )
    time.sleep(4)
    assert (f"{vm}: mine", ["main"]) not in names(layout()), "the space goes with its last terminal"
    call("terminal.rm", terminal=made["address"])


make_and_end("web")
make_and_end("phone")
print("spaces:", *names(layout()), sep="\n  ")

REFUSED: dict[str, dict[str, Any]] = {
    "machine.exec": {"argv": ["id"]},
    "file.read": {"path": "/etc/passwd"},
    "server.stop": {},
    "terminal.read": {"terminal": "t1"},
    "terminal.run": {"cwd": "/home/mavi"},
}
for method, params in REFUSED.items():
    refused = call(method, **params)
    print("refused:", method, refused["error"]["data"]["kind"])
to_it.close()
print("ended with", child.wait())
