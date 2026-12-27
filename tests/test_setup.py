"""`setup` itself, with a real sshd to ask and the real users of the computer that this runs on. So only as root, and
only where HORDA_HERDR_THROWAWAY says that the computer is one to break, as in CI: design/testing.md."""

import grp
import os
import pwd
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("HORDA_HERDR_THROWAWAY") != "yes" or os.getuid() != 0,
    reason="takes a throwaway computer, and root",
)

SETUP = Path(__file__).parent.parent / "setup"
STATE = Path("/var/lib/horda-herdr")
SSHD = Path("/etc/ssh/sshd_config.d/11-horda-herdr.conf")
OTHERS = Path("/etc/ssh/sshd_config.d/05-others.conf")
CLIENTS = Path("/etc/ssh/horda_authorized_keys")
GATEWAY = Path("/usr/local/bin/horda-gateway")
HORDAS = "ssh-ed25519 AAAAhorda horda@laptop\n"


class Setup:
    def __init__(self, folder: Path) -> None:
        subprocess.run(["ssh-keygen", "-A"], check=True, capture_output=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", folder / "phone"], check=True)
        self.key = (folder / "phone.pub").read_text().strip()
        (folder / "bin").mkdir()
        systemctl = folder / "bin/systemctl"  # a container has none that works
        systemctl.write_text("#!/bin/sh\nexit 0\n")
        systemctl.chmod(0o755)
        self._path = f"{folder / 'bin'}:/usr/bin:/usr/sbin"

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        env = {"PATH": self._path}
        return subprocess.run([SETUP, *args], env=env, check=False, capture_output=True, text=True)

    def install(self) -> None:
        ran = self.run("install", self.key)
        assert ran.returncode == 0, ran.stderr


def holds(what: str) -> bool:
    asked = ["sshd", "-T", "-C", "user=horda-herdr,host=localhost,addr=127.0.0.1"]
    ran = subprocess.run(asked, check=True, capture_output=True, text=True)
    return what.lower() in ran.stdout.lower().splitlines()


def as_its_user(script: str) -> bool:
    ran = subprocess.run(["runuser", "-u", "horda-herdr", "--", "sh", "-c", script], check=False)
    return ran.returncode == 0


@pytest.fixture
def setup(tmp_path: Path) -> Iterator[Setup]:
    assert not GATEWAY.exists() and not CLIENTS.exists(), "this computer has a Gateway"
    GATEWAY.write_text("#!/bin/sh\n")
    GATEWAY.chmod(0o755)
    CLIENTS.write_text(HORDAS)
    Path("/run/sshd").mkdir(exist_ok=True)
    made = Setup(tmp_path)
    yield made
    OTHERS.unlink(missing_ok=True)
    made.run("remove")
    GATEWAY.unlink()
    CLIENTS.unlink()


def test_install_and_remove(setup: Setup) -> None:
    setup.install()
    assert holds("forcecommand /usr/local/bin/horda-herdr") and holds("disableforwarding yes")
    ours = (STATE / "id_ed25519.pub").read_text()
    assert CLIENTS.read_text() == HORDAS + ours
    setup.install()
    assert CLIENTS.read_text() == HORDAS + ours, "an update keeps the key"
    assert setup.run("remove").returncode == 0
    assert CLIENTS.read_text() == HORDAS
    assert not STATE.exists() and not SSHD.exists()
    with pytest.raises(KeyError):
        pwd.getpwnam("horda-herdr")


def test_its_user_can_read_its_keys_and_change_nothing_but_its_sockets(setup: Setup) -> None:
    setup.install()
    # As ssh does, which refuses a private key of its own user's that others may read.
    assert as_its_user(
        f"ssh-keygen -y -P '' -f {STATE}/id_ed25519 >/dev/null && cat {STATE}/known_hosts >/dev/null"
    )
    assert as_its_user(f"touch {STATE}/run/a && rm {STATE}/run/a")
    for what in ("id_ed25519", "id_ed25519.pub", "known_hosts"):
        assert not as_its_user(f"echo x 2>/dev/null >> {STATE}/{what}")
        assert not as_its_user(f"rm -f {STATE}/{what} 2>/dev/null")
    assert not as_its_user(f"mkdir {STATE}/.ssh 2>/dev/null")
    assert (STATE / "id_ed25519").stat().st_mode & 0o7 == 0


def test_an_update_follows_nothing_that_its_user_left(setup: Setup, tmp_path: Path) -> None:
    """In a home as the first versions made it, which was the user's."""
    setup.install()
    before = (STATE / "id_ed25519.pub").read_text()
    user = pwd.getpwnam("horda-herdr")
    victims = [Path("/etc/victim-1"), Path("/etc/victim-2")]
    for each in victims:
        each.write_text("root's\n")
        each.chmod(0o600)
    for file in (STATE, *STATE.iterdir()):
        os.chown(file, user.pw_uid, user.pw_gid)
    assert as_its_user(
        f"cd {STATE} && ln -s /etc/victim-1 x && ln -sf /etc/victim-2 known_hosts && rm id_ed25519.pub"
        " && echo ssh-ed25519 AAAAevil evil > id_ed25519.pub"
    )
    setup.install()
    try:
        for each in victims:
            assert each.read_text() == "root's\n" and each.stat().st_uid == 0
    finally:
        for each in victims:
            each.unlink()
    now = (STATE / "id_ed25519.pub").read_text()
    assert now != before, "the user could give the old one away"
    assert CLIENTS.read_text() == HORDAS + now


def test_an_update_that_sshd_refuses_leaves_the_user_tied(setup: Setup) -> None:
    setup.install()
    before = SSHD.read_text()
    OTHERS.write_text("NoSuchWord yes\n")
    ran = setup.run("install", setup.key)
    OTHERS.unlink()
    assert ran.returncode != 0
    assert SSHD.read_text() == before and holds("forcecommand /usr/local/bin/horda-herdr")


def test_a_first_install_that_sshd_refuses_leaves_no_file(setup: Setup) -> None:
    OTHERS.write_text("Match User horda-herdr\n  ForceCommand /bin/other\n")
    assert setup.run("install", setup.key).returncode != 0
    assert not SSHD.exists()
    with pytest.raises(KeyError):
        pwd.getpwnam("horda-herdr")


def test_remove_takes_the_key_away_also_without_the_file_of_it(setup: Setup) -> None:
    setup.install()
    (STATE / "id_ed25519.pub").unlink()
    assert setup.run("remove").returncode == 0
    assert CLIENTS.read_text() == HORDAS


@pytest.mark.parametrize("options", [["-G", "libvirt"], ["-d", "/home/somebody"]])
def test_a_user_of_somebody_elses_is_left_alone(setup: Setup, options: list[str]) -> None:
    try:
        grp.getgrnam("libvirt")
    except KeyError:
        subprocess.run(["groupadd", "--system", "libvirt"], check=True)
    subprocess.run(["useradd", "-M", "-d", str(STATE), *options, "horda-herdr"], check=True)
    ran = setup.run("install", setup.key)
    subprocess.run(["userdel", "horda-herdr"], check=True, capture_output=True)
    assert ran.returncode != 0 and "horda-herdr" in ran.stderr
    assert CLIENTS.read_text() == HORDAS and not SSHD.exists()
