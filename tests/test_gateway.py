"""What the program does as a Client of the Gateway: `AGENTS.md`, "As a Client of the Gateway"."""

import subprocess
import time
from collections.abc import Callable

import pytest
from host import VM, Host
from phone import Phone, Refusal

Connect = Callable[[], Phone]


def test_all_go_through_one_login(web: VM, other: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    connect().named("build")
    assert host.logins() == 1


def test_a_refused_key_isnt_tried_again_at_once(web: VM, other: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    phone = connect()
    phone.named("build")
    host.gateway_is(refuses=True)
    host.until_logged("doesn't take the key")
    phone.until(lambda: not phone.terminals)
    before = host.logins()
    time.sleep(12)
    assert before <= 2 and host.logins() == before


def test_why_ssh_doesnt_reach_the_gateway_is_logged(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    host.gateway_is(fails="ssh: connect to host localhost port 22: Connection refused")
    phone = connect()
    host.until_logged("port 22: Connection refused")
    host.gateway_is()
    phone.named("build")


def test_reports_that_end_come_again(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    phone = connect()
    build = phone.named("build")
    subprocess.run(["pkill", "-f", f"{host.folder} .* -M .* report$"], check=True)
    phone.until(lambda: build not in phone.terminals)
    assert phone.named("build") == build


def test_another_version_of_the_protocol_is_said(web: VM, host: Host, connect: Connect) -> None:
    host.gateway_is(report={"version": 2})
    phone = connect()
    host.until_logged("the Gateway speaks version 2")
    assert phone.terminals == {}


def test_a_report_with_a_problem_ends_no_vm(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    phone = connect()
    phone.named("build")
    host.gateway_is(report={"problem": "virsh says no", "vms": []})
    host.until_logged("virsh says no")
    time.sleep(1)
    assert len(phone.terminals) == 1 and "removed" not in {each["type"] for each in phone.events}
    host.gateway_is(report={"vms": []})
    phone.until(lambda: not phone.terminals)


def test_a_report_that_cant_be_read_isnt_the_end(web: VM, host: Host, connect: Connect) -> None:
    web.run("shop", "build")
    host.gateway_is(report={"vms": [{"uuid": "web", "name": "web", "state": "running"}]})
    phone = connect()
    host.until_logged("report can't be read")
    host.gateway_is()
    phone.named("build")


def test_what_a_refused_login_asked_for_isnt_logged(host: Host) -> None:
    asked = {"SSH_ORIGINAL_COMMAND": "deploy --token hunter2"}
    ran = subprocess.run([host.program], env=asked, check=False, capture_output=True, timeout=10)
    log = host.log.read_text()
    assert ran.returncode == 1 and "refused a login" in log and "hunter2" not in log


def test_the_names_that_a_phone_sends_are_logged_only_if_they_are_names(
    web: VM, host: Host, connect: Connect
) -> None:
    phone = connect()
    with pytest.raises(Refusal):
        phone.call("hunter2 hunter2")
    phone.call("doc.get", **{"name": "my hunter2", "his hunter2": 1})
    assert "hunter2" not in host.log.read_text()
