"""What a VM that means harm can do to the others, to the phone and to the host: nothing. The VM `web` has a real
herdr-core, and `phone` one of `bad_core.py`."""

import json
import time
from collections.abc import Callable

import pytest
from bad_core import CHANNELS, FLOODS, WORDS
from host import VM, Host
from phone import DATA, Phone, Refusal

Connect = Callable[[], Phone]


def web_goes_on(web: VM, phone: Phone) -> None:
    """It is attached to, gets a new terminal into its layout, and is taken away once it is shut down."""
    web.run("shop", "shell", command="exec sh")
    channel = phone.attach(phone.named("shell"))
    began = time.monotonic()
    phone.frame(channel, DATA, b"echo sum-$((40 + 2))\r")
    phone.until(lambda: b"sum-42" in phone.output.get(channel, b""))
    assert time.monotonic() - began < 2
    phone.until(lambda: "shell" in phone.spaces().get("shop (web)", []))
    web.shut_down()
    phone.until(lambda: all(not each["cwd"].startswith("/web/") for each in phone.terminals.values()))
    phone.until(lambda: "shop (web)" not in phone.spaces())


@pytest.mark.parametrize("how", WORDS)
def test_a_vm_that_says_what_no_core_does_is_cut_off_alone(
    web: VM, other: VM, host: Host, connect: Connect, how: str
) -> None:
    other.core_goes_bad(how)
    web.run("shop", "build")
    phone = connect()
    phone.named("bad")
    host.until_logged(r"phone: \w+Error: ")
    phone.until(lambda: all(each["name"] == "build" for each in phone.terminals.values()))
    web_goes_on(web, phone)
    assert phone.memory() < 150
    assert "a bug" not in host.log.read_text()


@pytest.mark.parametrize("how", FLOODS)
def test_a_flood_from_a_vm_holds_up_nobody(web: VM, other: VM, connect: Connect, how: str) -> None:
    other.core_goes_bad(how)
    web.run("shop", "build")
    phone = connect()
    time.sleep(2)
    with phone.reading_nothing():
        time.sleep(4)
    web_goes_on(web, phone)
    assert phone.memory() < 150


def test_output_past_the_credit_ends_that_vm_alone(web: VM, other: VM, host: Host, connect: Connect) -> None:
    other.core_goes_bad("output past the credit")
    phone = connect()
    channel = phone.attach(phone.named("bad"))
    with phone.reading_nothing():
        time.sleep(4)
    phone.until(lambda: channel in phone.closed)
    host.until_logged(r"phone: \w+Error: ")
    web_goes_on(web, phone)


@pytest.mark.parametrize("how", CHANNELS)
def test_an_attach_with_a_wrong_channel_fails_alone(web: VM, other: VM, connect: Connect, how: str) -> None:
    other.core_goes_bad(how)
    phone = connect()
    with pytest.raises(Refusal, match="connection to phone was lost"):
        phone.attach(phone.named("bad"))
    web_goes_on(web, phone)


def test_a_request_that_a_vm_never_answers_is_answered(web: VM, other: VM, connect: Connect) -> None:
    other.core_goes_bad("no answer to terminal.attach")
    phone = connect()
    with pytest.raises(Refusal, match="phone doesn't answer"):
        phone.attach(phone.named("bad"))
    web_goes_on(web, phone)


@pytest.mark.parametrize(
    ("how", "why"),
    [("nothing", "connection to phone was lost"), ("no answer to machine.exec", "phone doesn't answer")],
)
def test_a_vm_that_lists_no_folder_fails_alone(
    web: VM, other: VM, connect: Connect, how: str, why: str
) -> None:
    other.core_goes_bad(how)
    phone = connect()
    phone.named("bad")
    with pytest.raises(Refusal, match=why):
        phone.call("machine.exec", argv=["ls", "-1p"], cwd="/phone/home")
    web_goes_on(web, phone)


@pytest.mark.parametrize(
    ("how", "why"),
    [("nothing", "connection to phone was lost"), ("no answer to terminal.put", "phone doesn't answer")],
)
def test_a_vm_that_says_not_where_a_photo_is_fails_alone(
    web: VM, other: VM, connect: Connect, how: str, why: str
) -> None:
    other.core_goes_bad(how)
    phone = connect()
    with pytest.raises(Refusal, match=why):
        phone.call("terminal.put", terminal=phone.named("bad"), name="a.png", data="aGkh")
    web_goes_on(web, phone)


def test_a_vm_that_reads_nothing_gets_no_photos_without_end(
    web: VM, other: VM, host: Host, connect: Connect
) -> None:
    other.core_goes_bad("it reads nothing")
    phone = connect()
    put = {"terminal": phone.named("bad"), "name": "a.png", "data": "A" * (11 << 20)}
    request = {"jsonrpc": "2.0", "id": 1000, "method": "terminal.put", "params": put}
    for _ in range(4):
        phone.frame(0, DATA, json.dumps(request).encode())
    host.until_logged("phone: ValueError: 'it reads nothing any more'")
    web_goes_on(web, phone)
    assert phone.memory() < 250


def test_a_layout_that_a_vm_never_takes_is_written_into_the_others(
    web: VM, other: VM, connect: Connect
) -> None:
    other.core_goes_bad("no answer to doc.set")
    web.run("shop", "build")
    phone = connect()
    spaces, version = phone.layout()
    assert [each["name"] for each in spaces] == ["bad (phone)", "shop (web)"]
    for each in spaces:
        each["name"] += " again"
    with pytest.raises(Refusal, match="phone doesn't answer"):
        phone.write(spaces, version)
    phone.until_spaces({"bad (phone)": ["bad"], "shop again (web)": ["build"]})
    web.shut_down()
    phone.until_spaces({"bad (phone)": ["bad"]})


def test_a_space_in_no_folder_keeps_no_layout_from_being_written(
    web: VM, other: VM, connect: Connect
) -> None:
    other.core_goes_bad("a space in no folder")
    web.run("shop", "build")
    phone = connect()
    spaces, version = phone.layout()
    [odd] = [each for each in spaces if each["name"] == "odd (phone)"]
    assert odd["folder"] == f"/phone{other.home}"
    [ours] = [each for each in spaces if each["name"] == "shop (web)"]
    ours["name"] = "ours (web)"
    phone.write(spaces, version)
    phone.until_spaces({"odd (phone)": ["note"], "bad (phone)": ["bad"], "ours (web)": ["build"]})


def test_a_core_that_ends_before_it_told_its_terminals_is_asked_again(
    web: VM, other: VM, host: Host, connect: Connect
) -> None:
    other.core_goes_bad("nothing")
    good = other.program.read_text().removeprefix("#!/bin/sh\n")
    hello = """read hello; echo '{"id":0,"result":{"framed":true}}'; exit"""
    other.core_is(f"if [ ! -e ~/came ]; then touch ~/came; {hello}; fi\n{good}")
    phone = connect()
    phone.named("bad")
    assert "a bug" not in host.log.read_text()


def test_the_kind_of_a_vms_error_is_logged_only_if_it_is_one(other: VM, host: Host, connect: Connect) -> None:
    other.core_goes_bad("nothing")
    phone = connect()
    with pytest.raises(Refusal, match="no"):
        phone.call("terminal.kill", terminal=phone.named("bad"))
    log = host.log.read_text()
    assert "refused: " in log and "hunter2" not in log


def test_its_memory_has_a_limit(web: VM, connect: Connect) -> None:
    [line] = [each for each in connect().limits().splitlines() if each.startswith("Max address space")]
    assert line.split()[3:5] == [str(1 << 30)] * 2
