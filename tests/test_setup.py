"""`setup` itself, with a real sshd to ask and the real users of the computer that this runs on. So only as root, and
only where HORDA_HERDR_THROWAWAY says that the computer is one to break, as in CI: design/testing.md."""

import grp
import os
import pwd
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("HORDA_HERDR_THROWAWAY") != "yes" or os.getuid() != 0,
    reason="takes a throwaway computer, and root",
)

HERE = Path(__file__).parent.parent
HOME = Path("/var/lib/horda-herdr")
PROGRAM = Path("/usr/local/bin/horda-herdr")
SSHD = Path("/etc/ssh/sshd_config.d/11-horda-herdr.conf")
KEYS = Path("/etc/ssh/horda_herdr_authorized_keys")
OTHERS = Path("/etc/ssh/sshd_config.d/05-others.conf")


class Setup:
    def __init__(self, folder: Path) -> None:
        subprocess.run(["ssh-keygen", "-A"], check=True, capture_output=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", folder / "phone"], check=True)
        self.key = (folder / "phone.pub").read_text().strip()
        self.bin = folder / "bin"
        self.bin.mkdir()
        self.program_is("systemctl", "exit 0")  # a container has none that works

    def program_is(self, name: str, script: str) -> None:
        (self.bin / name).write_text(f"#!/bin/sh\n{script}\n")
        (self.bin / name).chmod(0o755)

    def run(self, *args: str, umask: int = 0o022) -> subprocess.CompletedProcess[str]:
        env = {"PATH": f"{self.bin}:/usr/bin:/usr/sbin"}
        command = [str(HERE / "setup"), *args]
        return subprocess.run(command, env=env, check=False, capture_output=True, text=True, umask=umask)

    def install(self, umask: int = 0o022) -> str:
        ran = self.run(self.key, umask=umask)
        assert ran.returncode == 0, ran.stderr
        return ran.stdout

    def stops(self, why: str, *args: str) -> None:
        ran = self.run(*(args or [self.key]))
        assert ran.returncode != 0 and why in ran.stderr, ran.stderr


def user_exists() -> bool:
    try:
        pwd.getpwnam("horda-herdr")
    except KeyError:
        return False
    return True


def nothing_is_there() -> bool:
    return not (user_exists() or any(each.exists() for each in (HOME, PROGRAM, SSHD, KEYS)))


def as_its_user(script: str) -> bool:
    ran = subprocess.run(["runuser", "-u", "horda-herdr", "--", "sh", "-c", script], check=False)
    return ran.returncode == 0


def remove() -> None:
    """What README.md says, but for sshd."""
    text = (HERE / "README.md").read_text()
    for line in re.findall(r"^sudo (rm|pkill|userdel) (.*?)(?: +#.*)?$", text, re.MULTILINE):
        subprocess.run([line[0], *line[1].split()], check=False, capture_output=True)


@pytest.fixture
def setup(tmp_path: Path) -> Iterator[Setup]:
    assert nothing_is_there(), "this computer has a horda-herdr"
    Path("/run/sshd").mkdir(exist_ok=True)
    yield Setup(tmp_path)
    OTHERS.unlink(missing_ok=True)
    remove()
    assert nothing_is_there()


@pytest.mark.parametrize("umask", [0o022, 0o077])
def test_install(setup: Setup, umask: int) -> None:
    said = setup.install(umask)
    asked = ["sshd", "-T", "-C", "user=horda-herdr,host=localhost,addr=::1"]
    holds = subprocess.run(asked, check=True, capture_output=True, text=True).stdout.lower().splitlines()
    assert {"forcecommand /usr/local/bin/horda-herdr", "disableforwarding yes", "permittty no"} <= set(holds)
    assert (HOME / "id_ed25519.pub").read_text().strip() in said
    assert KEYS.read_text().strip() == setup.key
    for each in (PROGRAM, SSHD, KEYS):
        assert each.stat().st_uid == 0 and each.stat().st_mode & 0o022 == 0
    assert as_its_user(f"cat {PROGRAM} {KEYS} >/dev/null"), "sshd reads the keys as that user"
    assert (HOME / "id_ed25519").stat().st_mode & 0o077 == 0


def test_the_same_again_is_the_update(setup: Setup) -> None:
    first = setup.install()
    PROGRAM.write_text("an older one")
    assert setup.install() == first, "the key stays"
    assert PROGRAM.read_bytes() == (HERE / "horda-herdr").read_bytes()


def test_as_root_it_touches_nothing_in_the_home(setup: Setup) -> None:
    setup.install()
    victims = [Path(f"/etc/victim-{number}") for number in range(3)]
    for each in victims:
        each.write_text("root's\n")
        each.chmod(0o600)
    assert as_its_user(
        f"cd {HOME} && rm id_ed25519.pub && ln -s /etc/victim-0 id_ed25519.pub && ln -s /etc/victim-1 known_hosts"
        " && mkdir .ssh && ln -s /etc/victim-2 .ssh/authorized_keys && ln -s /etc/victim-2 x"
    )
    setup.install()
    try:
        for each in victims:
            state = each.stat()
            assert (each.read_text(), state.st_uid, state.st_mode & 0o777) == ("root's\n", 0, 0o600)
    finally:
        for each in victims:
            each.unlink()


@pytest.mark.parametrize(
    "key",
    [
        "",
        "id_ed25519.pub",
        'command="/bin/sh" ssh-ed25519 AAAA',
        "ssh-ed25519 AAAA one\nssh-ed25519 AAAA two",
        'ssh-ed25519 AAAA one\ncommand="/bin/sh" ssh-ed25519 AAAA two',
    ],
)
def test_what_is_no_key_stops_it(setup: Setup, key: str) -> None:
    setup.stops("key", key)
    assert nothing_is_there()


def test_a_key_that_was_cut_off_stops_it(setup: Setup) -> None:
    setup.stops("a part of the public key is missing", setup.key[:40])
    assert nothing_is_there()


def test_an_sshd_that_is_off_stays_off(setup: Setup, tmp_path: Path) -> None:
    asked = tmp_path / "asked"
    setup.program_is("systemctl", f'echo "$*" >> {asked}\nexit 3')
    setup.stops("sshd doesn't run")
    assert "start" not in asked.read_text() and nothing_is_there()


def test_an_sshd_that_waits_for_a_connection_is_started(setup: Setup, tmp_path: Path) -> None:
    """As Ubuntu's, whose service is called ssh, and which can't check its settings before."""
    up = tmp_path / "up"
    setup.program_is(
        "systemctl",
        f"""case "$*" in
            "-q is-active ssh.socket") ;;
            "start ssh") touch {up}; rm -f {OTHERS} ;;
            "-q is-active ssh" | "reload ssh") [ -e {up} ] ;;
            *) exit 3 ;;
        esac""",
    )
    OTHERS.write_text("NoSuchWord yes\n")
    setup.install()
    assert up.exists()


def test_without_a_key_it_says_how(setup: Setup) -> None:
    setup.stops("usage", *[setup.key] * 2)
    assert nothing_is_there()


def test_tailscales_ssh_server_stops_it(setup: Setup) -> None:
    setup.program_is("tailscale", """echo '{"RunSSH": true}'""")
    setup.stops("Tailscale")
    assert nothing_is_there()
    setup.program_is("tailscale", """echo '{"RunSSH": false}'""")
    setup.install()


def test_an_sshd_that_is_broken_already_stops_it(setup: Setup) -> None:
    OTHERS.write_text("NoSuchWord yes\n")
    setup.stops("without horda-herdr")
    assert nothing_is_there()


@pytest.mark.parametrize(
    "line", ["ForceCommand /bin/other", "PermitTTY yes", "TrustedUserCAKeys /etc/ssh/ca.pub"]
)
def test_another_file_that_overrides_it_stops_it_before_anybody_can_log_in(setup: Setup, line: str) -> None:
    OTHERS.write_text(f"Match User horda-herdr\n  {line}\n")
    setup.stops("keeps this from holding")
    assert not user_exists() and not KEYS.exists()


def test_an_update_that_stops_leaves_the_user_tied(setup: Setup) -> None:
    setup.install()
    OTHERS.write_text("Match User horda-herdr\n  PermitTTY yes\n")
    setup.stops("PermitTTY no")
    assert SSHD.read_bytes() == (HERE / "sshd.conf").read_bytes()


def test_a_user_in_another_group_stops_it(setup: Setup) -> None:
    try:
        grp.getgrnam("libvirt")
    except KeyError:
        subprocess.run(["groupadd", "--system", "libvirt"], check=True)
    subprocess.run(["useradd", "--system", "-m", "-d", HOME, "-G", "libvirt", "horda-herdr"], check=True)
    setup.stops("other groups")
    assert not KEYS.exists()


def test_a_home_that_is_not_the_users_stops_it(setup: Setup) -> None:
    """As the versions before had it, or where the user is somebody else's."""
    subprocess.run(["useradd", "--system", "-M", "-d", HOME, "horda-herdr"], check=True)
    HOME.mkdir()
    setup.stops("remove the older")
    HOME.rmdir()
    assert not KEYS.exists()
