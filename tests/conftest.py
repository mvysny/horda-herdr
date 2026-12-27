import tempfile
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from host import VM, Host
from phone import Phone


@pytest.fixture
def host() -> Iterator[Host]:
    # Not tmp_path, which is too long for the name of a socket.
    with tempfile.TemporaryDirectory(prefix="hh", ignore_cleanup_errors=True) as folder:
        made = Host(Path(folder))
        yield made
        made.close()
        print(made.log.read_text())  # pytest shows it for a test that failed


@pytest.fixture
def web(host: Host) -> VM:
    return host.vm("web")


@pytest.fixture
def other(host: Host) -> VM:
    """The VM `phone`."""
    return host.vm("phone")


@pytest.fixture
def connect(host: Host) -> Iterator[Callable[[], Phone]]:
    phones: list[Phone] = []

    def connected() -> Phone:
        phones.append(Phone(host))
        return phones[-1]

    yield connected
    for each in phones:
        each.close()
