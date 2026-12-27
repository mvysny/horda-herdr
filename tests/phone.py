"""Speaks to horda-herdr as Herdr Mobile does (`R_herdr_mobile`)."""

import contextlib
import json
import struct
import subprocess
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

from host import Host

DATA, CREDIT, CLOSE, RESIZE = 0, 1, 2, 3
LOGIN = "sh -c 'p=$(command -v herdr-core) || p=$HOME/.local/bin/herdr-core; exec \"$p\" connect'"


class Refusal(Exception):
    def __init__(self, error: dict[str, Any]) -> None:
        super().__init__(error["message"])
        self.kind: str = error["data"]["kind"]


class Phone:
    """Connected, with hello said and the events subscribed to. `terminals` and `events` follow what it is
    told."""

    def __init__(self, host: Host) -> None:
        self._child = subprocess.Popen(
            [host.program],
            env={
                "SSH_ORIGINAL_COMMAND": LOGIN,
                "SSH_CONNECTION": "192.0.2.1 1 192.0.2.2 22",
                "PATH": "/usr/bin",
            },
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        assert self._child.stdin and self._child.stdout
        self._to, self._from = self._child.stdin, self._child.stdout
        self._changed = threading.Condition()
        self._answers: dict[int, dict[str, Any]] = {}
        self._last = 0
        self._over = False
        self.output: dict[int, bytes] = {}
        self.closed: dict[int, bytes] = {}
        self.events: list[dict[str, Any]] = []
        self.terminals: dict[str, dict[str, Any]] = {}
        self._events = -1
        hello = {"jsonrpc": "2.0", "id": 0, "method": "hello", "params": {"generation": 1, "framed": True}}
        self._to.write(json.dumps(hello).encode() + b"\n")
        self._to.flush()
        self.hello: dict[str, Any] = json.loads(self._from.readline())["result"]
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()
        self.call("events.subscribe")

    def _read(self) -> None:
        while len(header := self._from.read(9)) == 9:
            channel, kind, size = struct.unpack("<IBI", header)
            payload = self._from.read(size)
            if len(payload) < size:
                break
            with self._changed:
                self._take(channel, kind, payload)
                self._changed.notify_all()
        with self._changed:
            self._over = True
            self._changed.notify_all()

    def _take(self, channel: int, kind: int, payload: bytes) -> None:
        if channel == 0:
            answer = json.loads(payload)
            result = answer.get("result")
            if self._events == -1 and "terminals" in (result or {}):
                self._events = result["channel"]
                self.terminals = {each["address"]: each for each in result["terminals"]}
            self._answers[answer["id"]] = answer
        elif kind == CLOSE:
            self.closed[channel] = payload
        elif kind == DATA:
            self.frame(channel, CREDIT, struct.pack("<I", len(payload)))
            if channel != self._events:
                self.output[channel] = self.output.get(channel, b"") + payload
                return
            for line in payload.splitlines():
                message = json.loads(line)
                if message["method"] == "event":
                    self._event(message["params"])
                elif message["method"] == "missed":
                    self.terminals = {each["address"]: each for each in message["params"]["terminals"]}

    def _event(self, event: dict[str, Any]) -> None:
        self.events.append(event)
        kind, address, data = event["type"], event.get("terminal"), event["data"]
        if address is None:
            return
        if kind in ("created", "restarted"):
            self.terminals[address] = data
        elif kind == "removed":
            self.terminals.pop(address, None)
        elif kind == "foreground":
            self.terminals[address]["foreground"] = data
        else:
            self.terminals[address].update(data, **({"state": "finished"} if kind == "finished" else {}))

    def frame(self, channel: int, kind: int, payload: bytes = b"") -> None:
        """Nothing any more once the phone has left."""
        with contextlib.suppress(ValueError, BrokenPipeError):
            self._to.write(struct.pack("<IBI", channel, kind, len(payload)) + payload)
            self._to.flush()

    def until(self, there: Callable[[], Any], seconds: float = 15) -> Any:
        """What `there` returns, once that is something."""
        end = time.monotonic() + seconds
        with self._changed:
            while not (found := there()):
                assert not self._over, "the connection ended"
                assert self._changed.wait(end - time.monotonic()), "that never came"
        return found

    def call(self, method: str, **params: Any) -> Any:
        """The result; raises Refusal."""
        self._last += 1
        mine = self._last
        message = {"jsonrpc": "2.0", "id": mine, "method": method, "params": params}
        self.frame(0, DATA, json.dumps(message).encode())
        self.until(lambda: mine in self._answers)
        answer = self._answers.pop(mine)
        if "result" not in answer:
            raise Refusal(answer["error"])
        return answer["result"]

    def named(self, name: str) -> str:
        """The id of the terminal with this name, once it is there."""
        found = lambda: [id for id, each in self.terminals.items() if each["name"] == name]
        ids: list[str] = self.until(found)
        assert len(ids) == 1
        return ids[0]

    def attach(self, terminal: str) -> int:
        size = {"cols": 60, "rows": 20, "history": 10, "observe": False}
        channel: int = self.call("terminal.attach", terminal=terminal, **size)["channel"]
        return channel

    def layout(self) -> tuple[list[dict[str, Any]], int]:
        found = self.call("doc.get", name="herdr-app")
        return found["value"]["spaces"], found["version"]

    def spaces(self) -> dict[str, list[str]]:
        """The names of the tabs in each space."""
        return {each["name"]: [tab["name"] for tab in each["tabs"]] for each in self.layout()[0]}

    def until_spaces(self, wanted: dict[str, list[str]]) -> None:
        end = time.monotonic() + 15
        while (found := self.spaces()) != wanted:
            assert time.monotonic() < end, f"{found} rather than {wanted}"
            time.sleep(0.05)

    def write(self, spaces: list[dict[str, Any]], version: int) -> None:
        self.call("doc.set", name="herdr-app", value={"spaces": spaces}, version=version)

    @contextlib.contextmanager
    def reading_nothing(self) -> Iterator[None]:
        with self._changed:
            yield

    def memory(self) -> int:
        """The most that the program ever used, in megabytes."""
        status = Path(f"/proc/{self._child.pid}/status").read_text()
        return int(status.partition("VmHWM:")[2].split()[0]) >> 10

    def limits(self) -> str:
        return Path(f"/proc/{self._child.pid}/limits").read_text()

    def close(self) -> int:
        self._to.close()
        status = self._child.wait(timeout=10)
        self._reader.join(timeout=10)
        self._from.close()
        return status


def space(folder: str, name: str, *terminals: str) -> dict[str, Any]:
    """A space as herdr-app writes it, with a tab for each terminal."""
    tabs = [
        {
            "id": f"tb{each}",
            "name": f"tab {number}",
            "root": {
                "children": [{"content": {"terminal": each}, "id": f"pa{each}", "type": "block"}],
                "id": f"tb{each}",
                "type": "row",
            },
        }
        for number, each in enumerate(terminals, 1)
    ]
    return {"folder": folder, "id": f"sp{name}", "name": name, "tabs": tabs}
