"""W321: a scene that runs out with nothing leading to the scene below it (first-game fix,
2026-11-06).

Why this module exists: a scene never runs on into the next one. When its lines run out it
acts as ``return``, so a scene the story reached by ``jump`` (or a choice) ends the game
there. Authors and assistants who know other engines often write scenes one under the
other with no ``jump`` between them; the game then stops after the first scene, and the
only sign was one "nothing leads to" (W237) per later scene in Clean up.

- **Runs out**: the scene's last line can be passed. A ``jump``, ``return`` or ``ending``
  never is; an ``if`` with an ``else`` is not when every branch isn't; a ``menu`` is not
  when every choice (and every ``present:`` reaction) isn't; a ``success:``/``failure:``
  check likewise. Anything else is passed.
- **The scene below**: the next ``label`` in the same file. It must have no way in at all:
  nothing names it as a scene to go to (``Collected.targets``: ``jump``, ``call``, a choice's
  ``jump``, an item's ``use``, a route's start…), and it is not ``start`` or a scene replay.
- **Only reached by call**: a scene every way in to which is a ``call`` (and that isn't a
  start) is a visit that comes back; it is left out.
- **Reported**: once per such scene, at its last line, naming both scenes, in reading
  order; at most ``W321_MAX``.

Pure: no file access, no author code.
"""

from collections.abc import Collection, Sequence
from typing import Final

from engine.script.choicecheck import CheckRoll
from engine.script.choicepresent import PresentOption
from engine.script.diagnostics import ScriptWarning
from engine.script.labelgraph import block_links
from engine.script.menu import Menu
from engine.script.messages import format_message
from engine.script.nodes import If, Jump, Label, Node, Return, Statement
from engine.script.replay import ReplayDecl
from engine.script.routes import Ending

W321_MAX: Final = 50
START: Final = "start"


def leaves(block: Sequence[Statement]) -> bool:
    """True when running ``block`` can never pass its last line (module docstring)."""
    if not block:
        return False
    last = block[-1]
    if isinstance(last, (Jump, Return, Ending)):
        return True
    if isinstance(last, If):
        return any(b.keyword == "else" for b in last.branches) and \
            all(leaves(b.block) for b in last.branches)
    if isinstance(last, Menu):
        blocks = [choice.block for choice in last.choices]
        if last.present is not None:
            blocks += [reaction.block for reaction in last.present.reactions]
        return bool(blocks) and all(leaves(b) for b in blocks)
    if isinstance(last, (CheckRoll, PresentOption)):
        blocks = last.blocks()
        return bool(blocks) and all(leaves(b) for b in blocks)
    return False


def _last_line(label: Label) -> int:
    return label.block[-1].line if label.block else label.line


def check_story(nodes: Sequence[Node], targets: Collection[str] = ()) -> list[ScriptWarning]:
    """W321 (module docstring) for the loaded ``nodes``, in reading order; ``targets``: every
    label name the story names as a place to go (``Collected.targets``)."""
    labels = [node for node in nodes if isinstance(node, Label)]
    starts = {START} | {node.label for node in nodes if isinstance(node, ReplayDecl)}
    kinds: dict[str, set[str]] = {}
    for label in labels:
        for link in block_links(label.name, label.block):
            kinds.setdefault(link.dst, set()).add(link.kind)
    out: list[ScriptWarning] = []
    for here, below in zip(labels, labels[1:]):
        if below.file.ref != here.file.ref or below.name in kinds or below.name in starts                 or below.name in targets:
            continue
        if here.name not in starts and kinds.get(here.name) == {"call"}:
            continue
        if leaves(here.block):
            continue
        out.append(ScriptWarning(format_message("W321", (here.name, below.name)),
                                 code="W321", file=here.file.ref, line=_last_line(here)))
        if len(out) == W321_MAX:
            break
    return out


__all__ = ["W321_MAX", "check_story", "leaves"]
