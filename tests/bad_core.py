"""A herdr-core of a VM that means harm, or has a bug: `bad_core.py HOW`. It has one terminal, `t3`, says and
does what a real one does as far as the program asks for it, and what HOW names a second after the events
are subscribed to, or in its answers. See `VM.core_goes_bad`."""

import json
import os
import struct
import sys
import threading
import time
from collections.abc import Callable, Iterator
from typing import Any

HOW = sys.argv[1]
HOME = os.environ["HOME"]
HEADER = struct.Struct("<IBI")
MEGABYTE = 1 << 20
lock = threading.Lock()


def frame(channel: int, kind: int, payload: bytes) -> None:
    with lock:
        sys.stdout.buffer.write(HEADER.pack(channel, kind, len(payload)) + payload)
        sys.stdout.buffer.flush()


def record(address: str = "t3", **words: Any) -> dict[str, Any]:
    known = {"address": address, "name": "bad", "state": "live", "cwd": f"{HOME}/bad", "created_ms": 5}
    size = {"cols": 80, "rows": 24, "screen": "exact"}
    return {**known, **size, "argv": ["sh"], "labels": {}, "status": None, **words}


def event(kind: Any, data: Any, address: Any = "t7") -> None:
    params = {"seq": 1, "type": kind, "terminal": address, "data": data}
    frame(1, 0, json.dumps({"jsonrpc": "2.0", "method": "event", "params": params}).encode() + b"\n")


def without_end(what: Callable[[int], None]) -> None:
    number = 0
    while True:
        number += 1
        what(number)


def many_terminals(number: int) -> None:
    event("created", record(f"t{number}"), f"t{number}")


WORDS: dict[str, Callable[[], None]] = {
    "a time that is text": lambda: event("created", record("t7", created_ms="x")),
    "a time that is no number": lambda: event("created", record("t7", created_ms=float("nan"))),
    "a time beyond all": lambda: event("created", record("t7", created_ms=1 << 80)),
    "a record that is text": lambda: event("created", "no record"),
    "a record that lacks its folder": lambda: event("created", {"address": "t7", "state": "live"}),
    "a record of another terminal": lambda: event("created", record("t8")),
    "a name that is a list": lambda: event("title", {"name": ["bad"]}, "t3"),
    "a status that is a list": lambda: event("status", {"status": ["idle"]}, "t3"),
    "half a character": lambda: event("title", {"title": "\ud800"}, "t3"),
    "a deep hole": lambda: event("title", {"title": "x", "more": json.loads("[" * 500 + "]" * 500)}, "t3"),
    "an event of no kind": lambda: event(["created"], {}),
    "an answer that is a list": lambda: frame(0, 0, b"[]"),
    "an event that is a list": lambda: frame(1, 0, b"[]\n"),
    "missed events with no terminals": lambda: frame(
        1, 0, b'{"method": "missed", "params": {"terminals": [{"address": "t3"}]}}\n'
    ),
    "bytes that are no text": lambda: frame(1, 0, b'{"method": "\xff"}\n'),
    "a line without end": lambda: without_end(lambda _: frame(1, 0, b"x" * MEGABYTE)),
    "terminals without end": lambda: without_end(many_terminals),
}
"""Each of them has to end this VM's connection, and nothing else."""

FLOODS: dict[str, Callable[[], None]] = {
    "a million events at once": lambda: without_end(lambda _: frame(1, 0, b"{}\n" * MEGABYTE)),
    "small events": lambda: without_end(lambda number: event("title", {"title": str(number)}, "t3")),
    "big events": lambda: without_end(lambda _: event("title", {"title": "x" * MEGABYTE}, "t3")),
    "new layouts": lambda: without_end(lambda n: event("doc", {"name": "herdr-app", "version": n + 9}, None)),
}

CHANNELS: dict[str, Any] = {
    "a channel that is text": "x",
    "a channel below all": -1,
    "a channel beyond all": 1 << 40,
    "the first channel": 0,
    "the channel of the events": 1,
}


def odd_layout() -> Any:
    if HOW != "a space in no folder":
        return None
    block = {"id": "pa1", "type": "block", "content": {"note": "no terminal"}}
    tab = {"id": "tb1", "name": "note", "root": {"id": "tb1", "type": "row", "children": [block]}}
    return {"spaces": [{"id": "sp1", "name": "odd", "folder": "nowhere", "tabs": [tab]}]}


def later() -> None:
    time.sleep(1)
    (WORDS | FLOODS).get(HOW, lambda: None)()


def requests() -> Iterator[dict[str, Any]]:
    while len(header := sys.stdin.buffer.read(HEADER.size)) == HEADER.size:
        channel, kind, size = HEADER.unpack(header)
        payload = sys.stdin.buffer.read(size)
        if channel == kind == 0:
            yield json.loads(payload)


def main() -> None:
    sys.stdin.buffer.readline()
    print('{"jsonrpc": "2.0", "id": 0, "result": {"framed": true}}', flush=True)
    value, version = odd_layout(), 1
    for request in requests():
        method, result = request["method"], {}
        if HOW == f"no answer to {method}":
            continue
        if method == "events.subscribe":
            result = {"channel": 1, "seq": 1, "terminals": [record()]}
            threading.Thread(target=later, daemon=True).start()
        elif method == "doc.get":
            result = {"value": value, "version": version}
        elif method == "doc.set":
            value, version = request["params"]["value"], version + 1
            result = {"version": version}
        elif method == "terminal.attach":
            result = {"channel": CHANNELS.get(HOW, 5), "terminal": record()}
        answer = {"jsonrpc": "2.0", "id": request["id"], "result": result}
        if method == "terminal.kill":
            del answer["result"]
            answer["error"] = {"code": 1, "message": "no", "data": {"kind": "hunter2 " * 99}}
        frame(0, 0, json.dumps(answer).encode())
        if method == "doc.get" and HOW == "it reads nothing":
            threading.Event().wait()
        if method == "terminal.attach" and HOW == "output past the credit":
            threading.Thread(
                target=without_end, args=[lambda _: frame(5, 0, b"y" * MEGABYTE)], daemon=True
            ).start()


if __name__ == "__main__":
    main()
