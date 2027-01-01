"""What a phone sees of two VMs, `web` and `phone`, each with a real herdr-core."""

import base64
import json
import struct
import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from host import VM, Host
from phone import CLOSE, DATA, RESIZE, Phone, Refusal, space

Connect = Callable[[], Phone]


def refusal(phone: Phone, method: str, **params: Any) -> str:
    with pytest.raises(Refusal) as refused:
        phone.call(method, **params)
    return refused.value.kind


def layout_of(vm: VM) -> Any:
    return vm.ask("doc.get", name="herdr-app")["value"]


# --- the terminals --------------------------------------------------------------------------------


def test_the_terminals_of_all_vms_are_one_list(web: VM, other: VM, connect: Connect) -> None:
    assert web.run("shop", "build") == other.run("shop", "agent") == "t1"
    phone = connect()
    build, agent = phone.named("build"), phone.named("agent")
    assert build != agent and build.startswith("t1") and agent.startswith("t1")
    assert phone.terminals[build]["cwd"] == f"/web{web.home}/shop"
    assert phone.terminals[agent]["cwd"] == f"/phone{other.home}/shop"
    assert phone.call("server.status")["live"] == 2


def test_the_ids_are_the_same_in_the_next_connection(web: VM, other: VM, connect: Connect) -> None:
    web.run("shop", "build")
    other.run("shop", "agent")
    first, second = connect(), connect()
    assert first.terminals.keys() == second.terminals.keys() and len(first.terminals) == 2
    assert first.hello["core"] == second.hello["core"]


def test_a_terminal_that_comes_and_ends_is_told(web: VM, connect: Connect) -> None:
    phone = connect()
    own = web.run("shop", "build", command="read line")
    build = phone.named("build")
    web.hc("send", own, "go")
    phone.until(lambda: phone.terminals[build]["state"] == "finished")
    web.hc("rm", own)
    phone.until(lambda: build not in phone.terminals)


def test_a_status_is_passed_on_as_it_is(web: VM, connect: Connect) -> None:
    said = r"printf '\033]7501;state=blocked:app=t1\033\\'; exec sleep 1000"
    phone = connect()
    web.run("shop", "agent", command=f"sleep 1; {said}")
    agent = phone.named("agent")
    status = phone.until(lambda: phone.terminals[agent]["status"])
    assert (status["state"], status["app"]) == ("blocked", "t1"), "no id of a terminal's, though it looks it"


def test_events_go_on_past_the_first_credit(web: VM, connect: Connect) -> None:
    own = web.run("shop", "build")
    phone = connect()
    build = phone.named("build")
    web.label_often(own, times=800)  # each with a kilobyte, and a channel starts with 256 of them
    phone.until(lambda: phone.terminals[build]["labels"].get("number") == "799")


def test_what_is_asked_of_a_terminal_reaches_that_one_alone(web: VM, other: VM, connect: Connect) -> None:
    assert web.run("shop", "build") == other.run("shop", "agent")
    phone = connect()
    build, agent = phone.named("build"), phone.named("agent")
    labels = {"herdr.seen": "3", "terminal": "t1"}  # the second is no id, though it looks it
    phone.call("terminal.label", terminal=build, labels=labels)
    phone.until(lambda: phone.terminals[build]["labels"] == labels)
    assert connect().terminals[build]["labels"] == labels
    assert phone.call("terminal.get", terminal=build)["address"] == build
    phone.call("terminal.kill", terminal=build)
    phone.until(lambda: phone.terminals[build]["state"] == "finished")
    phone.call("terminal.rm", terminal=build)
    phone.until(lambda: build not in phone.terminals)
    assert web.terminals() == {}
    assert other.terminals()["t1"]["state"] == "live"
    assert phone.terminals[agent]["labels"] == {}


def test_a_terminal_that_is_no_vms_is_not_found(web: VM, connect: Connect) -> None:
    web.run("shop", "build")
    phone = connect()
    build = phone.named("build")
    wrong = build[:-1] + ("0" if build[-1] != "0" else "1")
    for terminal in ("t1", wrong, f"web/{build}", "", None, 7):
        assert refusal(phone, "terminal.kill", terminal=terminal) == "not_found"
    assert web.terminals()["t1"]["state"] == "live"


# --- attached -------------------------------------------------------------------------------------


def test_typing_and_size_reach_the_program_and_its_output_the_phone(web: VM, connect: Connect) -> None:
    web.run("shop", "shell", command="exec sh")
    phone = connect()
    channel = phone.attach(phone.named("shell"))
    phone.frame(channel, DATA, b"echo sum-$((40 + 2)); pwd\r")
    phone.until(lambda: b"sum-42" in phone.output.get(channel, b""))
    phone.until(lambda: f"{web.home}/shop".encode() in phone.output[channel].replace(b"\r\n", b""))
    phone.frame(channel, RESIZE, struct.pack("<HH", 71, 33))
    phone.frame(channel, DATA, b"stty size\r")
    phone.until(lambda: b"33 71" in phone.output[channel])
    phone.frame(channel, DATA, b"exit\r")
    phone.until(lambda: channel in phone.closed)
    assert b'"exited"' in phone.closed[channel]


def test_two_terminals_at_once_dont_mix(web: VM, other: VM, connect: Connect) -> None:
    for vm in (web, other):
        vm.run("shop", f"in-{vm.name}", command="exec cat")
    phone = connect()
    channels = {vm.name: phone.attach(phone.named(f"in-{vm.name}")) for vm in (web, other)}
    assert len(set(channels.values())) == 2
    for name, channel in channels.items():
        phone.frame(channel, DATA, f"only-{name}\r".encode())
    for name, channel in channels.items():
        phone.until(lambda: phone.output.get(channel, b"").count(f"only-{name}".encode()) == 2)  # noqa: B023
    assert b"only-phone" not in phone.output[channels["web"]]
    assert b"only-web" not in phone.output[channels["phone"]]


def test_much_output_comes_to_its_end(web: VM, connect: Connect) -> None:
    web.run("shop", "much", command="read line; seq 1 300000; echo the-end; exec sleep 1000")
    phone = connect()
    channel = phone.attach(phone.named("much"))
    phone.frame(channel, DATA, b"\r")
    phone.until(lambda: b"the-end" in phone.output.get(channel, b""), seconds=30)


def test_detaching_leaves_the_terminal(web: VM, connect: Connect) -> None:
    web.run("shop", "shell", command="exec sh")
    phone = connect()
    shell = phone.named("shell")
    channel = phone.attach(shell)
    phone.frame(channel, CLOSE)
    phone.until(lambda: channel in phone.closed)
    assert phone.terminals[shell]["state"] == "live"
    assert phone.attach(shell) != channel


# --- a photo for a terminal -----------------------------------------------------------------------


def photo(size: int) -> str:
    return base64.b64encode(bytes(range(256)) * (size // 256) + bytes(size % 256)).decode()


def test_a_photo_lands_in_the_vm_of_its_terminal(web: VM, other: VM, connect: Connect) -> None:
    assert web.run("shop", "build") == other.run("shop", "agent")
    phone = connect()
    assert "terminal.put" in phone.hello["methods"]
    agent = phone.named("agent")
    put = phone.call("terminal.put", terminal=agent, name="IMG 1.jpg", data=photo(1000))
    path = Path(put["path"])
    assert path.is_relative_to(other.home), "as the program in the VM has to read it, without the VM's name"
    assert path.read_bytes() == base64.b64decode(photo(1000)) and put["bytes"] == 1000
    assert path.suffix == ".jpg"
    assert not list(web.home.rglob("*.jpg"))
    phone.call("terminal.kill", terminal=agent)
    phone.call("terminal.rm", terminal=agent)
    phone.until(lambda: not path.exists())


def test_the_biggest_photo_cuts_no_terminal_off(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "shell", command="exec sh")
    phone = connect()
    shell = phone.named("shell")
    channel = phone.attach(shell)
    most = 8 << 20
    put = phone.call("terminal.put", terminal=shell, name="big.png", data=photo(most))
    assert Path(put["path"]).stat().st_size == put["bytes"] == most
    assert (
        refusal(phone, "terminal.put", terminal=shell, name="big.png", data=photo(most + 1))
        == "invalid_params"
    )
    phone.frame(channel, DATA, b"echo sum-$((40 + 2))\r")
    phone.until(lambda: b"sum-42" in phone.output.get(channel, b""))
    assert channel not in phone.closed
    assert "lost" not in host.log.read_text()


# --- a new terminal -------------------------------------------------------------------------------


def test_a_new_terminal_goes_to_the_vm_of_its_folder(web: VM, other: VM, connect: Connect) -> None:
    (other.home / "shop").mkdir()
    phone = connect()
    folder = f"/phone{other.home}/shop"
    options = {"env": {"COLOUR": "red"}, "labels": {"herdr.seen": "0"}, "name": "mine"}
    made = phone.call("terminal.run", cwd=folder, **options)
    assert made["cwd"] == folder
    assert phone.named("mine") == made["address"]
    channel = phone.attach(made["address"])
    phone.frame(channel, DATA, b"echo $COLOUR-$((1 + 1))\r")
    phone.until(lambda: b"red-2" in phone.output.get(channel, b""))
    assert web.terminals() == {} and len(other.terminals()) == 1


def test_a_new_terminal_in_no_vms_folder_is_refused(web: VM, other: VM, connect: Connect) -> None:
    phone = connect()
    for folder in ("/", str(web.home), f"/webs{web.home}", f"/db{web.home}", "web", None):
        assert refusal(phone, "terminal.run", cwd=folder) == "invalid_params"
    assert web.terminals() == other.terminals() == {}


# --- the layout -----------------------------------------------------------------------------------


def test_each_folder_is_a_space_with_its_vms_name(web: VM, other: VM, connect: Connect) -> None:
    web.run("shop", "build")
    web.run("shop", "agent")
    web.run("", "home")
    other.run("shop", "tests")
    phone = connect()
    assert phone.spaces() == {
        "shop (web)": ["build", "agent"],
        "~ (web)": ["home"],
        "shop (phone)": ["tests"],
    }
    folders = {each["name"]: each["folder"] for each in phone.layout()[0]}
    assert folders["shop (web)"] == f"/web{web.home}/shop"
    assert layout_of(web) is None, "looking writes nothing"


def test_hordas_terminals_are_in_the_spaces_of_its_groups(web: VM, connect: Connect) -> None:
    group = "g" + base64.b64encode(b"work/shop").decode()
    labels = ("--label", f"horda_group={group}", "--label", "horda_program=lazygit")
    web.run("work/shop/src", None, *labels)
    web.run("work/shop", "build")
    assert connect().spaces() == {"shop (web)": ["lazygit", "build"]}


def test_a_space_goes_with_its_last_terminal(web: VM, connect: Connect) -> None:
    web.run("shop", "build")
    own = web.run("blog", "agent")
    phone = connect()
    assert phone.spaces() == {"shop (web)": ["build"], "blog (web)": ["agent"]}
    web.hc("kill", own)
    phone.until_spaces({"shop (web)": ["build"]})


def test_what_the_phone_writes_goes_into_the_vms_own_layout(web: VM, other: VM, connect: Connect) -> None:
    own = web.run("shop", "build")
    other.run("shop", "tests")
    phone = connect()
    spaces, version = phone.layout()
    [mine] = [each for each in spaces if each["name"] == "shop (web)"]
    mine["name"], mine["tabs"][0]["name"] = "Our shop (web)", "compiler"
    phone.write(spaces, version)
    assert phone.spaces() == {"Our shop (web)": ["compiler"], "shop (phone)": ["tests"]}
    [written] = layout_of(web)["spaces"]
    assert (written["name"], written["folder"]) == ("Our shop", f"{web.home}/shop")
    assert written["tabs"][0]["root"]["children"][0]["content"] == {"terminal": own}
    assert layout_of(other) is None, "only where it changed"
    assert connect().spaces() == phone.spaces()
    assert refusal(phone, "doc.set", name="herdr-app", value={"spaces": []}, version=version) == "conflict"


def test_the_phone_has_time_to_place_its_own_terminal(web: VM, connect: Connect) -> None:
    (web.home / "shop").mkdir()
    phone = connect()
    folder = f"/web{web.home}/shop"
    made = phone.call("terminal.run", cwd=folder, name="mine")["address"]
    time.sleep(1)  # LAYOUT_SECONDS is over by now
    assert phone.spaces() == {}
    phone.write([space(folder, "new", made)], phone.layout()[1])
    phone.until_spaces({"new (web)": ["tab 1"]})


def test_a_terminal_that_the_phone_never_placed_gets_a_space(web: VM, connect: Connect) -> None:
    (web.home / "shop").mkdir()
    phone = connect()
    phone.call("terminal.run", cwd=f"/web{web.home}/shop", name="mine")
    phone.until_spaces({"shop (web)": ["mine"]})


def test_a_layout_that_something_in_the_vm_wrote_is_shown(web: VM, connect: Connect) -> None:
    own = web.run("shop", "build")
    phone = connect()
    before = phone.layout()[1]
    value = {"spaces": [space(f"{web.home}/shop", "Ours", own)], "theirs": 1}
    web.ask("doc.set", name="herdr-app", value=value, version=0)
    phone.until(lambda: any(each["type"] == "doc" for each in phone.events))
    phone.until_spaces({"Ours (web)": ["tab 1"]})
    spaces, version = phone.layout()
    assert version > before
    spaces[0]["name"] = "Mine (web)"
    phone.write(spaces, version)
    assert layout_of(web)["theirs"] == 1, "what isn't understood stays"


def test_panes_of_a_joined_machine_stay_where_the_phone_doesnt_see_them(web: VM, connect: Connect) -> None:
    build, agent = web.run("shop", "build"), web.run("shop", "agent")

    def split(id: str, kind: str, *inside: Any) -> Any:
        panes = [
            {"content": {"terminal": each}, "id": f"pa{each}", "type": "block"}
            if isinstance(each, str)
            else each
            for each in inside
        ]
        return {"children": panes, "id": id, "type": kind}

    def layout(name: str, *inside: Any) -> list[Any]:
        """A space of `box` alone, and one with a tab of `box` alone and one with this inside."""
        ours = space(f"{web.home}/shop", "ours", "box/t3")
        ours["name"] = name
        ours["tabs"].append({"id": "tb1", "name": "both", "root": split("tb1", "row", *inside)})
        return [space("/srv", "theirs", "box/t4"), ours]

    before = layout("shop", "box/t2", build, split("s1", "column", "box/t1", agent))
    web.ask("doc.set", name="herdr-app", value={"spaces": before}, version=0)
    phone = connect()
    assert phone.spaces() == {"shop (web)": ["both"]}

    spaces, version = phone.layout()
    spaces[0]["name"] = "Our shop (web)"
    phone.write(spaces, version)
    after = layout("Our shop", "box/t2", build, split("s1", "column", "box/t1", agent))
    assert layout_of(web)["spaces"] == after, "each is where it was"
    assert phone.layout()[0] == spaces

    spaces[0]["tabs"][0]["root"]["children"].pop()  # the split, of which it saw `agent` alone
    phone.write(spaces, phone.layout()[1])
    after = layout("Our shop", "box/t2", build, split("s1", "column", "box/t1"))
    assert layout_of(web)["spaces"] == after

    phone.write([], phone.layout()[1])
    assert layout_of(web)["spaces"] == layout("Our shop", "box/t2", split("s1", "column", "box/t1"))


@pytest.mark.parametrize(
    ("typed", "kept"),
    [
        ("ours (web)", "ours"),
        ("ours", "ours"),
        ("shop (web) 2", "shop 2"),
        ("a (web) b (web)", "a (web) b"),
        ("shop (phone)", "shop (phone)"),
    ],
)
def test_a_new_name_of_a_space_is_kept_without_the_vms(
    web: VM, connect: Connect, typed: str, kept: str
) -> None:
    web.run("shop", "build")
    phone = connect()
    spaces, version = phone.layout()
    spaces[0]["name"] = typed
    phone.write(spaces, version)
    phone.until_spaces({f"{kept} (web)": ["build"]})
    assert [each["name"] for each in layout_of(web)["spaces"]] == [kept]


def test_a_space_has_the_terminals_of_one_vm(web: VM, other: VM, connect: Connect) -> None:
    web.run("shop", "build")
    other.run("shop", "tests")
    phone = connect()
    both = space(f"/web{web.home}/shop", "both", phone.named("build"), phone.named("tests"))
    version = phone.layout()[1]
    value = {"spaces": [both]}
    assert refusal(phone, "doc.set", name="herdr-app", value=value, version=version) == "invalid_params"
    assert layout_of(web) is None and layout_of(other) is None


# --- VMs that come, go and fail -------------------------------------------------------------------


def test_a_vm_that_is_shut_down_takes_its_terminals_along(web: VM, other: VM, connect: Connect) -> None:
    web.run("shop", "build")
    other.run("shop", "tests")
    phone = connect()
    build, channel = phone.named("build"), phone.attach(phone.named("build"))
    web.shut_down()
    phone.until(lambda: build not in phone.terminals and channel in phone.closed)
    phone.until_spaces({"shop (phone)": ["tests"]})
    web.start()
    web.run("shop", "again")
    phone.named("again")
    phone.until_spaces({"shop (web)": ["again"], "shop (phone)": ["tests"]})


def test_a_connection_that_is_lost_comes_back(web: VM, connect: Connect) -> None:
    own = web.run("shop", "build")
    phone = connect()
    build = phone.named("build")
    channel = phone.attach(build)
    [pid] = subprocess.run(
        ["pgrep", "-f", f"^{web.folder}/bin/herdr-core connect"], check=False, capture_output=True, text=True
    ).stdout.split()
    subprocess.run(["kill", pid], check=True)
    phone.until(lambda: build not in phone.terminals and channel in phone.closed)
    assert phone.named("build") == build
    assert web.terminals()[own]["state"] == "live"


def test_a_vm_without_herdr_core_is_left_out(web: VM, other: VM, connect: Connect) -> None:
    other.core_is("")
    web.run("shop", "build")
    assert connect().spaces() == {"shop (web)": ["build"]}


@pytest.mark.parametrize(
    "script",
    [
        "exec sleep 1000",
        "read hello; exec sleep 1000",
        "echo nonsense; exec sleep 1000",
        """read hello; echo '{"id":0,"result":{"framed":true}}'; exec cat /dev/zero""",
        "exit 1",
    ],
)
def test_a_vm_whose_core_is_broken_holds_up_nobody(web: VM, other: VM, connect: Connect, script: str) -> None:
    other.core_is(script)
    web.run("shop", "build")
    began = time.monotonic()
    phone = connect()
    assert phone.spaces() == {"shop (web)": ["build"]}
    assert time.monotonic() - began < 6
    phone.call("terminal.kill", terminal=phone.named("build"))


# --- what is refused ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "method", ["machine.exec", "machine.add", "file.read", "file.write", "server.stop", "terminal.put_begin"]
)
def test_a_method_that_isnt_on_the_list_is_refused(web: VM, connect: Connect, method: str) -> None:
    web.run("shop", "build")
    phone = connect()
    assert method not in phone.hello["methods"]
    params = {"argv": ["touch", "it-ran"], "path": "/etc/hostname", "terminal": phone.named("build")}
    assert refusal(phone, method, **params) == "unknown_method"


def test_the_home_folder_is_the_one_that_the_vms_are_in(web: VM, connect: Connect) -> None:
    phone = connect()
    asked: dict[str, Any] = {"line": 'printf %s "$HOME"', "timeout": 10}
    ran = phone.call("machine.exec", **asked)
    assert base64.b64decode(ran["stdout"]) == b"/" and ran["code"] == 0
    real = json.loads(web.hc("exec", "--json", asked["line"]))
    assert {key: type(each) for key, each in ran.items()} == {key: type(each) for key, each in real.items()}
    assert refusal(phone, "machine.exec", **asked, cwd="/web") == "unknown_method"


def listed(phone: Phone, folder: Any) -> list[str]:
    """As "Browse" in the app asks for it."""
    ran = phone.call("machine.exec", argv=["ls", "-1p"], cwd=folder, timeout=10)
    assert ran["code"] == 0
    return base64.b64decode(ran["stdout"]).decode().splitlines()


def test_the_phone_browses_from_the_vms_to_their_folders(web: VM, other: VM, connect: Connect) -> None:
    (web.home / "my work/Žltý kôň").mkdir(parents=True)
    (web.home / "my work/notes.txt").touch()
    (other.home / "shop").mkdir()
    phone = connect()
    assert listed(phone, "/") == ["phone/", "web/"]
    assert "etc/" in listed(phone, "/web") and "etc/" in listed(phone, "/web/")
    assert "my work/" in listed(phone, f"/web{web.home}")
    assert listed(phone, f"/web{web.home}/my work") == ["notes.txt", "Žltý kôň/"]
    assert "shop/" in listed(phone, f"/phone{other.home}")
    started = phone.call("terminal.run", cwd=f"/web{web.home}/my work/Žltý kôň", argv=["sleep", "1000"])
    assert started["cwd"] == f"/web{web.home}/my work/Žltý kôň"
    other.shut_down()
    phone.until(lambda: listed(phone, "/") == ["phone (off)/", "web/"])


def test_a_folder_that_isnt_there_cant_be_browsed(web: VM, other: VM, host: Host, connect: Connect) -> None:
    other.shut_down()
    phone = connect()
    ls = {"argv": ["ls", "-1p"]}
    assert listed(phone, "/") == ["phone (off)/", "web/"]
    assert refusal(phone, "machine.exec", **ls, cwd=f"/web{web.home}/gone") == "spawn_failed"
    for nowhere in ("/etc", "/webs", "web", "/phone (off)x", "phone (off)", "", None, 5, ["/web"]):
        assert refusal(phone, "machine.exec", **ls, cwd=nowhere) == "invalid_params"
    assert refusal(phone, "machine.exec", **ls) == "unknown_method"
    assert host.starts() == 0


def test_a_vm_that_is_off_is_turned_on_once_it_is_opened(
    web: VM, other: VM, host: Host, connect: Connect
) -> None:
    (other.home / "shop").mkdir()
    other.shut_down()
    phone = connect()
    assert listed(phone, "/") == ["phone (off)/", "web/"]
    assert "etc/" in listed(phone, "/web")
    assert host.starts() == 0
    assert "etc/" in listed(phone, "/phone (off)")
    assert host.starts() == 1
    assert listed(phone, "/") == ["phone/", "web/"]
    # The app goes on below the name that it was told.
    shop = f"/phone (off){other.home}/shop"
    assert "shop/" in listed(phone, f"/phone (off){other.home}") and listed(phone, shop) == []
    started = phone.call("terminal.run", cwd=shop, argv=["sleep", "1000"], name="agent")
    assert started["cwd"] == f"/phone{other.home}/shop"
    phone.write([space(shop, "mine", started["address"])], phone.layout()[1])
    phone.until_spaces({"mine (phone)": ["tab 1"]})
    assert [each["folder"] for each in phone.layout()[0]] == [f"/phone{other.home}/shop"]
    assert [each["folder"] for each in layout_of(other)["spaces"]] == [f"{other.home}/shop"]
    assert host.starts() == 1


def test_a_vm_that_boots_is_waited_for(web: VM, other: VM, host: Host, connect: Connect) -> None:
    other.shut_down()
    other.boots()
    web.run("shop", "build")
    phone = connect()
    first: list[list[str]] = []
    taps = [threading.Thread(target=lambda: first.append(listed(phone, "/phone (off)"))) for _ in range(2)]
    for each in taps:
        each.start()
        time.sleep(0.1)  # the second while the Gateway still starts it
    threading.Timer(5, other.has_booted).start()
    assert phone.spaces() == {"shop (web)": ["build"]}
    host.until_logged("phone: .*isn't reached")
    assert listed(phone, "/") == ["phone (off)/", "web/"]
    assert "etc/" in listed(phone, "/phone (off)")
    for each in taps:
        each.join()
    assert ["etc/" in each for each in first] == [True, True]


def test_a_phone_that_comes_back_while_a_vm_boots_finds_it(
    web: VM, other: VM, host: Host, connect: Connect
) -> None:
    other.shut_down()
    other.boots()
    phone = connect()
    tap = threading.Thread(target=lambda: listed(phone, "/phone (off)"))
    tap.start()
    host.until_logged("phone: .*isn't reached")
    again = connect()
    time.sleep(3)  # it has been tried by now
    assert listed(again, "/") == ["phone (off)/", "web/"]
    threading.Timer(3, other.has_booted).start()
    assert "etc/" in listed(again, "/phone (off)")
    assert listed(again, "/") == ["phone/", "web/"] and host.starts() == 1
    tap.join()


@pytest.mark.parametrize("has_no_core", [True, False])
def test_only_a_vm_that_is_off_or_boots_is_shown_as_off(
    web: VM, other: VM, host: Host, connect: Connect, has_no_core: bool
) -> None:
    if has_no_core:
        other.core_is("")
    else:
        other.refuses_the_gateway()
    phone = connect()
    assert listed(phone, "/") == ["web/"]
    other.shut_down()
    host.until_logged("phone: runs no more")
    assert listed(phone, "/") == ["phone (off)/", "web/"]
    other.start()
    host.until_logged("(?s)phone: runs no more.*(no herdr-core answers there|isn't reached)")
    assert listed(phone, "/") == ["web/"]
    other.pause()
    host.until_logged("(?s)phone: runs no more.*phone: runs no more")
    assert listed(phone, "/") == ["web/"]
    assert refusal(phone, "machine.exec", argv=["ls", "-1p"], cwd="/phone") == "invalid_params"
    assert host.starts() == 0


def test_a_vm_that_cant_be_started_says_why(web: VM, other: VM, host: Host, connect: Connect) -> None:
    other.shut_down()
    host.gateway_is(cant_start="no file '/var/lib/phone.qcow2'")
    phone = connect()
    refused: list[Refusal] = []

    def tap() -> None:
        with pytest.raises(Refusal) as refusal:
            listed(phone, "/phone (off)")
        refused.append(refusal.value)

    taps = [threading.Thread(target=tap) for _ in range(2)]
    for each in taps:
        each.start()
    for each in taps:
        each.join(timeout=5)
    # What the host said is for its log alone.
    words = "phone can't be turned on, the log on the host says why"
    assert [(each.kind, str(each)) for each in refused] == [("unavailable", words)] * 2
    host.until_logged("phone: can't be turned on: .*/var/lib/phone.qcow2")
    assert listed(phone, "/") == ["phone (off)/", "web/"] and "etc/" in listed(phone, "/web")
    host.gateway_is()
    assert "etc/" in listed(phone, "/phone (off)")


def test_a_vm_that_was_turned_on_and_has_no_core_isnt_waited_for_without_end(
    web: VM, other: VM, connect: Connect
) -> None:
    other.shut_down()
    other.core_is("")
    phone = connect()
    with pytest.raises(Refusal, match="phone isn't up yet, or has no herdr-core that answers"):
        listed(phone, "/phone (off)")
    phone.until(lambda: listed(phone, "/") == ["web/"])


def test_a_command_that_isnt_known_is_logged_and_not_run(web: VM, host: Host, connect: Connect) -> None:
    phone = connect()
    ran = web.home / "it-ran"
    secret = {"env": {"SECRET": "hunter2"}, "input": "hunter2", "timeout": 10}
    assert refusal(phone, "machine.exec", line=f"touch '{ran}'\n", **secret) == "unknown_method"
    assert refusal(phone, "machine.exec", argv=["touch", str(ran)], cwd="/web", **secret) == "unknown_method"
    assert refusal(phone, "machine.exec", argv=["x" * 100_000]) == "unknown_method"
    assert not ran.exists()
    log = host.log.read_text()
    assert f"""an unknown command: {{"line": "touch '{ran}'\\n"}}\n""" in log
    assert f"""an unknown command: {{"argv": ["touch", "{ran}"], "cwd": "/web"}}\n""" in log
    assert "hunter2" not in log
    assert max(map(len, log.splitlines())) < 2100


def test_it_keeps_no_other_document(web: VM, connect: Connect) -> None:
    phone = connect()
    assert phone.call("doc.get", name="notes") == {"value": None, "version": 0}
    assert refusal(phone, "doc.set", name="notes", value={}, version=0) == "invalid_params"


def test_a_login_that_asks_for_anything_else_is_refused(host: Host) -> None:
    for asked in ("", "id", "sh -c id"):
        ran = subprocess.run(
            [host.program], env={"SSH_ORIGINAL_COMMAND": asked}, check=False, capture_output=True, timeout=10
        )
        assert ran.returncode == 1 and ran.stdout == b""


def test_it_ends_with_the_connection(web: VM, connect: Connect) -> None:
    web.run("shop", "build")
    assert connect().close() == 0
    time.sleep(0.5)
    left = subprocess.run(
        ["pgrep", "-f", f"ssh {web.folder.parent.parent} "], check=False, capture_output=True
    )
    assert left.stdout == b""
    assert web.terminals()["t1"]["state"] == "live"


def test_the_log_has_names_and_no_values(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "shell", command="exec sh")
    phone = connect()
    shell = phone.named("shell")
    phone.call("terminal.label", terminal=shell, labels={"note": "hunter2"})
    phone.frame(phone.attach(shell), DATA, b"hunter2")
    phone.call("terminal.put", terminal=shell, name="hunter2.png", data=photo(10))
    folder = f"/web{web.home}/shop"
    phone.call("terminal.run", cwd=folder, env={"SECRET": "hunter2"}, name="hunter2")
    log = host.log.read_text()
    assert "asks terminal.put data name terminal" in log
    assert "asks terminal.label labels terminal" in log and "asks terminal.run cwd env name" in log
    assert "hunter2" not in log
