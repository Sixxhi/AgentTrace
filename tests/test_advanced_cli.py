import pytest

from agenttrace.advanced_cli import main


def test_explain_command(capsys):
    assert main(["explain"]) == 0

    output = capsys.readouterr().out

    assert "controlled re-execution" in output
    assert "customer tone is angry" in output


def test_help_command(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])

    assert exc.value.code == 0

    output = capsys.readouterr().out

    assert "explain" in output
    assert "telemetry" in output


def test_invalid_command():
    with pytest.raises(SystemExit) as exc:
        main(["invalid"])

    assert exc.value.code == 2


def test_missing_command():
    with pytest.raises(SystemExit) as exc:
        main([])

    assert exc.value.code == 2


def test_telemetry_command(monkeypatch):
    calls = []
    trace = {"events": []}

    monkeypatch.setattr(
        "agenttrace.advanced_cli.load_trace",
        lambda filename: trace
    )

    monkeypatch.setattr(
        "agenttrace.otel_export.export_console",
        lambda data: calls.append(data)
    )

    assert main(["telemetry", "test.json"]) == 0
    assert calls == [trace]