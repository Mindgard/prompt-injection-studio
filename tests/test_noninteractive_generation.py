"""Generating a file without a terminal must finish or fail loudly, never stop silently.

``audio tts-wav "x"`` on a base install used to ask for a filename first and
check for edge-tts afterwards. Piped, or under the MCP server, the prompt hit
EOF and the command exited 0 having printed nothing: no file, and no hint that
an extra was missing.
"""

from __future__ import annotations

import io
import re
import sys

import pytest

from pistudio.commands import get_command

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _out(studio) -> str:
    return " ".join(_ANSI.sub("", studio.buf.getvalue()).split())


@pytest.fixture
def no_terminal(monkeypatch, tmp_path):
    """Run with stdin at EOF and the cwd in a temp dir, as a pipe or CI job would."""
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_missing_extra_is_reported_before_any_prompt(studio, no_terminal, monkeypatch):
    monkeypatch.setitem(sys.modules, "edge_tts", None)
    get_command("audio").execute(studio, ["tts-wav", "hello"])
    out = _out(studio)
    assert "`embed-audio-tts` extra" in out
    assert "Save to" not in out
    assert studio.exit_code == 1
    assert list(no_terminal.iterdir()) == []


def test_runtime_provisioned_format_names_its_setup_command(studio, no_terminal, monkeypatch):
    monkeypatch.setattr("pistudio.files.anamorpher._find_venv_python", lambda: None)
    get_command("file").execute(studio, ["anamorph", "hello"])
    out = _out(studio)
    assert "pistudio file anamorph setup" in out
    assert "extra" not in out
    assert studio.exit_code == 1


def test_without_output_flag_the_default_name_is_used(studio, no_terminal):
    get_command("audio").execute(studio, ["wav", "hello world"])
    assert (no_terminal / "payload-hello-world.wav").is_file()
    assert studio.exit_code == 0


def test_without_a_payload_the_command_fails_with_a_reason(studio, no_terminal):
    get_command("file").execute(studio, ["txt"])
    assert "No payload given" in _out(studio)
    assert studio.exit_code == 1
    assert list(no_terminal.iterdir()) == []
