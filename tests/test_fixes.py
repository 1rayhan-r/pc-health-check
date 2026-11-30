import os
import platform
import subprocess
import time
from unittest.mock import Mock

import pytest

from pc_health_check import demo_data, fixes, windows
from pc_health_check.checks import startup
from pc_health_check.checks.base import Context
from pc_health_check.insights import health_score
from pc_health_check.runner import run_all


@pytest.fixture
def demo(monkeypatch):
    for name in ("run_powershell", "user_startup", "approved", "set_approved", "disabled_startup"):
        monkeypatch.setattr(windows, name, Mock(side_effect=AssertionError("live call in demo")))
    monkeypatch.setattr(fixes.subprocess, "run", Mock(side_effect=AssertionError("live call")))
    data = demo_data.snapshot("typical")
    return data, fixes.DemoMachine(data)


def test_demo_offers_three_fixes(demo):
    _, machine = demo
    offered = {fix.id: fix for fix in fixes.available(machine)}
    assert list(offered) == ["temp-files", "startup-apps", "power-plan"]
    assert "Windows Security" not in offered["startup-apps"].items
    assert "Realtek HD Audio" not in offered["startup-apps"].items
    assert "Discord" in offered["startup-apps"].items


def test_demo_fixes_raise_score_and_undo_restores_it(demo):
    data, machine = demo
    log = {}
    before = health_score(run_all(True, data=data))
    fixes.apply(machine, "startup-apps", log)
    fixes.apply(machine, "temp-files", log)
    assert health_score(run_all(True, data=data)) > before
    assert data["disk"][0] == ("C:", 256, 53.0)
    fixes.undo(machine, "startup-apps", log)
    assert machine.startup_apps() == [item["Name"] for item in demo_data.typical()["startup"]]
    assert "startup-apps" not in log


def test_power_plan_switch_and_undo(demo):
    data, machine = demo
    log = {}
    fixes.apply(machine, "power-plan", log)
    assert data["power_plan"] == fixes.BALANCED
    fixes.undo(machine, "power-plan", log)
    assert data["power_plan"] == fixes.POWER_SAVER


def test_unknown_fix_and_empty_undo_refuse(demo):
    _, machine = demo
    with pytest.raises(ValueError):
        fixes.apply(machine, "format-disk", {})
    with pytest.raises(ValueError):
        fixes.undo(machine, "power-plan", {})


def test_demo_restore_point_changes_nothing(demo):
    _, machine = demo
    assert "Nothing on this PC changed" in machine.restore_point()


@pytest.fixture
def live(monkeypatch, tmp_path):
    temp = tmp_path / "Temp"
    temp.mkdir()
    monkeypatch.setattr(fixes.tempfile, "gettempdir", lambda: str(temp))
    return temp, fixes.WindowsMachine()


def old(path, size=10):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    stamp = time.time() - fixes.TEMP_AGE - 60
    os.utime(path, (stamp, stamp))
    return path


def test_temp_cleanup_deletes_only_old_files_inside_temp(live, tmp_path):
    temp, machine = live
    stale = old(temp / "cache" / "a.tmp", 100)
    fresh = temp / "b.tmp"
    fresh.write_bytes(b"new")
    outside = old(tmp_path / "homework.docx")
    assert [path for path, _ in machine.temp_files()] == [str(stale)]
    assert machine.delete([str(stale), str(fresh.parent / ".." / "homework.docx")]) == 100
    assert not stale.exists() and fresh.exists() and outside.exists()


@pytest.mark.skipif(platform.system() == "Windows", reason="symlinks need admin on Windows")
def test_temp_cleanup_skips_symlinks(live, tmp_path):
    temp, machine = live
    target = old(tmp_path / "photos.zip")
    (temp / "link.tmp").symlink_to(target)
    assert machine.temp_files() == []
    assert machine.delete([str(temp / "link.tmp")]) == 0
    assert target.exists()


def test_startup_disable_saves_previous_values_for_undo(live, monkeypatch):
    _, machine = live
    registry = {("Run", "Discord"): bytes.fromhex("02" + "00" * 11)}
    entries = [("Run", "Discord"), ("StartupFolder", "Zoom.lnk"), ("Run", "SecurityHealth")]
    monkeypatch.setattr(windows, "user_startup", lambda: entries)
    monkeypatch.setattr(windows, "approved", lambda key, name: registry.get((key, name)))
    monkeypatch.setattr(
        windows, "set_approved", lambda key, name, value: registry.update({(key, name): value})
    )
    saved = machine.disable_startup(["Discord", "Zoom.lnk"])
    assert registry[("Run", "Discord")] == fixes.DISABLED
    assert registry[("StartupFolder", "Zoom.lnk")] == fixes.DISABLED
    assert ("Run", "SecurityHealth") not in registry
    machine.restore_startup(saved)
    assert registry[("Run", "Discord")] == bytes.fromhex("02" + "00" * 11)
    assert registry[("StartupFolder", "Zoom.lnk")] is None


def test_power_plan_reads_active_guid(live, monkeypatch):
    _, machine = live
    output = f"Power Scheme GUID: {fixes.POWER_SAVER.upper()}  (Power saver)\n"
    run = Mock(return_value=subprocess.CompletedProcess([], 0, output, ""))
    monkeypatch.setattr(fixes.subprocess, "run", run)
    assert machine.power_plan() == fixes.POWER_SAVER
    machine.set_power_plan(fixes.BALANCED)
    assert run.call_args.args[0] == ["powercfg", "/setactive", fixes.BALANCED]


def test_powercfg_failure_is_reported(monkeypatch):
    monkeypatch.setattr(fixes.subprocess, "run", Mock(side_effect=FileNotFoundError("powercfg")))
    with pytest.raises(windows.WindowsQueryError):
        fixes.powercfg("/list")


def test_live_startup_check_ignores_disabled_items(monkeypatch):
    rows = [{"Name": "Discord"}, {"Name": "Zoom"}, {"Name": "OneDrive"}]
    monkeypatch.setattr(windows, "query_json", lambda *_: rows)
    monkeypatch.setattr(windows, "disabled_startup", lambda: {"discord", "zoom.lnk", "zoom"})
    result = startup.run(Context(False, demo_data.GENERATED_AT))
    assert result.details == ["OneDrive"]


@pytest.mark.skipif(platform.system() != "Windows", reason="real registry round trip")
def test_registry_round_trip():
    name = "PCHealthCheckTest"
    windows.set_approved("Run", name, fixes.DISABLED)
    try:
        assert windows.approved("Run", name) == fixes.DISABLED
        assert name.lower() in windows.disabled_startup()
    finally:
        windows.set_approved("Run", name, None)
    assert windows.approved("Run", name) is None
