"""First-game fix (2026-11-06): W321, a scene that runs out above a scene nothing leads to
(``engine/script/sceneend.py``): scenes never run on into the next one, so the story ends
there. Found by the load, so ``engine check``, ``engine lint`` and Studio's Problems list it."""

from engine.script.loader import LoadOptions, load_story
from tests.runtime.menu_story import write_game


def _w321(root, story, other=None):
    paths = write_game(root, story)
    if other is not None:
        (root / "script" / "other.vns").write_text(other, encoding="utf-8")
    loaded = load_story(paths, LoadOptions())
    assert not loaded.errors, loaded.errors
    return [(w.file, w.line, w.message) for w in loaded.warnings if w.code == "W321"]


def test_scenes_written_one_under_another_warn_at_each_last_line(tmp_path):
    story = ('label start:\n    "a"\n    jump day1\n'
             'label day1:\n    "b"\n    "c"\n'
             'label day2:\n    "d"\n'
             'label day3:\n    "e"\n')
    found = _w321(tmp_path, story)
    assert [(f, line) for f, line, _ in found] == [("script/main.vns", 6),
                                                   ("script/main.vns", 8)]
    assert found[0][2] == (
        "the story ends here: scene day1 runs out, and scenes never run on into the next "
        "one. Nothing leads to day2, the scene below it. To go on, add jump day2 as the last "
        "line of day1.")


def test_scenes_that_leave_or_lead_on_are_quiet(tmp_path):
    story = '''label start:
    menu:
        "Left":
            jump left
        "Right" if True:
            if True:
                return
            else:
                jump right
label left:
    "l"
    ending lost "Lost"
label after_ending:
    "never"
label right:
    "r"
    call helper
    jump left
label helper:
    "only called, so it comes back"
label lonely_after_helper:
    "x"
    return
'''
    assert _w321(tmp_path, story) == []


def test_a_menu_with_a_choice_that_runs_out_warns(tmp_path):
    story = ('label start:\n    menu:\n        "Go":\n            jump next_one\n'
             '        "Stay":\n            "ok"\n'
             'label orphan:\n    "o"\n'
             'label next_one:\n    "n"\n')
    assert [line for _, line, _ in _w321(tmp_path, story)] == [2]


def test_an_if_without_else_runs_out(tmp_path):
    story = ('label start:\n    if True:\n        jump done\n'
             'label orphan:\n    "o"\n'
             'label done:\n    "d"\n')
    assert [line for _, line, _ in _w321(tmp_path, story)] == [2]


def test_the_scene_below_must_be_in_the_same_file(tmp_path):
    story = 'include "other.vns"\nlabel start:\n    "a"\n'
    other = 'label elsewhere:\n    "b"\n'
    assert _w321(tmp_path, story, other) == []


def test_a_scene_replay_start_counts_as_a_way_in(tmp_path):
    story = ('lock replay memory "A memory"\n'
             'label start:\n    "a"\n'
             'label memory:\n    "m"\n')
    assert _w321(tmp_path, story) == []
