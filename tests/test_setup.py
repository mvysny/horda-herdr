"""`setup` and `uninstall` themselves, with a real sshd to ask and the real users of the computer that this runs on. So only as root, and
only where HORDA_HERDR_THROWAWAY says that the computer is one to break, as in CI: design/testing.md."""

import grp
import os
import pwd
import subprocess
import tempfile
import time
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
CLIENTS = Path("/etc/ssh/horda_authorized_keys")


class Setup:
    def __init__(self, folder: Path) -> None:
        subprocess.run(["ssh-keygen", "-A"], check=True, capture_output=True)
        subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", folder / "phone"], check=True)
        self.key = (folder / "phone.pub").read_text().strip()
        self.bin = folder / "bin"
        self.bin.mkdir()
        self.program_is("systemctl", "exit 0")  # a container has none that works

    def another_key(self) -> str:
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{folder}/key"], check=True)
            return Path(folder, "key.pub").read_text().split()[1]

    def program_is(self, name: str, script: str) -> None:
        (self.bin / name).write_text(f"#!/bin/sh\n{script}\n")
        (self.bin / name).chmod(0o755)

    def run(self, *args: str, script: str = "setup", umask: int = 0o022) -> subprocess.CompletedProcess[str]:
        env = {"PATH": f"{self.bin}:/usr/bin:/usr/sbin"}
        command = [str(HERE / script), *args]
        return subprocess.run(command, env=env, check=False, capture_output=True, text=True, umask=umask)

    def install(self, umask: int = 0o022) -> str:
        ran = self.run(self.key, umask=umask)
        assert ran.returncode == 0, ran.stderr
        return ran.stdout

    def uninstall(self) -> None:
        ran = self.run(script="uninstall")
        assert ran.returncode == 0, ran.stderr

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


@pytest.fixture
def setup(tmp_path: Path) -> Iterator[Setup]:
    assert nothing_is_there() and not CLIENTS.exists(), "this computer has a horda-herdr, or a Gateway"
    Path("/run/sshd").mkdir(exist_ok=True)
    made = Setup(tmp_path)
    yield made
    OTHERS.unlink(missing_ok=True)
    CLIENTS.unlink(missing_ok=True)
    made.uninstall()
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


def test_without_a_key_all_is_ready_but_for_the_phone(setup: Setup) -> None:
    ran = setup.run()
    assert ran.returncode == 0 and "No phone can log in yet" in ran.stdout, ran.stderr
    assert user_exists() and PROGRAM.exists() and SSHD.exists() and not KEYS.exists()
    assert "No phone" not in setup.install()
    assert "No phone" not in setup.run().stdout
    assert KEYS.read_text().strip() == setup.key, "an update without the key keeps the phone's"


def test_another_key_is_added_and_all_others_stay(setup: Setup) -> None:
    """The owner's iPhone was offline once the iPad had been let in: its key had been replaced."""
    setup.install()
    tablet = f"ssh-ed25519 {setup.another_key()} tablet"
    for _ in range(2):  # the second time it is there already
        ran = setup.run(tablet)
        assert ran.returncode == 0, ran.stderr
        assert KEYS.read_text().splitlines() == [setup.key, tablet]
    setup.run()
    assert KEYS.read_text().splitlines() == [setup.key, tablet], "an update keeps all of them"


def test_a_key_gets_a_line_of_its_own_whatever_an_editor_left(setup: Setup) -> None:
    setup.install()
    KEYS.write_text("")
    assert "No phone can log in yet" in setup.run().stdout, "the last one was taken out"
    KEYS.write_text("ssh-ed25519 AAAA other")  # without an end of line
    setup.install()
    assert KEYS.read_text().splitlines() == ["ssh-ed25519 AAAA other", setup.key]


def test_a_host_key_that_ssh_keygen_does_not_know_hides_no_other(setup: Setup) -> None:
    """OpenSSH 10.4 made such keys as an experiment, and 10.6, which has another name for them, can't read them."""
    old = Path("/etc/ssh/ssh_host_experimental_key.pub")  # in the order of the names, before the one of RSA
    old.write_text(
        "ssh-mldsa44-ed25519@openssh.com AAAAH3NzaC1tbGRzYTQ0LWVkMjU1MTlAb3BlbnNzaC5jb20= root@tower\n"
    )
    try:
        ran = setup.run(setup.key)
    finally:
        old.unlink()
    assert ran.returncode == 0 and "(RSA)" in ran.stdout, ran.stderr
    assert old.name in ran.stderr, "it says which one it is"


def test_two_keys_stop_it(setup: Setup) -> None:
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


def test_rules_for_the_users_group_stop_it_before_anybody_can_log_in(setup: Setup) -> None:
    """Which sshd passes over as long as there is no such user."""
    OTHERS.write_text("Match Group *,!wheel\n  ForceCommand /bin/other\n")
    setup.stops("keeps this from holding")
    assert user_exists() and not KEYS.exists()


@pytest.mark.parametrize(
    ("line", "own"), [("AllowUsers alice", "horda-herdr@*"), ("AllowGroups wheel", "horda-herdr")]
)
def test_an_sshd_that_lets_only_others_in_stops_it(setup: Setup, line: str, own: str) -> None:
    OTHERS.write_text(f"{line} not-horda-herdr\n")
    setup.stops(line.split()[0])
    assert nothing_is_there()
    OTHERS.write_text(f"{line} {own}\n")
    setup.install()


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
    subprocess.run(["userdel", "horda-herdr"], check=True)


# --- uninstall ------------------------------------------------------------------------------------


def test_uninstall_leaves_nothing_and_the_gateways_other_clients(setup: Setup) -> None:
    said = setup.install()
    [own] = [line for line in said.splitlines() if line.endswith(" horda-herdr")]
    others = f"{setup.key} horda@laptop\n{setup.key} not-horda-herdr\n"
    CLIENTS.write_text(f"{own}\n{others}")
    CLIENTS.chmod(0o644)
    running = subprocess.Popen(["runuser", "-u", "horda-herdr", "--", "sleep", "1000"])
    setup.uninstall()
    assert nothing_is_there() and running.wait(10) != 0
    assert CLIENTS.read_text() == others and CLIENTS.stat().st_mode & 0o777 == 0o644
    setup.uninstall()


def test_uninstall_waits_for_what_it_killed_to_be_gone(setup: Setup) -> None:
    setup.install()
    setup.program_is("pkill", '(sleep 1; exec /usr/bin/pkill "$@") >/dev/null 2>&1 &')
    running = subprocess.Popen(["runuser", "-u", "horda-herdr", "--", "sleep", "1000"])
    time.sleep(0.5)  # until it is that user's
    setup.uninstall()
    assert nothing_is_there() and running.wait(10) != 0


def test_uninstall_keeps_the_user_tied_until_it_is_gone(setup: Setup) -> None:
    setup.install()
    setup.program_is("userdel", "echo 'userdel: user is in use' >&2; exit 8")
    ran = setup.run(script="uninstall")
    assert ran.returncode != 0 and "in use" in ran.stderr
    assert user_exists() and SSHD.exists() and PROGRAM.exists() and not KEYS.exists()
    (setup.bin / "userdel").unlink()


def test_uninstall_leaves_a_user_with_another_home_alone(setup: Setup, tmp_path: Path) -> None:
    home = tmp_path / "home"
    subprocess.run(["useradd", "--system", "-m", "-d", home, "horda-herdr"], check=True)
    ran = setup.run(script="uninstall")
    assert ran.returncode != 0 and "isn't /var/lib/horda-herdr" in ran.stderr
    assert user_exists() and home.is_dir()
    subprocess.run(["userdel", "horda-herdr"], check=True)


def test_uninstall_reloads_an_sshd_that_runs_and_starts_none(setup: Setup, tmp_path: Path) -> None:
    asked = tmp_path / "asked"
    for active, wanted in (("ssh", ["reload ssh"]), ("none", [])):
        setup.program_is("systemctl", f'echo "$*" >> {asked}\n[ "$1" = reload ] || [ "$3" = {active} ]')
        asked.write_text("")
        setup.uninstall()
        assert [each for each in asked.read_text().splitlines() if "is-active" not in each] == wanted
