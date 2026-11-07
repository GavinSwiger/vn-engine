"""W322: code that reads a name nothing in the game ever sets (first-game fix, 2026-11-06).

Why this module exists: ``if met_hana:`` with no ``default met_hana = False`` stops the
story when the line runs ("there is no variable named …"), and so does ``$ renpy.pause()``
written from another engine's habits, yet the check said nothing (W42 covers only
``{var}`` in text).

- **Where**: every compiled piece (``bindings.iter_pieces(values=True)``: ``$`` lines,
  conditions, ``points`` amounts, minigame arguments, achievement conditions, and define and
  default values), through ``bindings.parse`` (nothing runs).
- **Set somewhere**: a ``define``, ``default`` or ``default persistent.`` name (the last is
  W320's), an engine name, a soft view (``items``, ``clock``, ``inbox``), a Python
  built-in, and every name any piece binds anywhere: ``$ x = …``, ``for``, ``def``,
  ``class``, ``lambda`` and function parameters, comprehension targets, ``except … as``,
  ``with … as``, ``global``. A name set by some ``$`` line is never reported, even when that
  line may run later (the read may come after it).
- **Not here**: the values of ``define`` and ``default`` lines, which the load runs and
  reports itself (E85b); what they bind still counts.
- **Reported**: each other name once, at its first read in reading order, with a close
  spelling when one exists; ``renpy`` gets its own words. At most ``W322_MAX`` names.

Pure: no file access, no author code.
"""

import ast
import builtins
import difflib
from collections.abc import Mapping, Sequence
from typing import Final

from engine.script import bindings
from engine.script.diagnostics import ScriptWarning
from engine.script.messages import format_message
from engine.script.nodes import Node, PersistentDefault
from engine.script.words import ENGINE_NAMES

W322_MAX: Final = 50
SOFT_VIEWS: Final = frozenset({"items", "clock", "inbox"})
_BUILTINS: Final = frozenset(dir(builtins))


def _binds(tree: ast.AST) -> set[str]:
    """Every name ``tree`` binds, in any scope."""
    out: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            out.add(node.id)
        elif isinstance(node, ast.arg):
            out.add(node.arg)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            out.add(node.name)
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            out.update(node.names)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            out.add(node.name)
        elif isinstance(node, ast.MatchMapping) and node.rest:
            out.add(node.rest)
    return out


def check_story(nodes: Sequence[Node], defines: Mapping[str, object],
                defaults: Mapping[str, object]) -> list[ScriptWarning]:
    """W322 (module docstring) for the loaded ``nodes``; ``defines`` and ``defaults`` are the
    plain names declared (``Collected.define_defs``, ``default_defs``)."""
    known = set(defines) | set(defaults) | ENGINE_NAMES | SOFT_VIEWS | _BUILTINS
    known |= {node.name for node in nodes if isinstance(node, PersistentDefault)}
    reads: list[tuple[str, int, str]] = []
    for piece in bindings.iter_pieces(nodes, values=True):
        tree = bindings.parse(piece.py)
        if tree is None:
            continue
        known |= _binds(tree)
        if piece.kind == bindings.KIND_VALUE:       # a define's or default's value: E85b
            continue
        hits = sorted((node.lineno, node.col_offset, node.id) for node in ast.walk(tree)
                      if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load))
        reads += [(piece.file.ref, piece.py.line + row - 1, name) for row, _col, name in hits]
    out: list[ScriptWarning] = []
    seen: set[str] = set()
    pool = sorted(set(defines) | set(defaults))
    for ref, line, name in reads:
        if name in known or name in seen:
            continue
        seen.add(name)
        close = difflib.get_close_matches(name, pool, n=1, cutoff=0.8)
        out.append(ScriptWarning(format_message("W322", (name, close[0] if close else None)),
                                 code="W322", file=ref, line=line))
        if len(out) == W322_MAX:
            break
    return out


__all__ = ["SOFT_VIEWS", "W322_MAX", "check_story"]
