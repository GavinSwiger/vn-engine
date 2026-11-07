"""First-game fix (2026-11-06): W322, code that reads a name nothing in the game sets
(``engine/script/undeclared.py``): the story would stop at that line."""

from engine.script.loader import LoadOptions, load_story
from tests.runtime.menu_story import write_game


def _w322(root, story):
    loaded = load_story(write_game(root, story), LoadOptions())
    assert not loaded.errors, loaded.errors
    return [(w.line, w.message) for w in loaded.warnings if w.code == "W322"]


def test_a_name_no_default_sets_warns_once_at_its_first_read(tmp_path):
    story = ('label start:\n    if met_hana:\n        "x"\n'
             '    menu:\n        "Again" if met_hana:\n            "y"\n')
    assert _w322(tmp_path, story) == [(2, (
        "this line reads met_hana, but no default, define or $ line sets it, so the story "
        "stops when the line runs. Add default met_hana = False (or a number or text) at "
        "the top level."))]


def test_a_close_spelling_is_suggested(tmp_path):
    story = 'default met_hana = False\nlabel start:\n    if met_hanna:\n        "x"\n'
    assert _w322(tmp_path, story)[0][1].endswith('Did you mean "met_hana"?')


def test_renpy_gets_its_own_words(tmp_path):
    found = _w322(tmp_path, 'label start:\n    "a"\n    $ renpy.pause(1.0)\n')
    assert found[0][0] == 3 and found[0][1].startswith("renpy belongs to another engine")


def test_names_the_game_or_python_sets_are_quiet(tmp_path):
    story = '''define hana = Character("Hana")
default coins = 0
default persistent.seen = False
label start:
    $ later = 1
    if later and coins and len("ab") and persistent.seen and dice and points:
        "a"
    $ total = sum(n for n in [1, 2])
    $ pick = (lambda k: k)(1)
    $ helper = lambda x: x
    $ helper(total)
    if items or clock or inbox:
        "b"
'''
    assert _w322(tmp_path, story) == []
