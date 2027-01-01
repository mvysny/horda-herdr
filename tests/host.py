"""A host for tests, made of folders: each VM is one with a home and a real herdr-core of its own, which
needs no systemd, only its own XDG_RUNTIME_DIR. The program is the real one but for the constants that
say where it is; ssh and with it the Gateway is `tests/bin/ssh`."""

import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any
from uuid import uuid4

HERE = Path(__file__).parent
SECONDS = {
    "SETTLE_SECONDS": 3,
    "LAYOUT_SECONDS": 0.3,
    "OWN_SECONDS": 2,
    "ANSWER_SECONDS": 3,
    "BOOT_SECONDS": 12,
    "WRITE_SECONDS": 2,
}
"""Shorter than the real ones, as every test waits for them."""


def herdr_core() -> str:
    found = os.environ.get("HERDR_CORE") or shutil.which("herdr-core")
    assert found, "the tests need a herdr-core, see design/testing.md"
    return str(Path(found).resolve())


class VM:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.name = folder.name
        self.home = folder / "home"
        self.program = folder / "bin/herdr-core"
        self.home.mkdir(parents=True)
        (folder / "bin").mkdir()
        (folder / "run").mkdir(mode=0o700)
        self.program.symlink_to(herdr_core())
        self.environment = {
            "PATH": f"{folder / 'bin'}:/usr/bin",
            "HOME": str(self.home),
            "XDG_RUNTIME_DIR": str(folder / "run"),
            "SHELL": "/bin/sh",
            "LC_ALL": "C.UTF-8",
        }
        (folder / "environment").write_text(json.dumps(self.environment))
        (folder / "uuid").write_text(str(uuid4()))
        self._is("running")

    def _is(self, state: str) -> None:
        # Whole at any time, as the stand-in for the Gateway reads it all the while.
        (self.folder / "new-state").write_text(state)
        (self.folder / "new-state").rename(self.folder / "state")

    def hc(self, *args: str, given: str = "") -> str:
        """Runs herdr-core in the VM, as its user does."""
        ran = subprocess.run(
            [self.program, *args],
            env=self.environment,
            input=given,
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
            cwd=self.home,
        )
        assert ran.returncode == 0, ran.stderr
        return ran.stdout

    def run(self, folder: str, name: str | None, *options: str, command: str = "exec sleep 1000") -> str:
        """Starts a terminal that the phone knows nothing of, in a folder below the home, and returns its id."""
        (self.home / folder).mkdir(parents=True, exist_ok=True)
        where = ["--cwd", str(self.home / folder), *(["--name", name] if name else [])]
        ran = self.hc("run", "--bg", "--json", *where, *options, "sh", "-c", command)
        address: str = json.loads(ran)["address"]
        return address

    def ask(self, method: str, **params: Any) -> Any:
        """Asks the VM's core itself."""
        request = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        answer = json.loads(self.hc("connect", given=json.dumps(request) + "\n"))
        assert "result" in answer, answer
        return answer["result"]

    def label_often(self, terminal: str, times: int) -> None:
        requests = [
            {"id": number, "method": "terminal.label", "params": {"terminal": terminal, "labels": labels}}
            for number in range(times)
            for labels in [{"number": str(number), "long": "x" * 1000}]
        ]
        self.hc("connect", given="".join(json.dumps({"jsonrpc": "2.0", **each}) + "\n" for each in requests))

    def terminals(self) -> dict[str, Any]:
        return {each["address"]: each for each in self.ask("terminal.list", all=True)["terminals"]}

    def core_is(self, script: str) -> None:
        """Puts this sh script in the place of its herdr-core; none, if it is empty."""
        self.program.unlink()
        if script:
            self.program.write_text(f"#!/bin/sh\n{script}\n")
            self.program.chmod(0o755)

    def core_goes_bad(self, how: str) -> None:
        """Puts one in the place of its herdr-core that misbehaves in this way of `bad_core.py`."""
        self.core_is(f"exec /usr/bin/python3 -I '{HERE / 'bad_core.py'}' '{how}'")

    def shut_down(self) -> None:
        self._is("off")
        self.stop()

    def start(self) -> None:
        self._is("running")

    def pause(self) -> None:
        self._is("other")

    def boots(self) -> None:
        """From now on, the Gateway doesn't reach it while it runs, until `has_booted`."""
        (self.folder / "unreached").write_text("VM_UNREACHABLE")

    def has_booted(self) -> None:
        (self.folder / "unreached").unlink()

    def refuses_the_gateway(self) -> None:
        (self.folder / "unreached").write_text("VM_REFUSED_LOGIN")

    def stop(self) -> None:
        """Ends its real core, if one runs, and all its terminals."""
        stop = [herdr_core(), "server", "stop"]
        subprocess.run(stop, env=self.environment, check=False, capture_output=True, timeout=30)


class Host:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.log = folder / "log"
        self.log.touch()
        self.vms: list[VM] = []
        (folder / "bin").mkdir()
        (folder / "vms").mkdir()
        (folder / "state").mkdir()
        ssh = folder / "bin/ssh"
        ssh.write_text(f'#!/bin/sh\nexec {HERE / "bin/ssh"} {folder} "$@"\n')
        ssh.chmod(0o755)
        self.program = self._install()

    def _install(self) -> Path:
        """The program, with this host's places in the place of the real ones."""
        text = (HERE.parent / "horda-herdr").read_text()
        places = {"STATE": f'"{self.folder / "state"}"', "PATH": f'"{self.folder / "bin"}:/usr/bin"'}
        for name, value in {**places, **SECONDS}.items():
            text, found = re.subn(rf"^{name} = .*$", f"{name} = {value}", text, flags=re.MULTILINE)
            assert found == 1, f"horda-herdr has no {name}"
        logged = "    syslog.syslog(what)\n"
        assert text.count(logged) == 1
        text = text.replace(
            logged, f'    with open("{self.log}", "a") as file:\n        print(what, file=file)\n'
        )
        program = self.folder / "horda-herdr"
        program.write_text(text)
        program.chmod(0o755)
        return program

    def gateway_is(self, **words: Any) -> None:
        """What the stand-in for ssh does from now on: `refuses` the key, `fails` to log in with these words,
        puts `report` into each report, or says that it `cant_start` a VM, in these words."""
        (self.folder / "new-gateway").write_text(json.dumps(words))
        (self.folder / "new-gateway").rename(self.folder / "gateway")

    def logins(self) -> int:
        """How often the program logged in to the Gateway, or tried to."""
        logins = self.folder / "logins"
        return len(logins.read_text()) if logins.exists() else 0

    def starts(self) -> int:
        """How often the program asked the Gateway to start a VM."""
        starts = self.folder / "starts"
        return len(starts.read_text()) if starts.exists() else 0

    def until_logged(self, what: str, seconds: float = 15) -> None:
        """`what` is a regular expression."""
        end = time.monotonic() + seconds
        while not re.search(what, self.log.read_text()):
            assert time.monotonic() < end, f"never logged: {what}"
            time.sleep(0.05)

    def vm(self, name: str) -> VM:
        self.vms.append(VM(self.folder / "vms" / name))
        return self.vms[-1]

    def close(self) -> None:
        for vm in self.vms:
            vm.stop()
