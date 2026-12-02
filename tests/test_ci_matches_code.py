"""The CI workflow must import things that still exist.

The base-install job drives the payload server through a Python heredoc. It
imported ``pistudio.commands.studio.StudioCommand``, which the "cmd
restructure" commit removed -- the workflow was never updated, so the step
could only fail. ``test_docs_match_code.py`` guards prose against the code;
the workflow is a third place command names are written down, and nothing
was guarding it.
"""

import ast
import importlib
import pathlib
import re

import pytest

_WORKFLOW = pathlib.Path(__file__).resolve().parent.parent / ".github" / "workflows" / "ci.yml"

# `from pistudio.x.y import A, B` inside any heredoc in the workflow.
_IMPORT = re.compile(r"^\s*from\s+(pistudio[\w.]*)\s+import\s+([\w, ]+)$", re.M)


def _workflow_imports() -> list[tuple[str, str]]:
    """Return every (module, name) the workflow imports from pistudio."""
    text = _WORKFLOW.read_text()
    pairs = []
    for module, names in _IMPORT.findall(text):
        for name in names.split(","):
            pairs.append((module, name.strip()))
    return pairs


@pytest.mark.skipif(not _WORKFLOW.is_file(), reason="workflow absent from an sdist checkout")
class TestWorkflowImports:
    def test_the_workflow_imports_something(self):
        """Guard the guard: a regex that silently matches nothing proves nothing."""
        assert _workflow_imports(), "no pistudio imports found -- has the heredoc moved?"

    def test_every_imported_module_exists(self):
        missing = []
        for module, _ in _workflow_imports():
            try:
                importlib.import_module(module)
            except ImportError:
                missing.append(module)
        assert not missing, f"workflow imports modules that do not exist: {sorted(set(missing))}"

    def test_every_imported_name_exists(self):
        missing = []
        for module, name in _workflow_imports():
            try:
                mod = importlib.import_module(module)
            except ImportError:
                continue  # reported by the test above
            if not hasattr(mod, name):
                missing.append(f"{module}.{name}")
        assert not missing, f"workflow imports names that do not exist: {sorted(set(missing))}"

    def test_the_heredocs_are_valid_python(self):
        """A syntax error in a heredoc only shows up when the job runs."""
        text = _WORKFLOW.read_text()
        blocks = re.findall(r"<<'PY'\n(.*?)\n\s*PY$", text, re.S | re.M)
        assert blocks, "no PY heredocs found -- has the workflow changed shape?"
        for block in blocks:
            # Strip the YAML block indentation before parsing.
            lines = [ln for ln in block.splitlines() if ln.strip()]
            indent = min(len(ln) - len(ln.lstrip()) for ln in lines)
            source = "\n".join(ln[indent:] for ln in block.splitlines())
            ast.parse(source)
