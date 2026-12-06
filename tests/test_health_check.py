import json

import health_check

SAMPLE_MEMINFO = """MemTotal:        1000 kB
MemFree:          100 kB
MemAvailable:     250 kB
Buffers:           10 kB
"""


def test_parse_meminfo_calculates_percent_used():
    assert health_check.parse_meminfo(SAMPLE_MEMINFO) == 75.0


def test_level_thresholds():
    assert health_check.level(10, 80, 90) == "OK"
    assert health_check.level(80, 80, 90) == "WARN"
    assert health_check.level(95, 80, 90) == "CRIT"


def test_overall_returns_worst_level():
    assert health_check.overall(["OK", "WARN", "OK"]) == "WARN"
    assert health_check.overall(["OK", "CRIT", "WARN"]) == "CRIT"
    assert health_check.overall(["OK", "OK"]) == "OK"


def test_disk_percent_is_between_0_and_100():
    assert 0 <= health_check.get_disk_percent("/") <= 100


def test_service_down_makes_status_critical(monkeypatch):
    monkeypatch.setattr(health_check, "service_active", lambda name: False)
    monkeypatch.setattr(health_check, "get_disk_percent", lambda path="/": 10)
    monkeypatch.setattr(health_check, "get_mem_percent", lambda: 10)
    monkeypatch.setattr(health_check, "get_load_per_core", lambda: 0.1)
    report = health_check.run_checks(["nginx"])
    assert report["services"] == {"nginx": "down"}
    assert report["status"] == "CRIT"


def test_main_prints_json_and_returns_exit_code(monkeypatch, capsys):
    monkeypatch.setattr(health_check, "service_active", lambda name: True)
    monkeypatch.setattr(health_check, "get_disk_percent", lambda path="/": 85)
    monkeypatch.setattr(health_check, "get_mem_percent", lambda: 10)
    monkeypatch.setattr(health_check, "get_load_per_core", lambda: 0.1)
    exit_code = health_check.main(["--services", "nginx"])
    report = json.loads(capsys.readouterr().out)
    assert report["status"] == "WARN"
    assert exit_code == 1
