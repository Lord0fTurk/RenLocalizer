from pathlib import Path

from src.games.renpy.extract.output_formatter import format_renpy_speaker
from src.games.renpy.extract.extraction import generate_native_tlid_content


def test_v2812_speaker_formatting_rules():
    """Verify speaker formatting rules for identifiers vs string literals."""
    # Valid Ren'Py identifiers / dotted attributes (unquoted)
    assert format_renpy_speaker("e") == "e"
    assert format_renpy_speaker("m") == "m"
    assert format_renpy_speaker("charlie") == "charlie"
    assert format_renpy_speaker("Student.npc") == "Student.npc"
    assert format_renpy_speaker("charlie.happy") == "charlie.happy"

    # Non-identifier string literals (must be quoted)
    assert format_renpy_speaker("???") == '"???"'
    assert format_renpy_speaker("Old Man") == '"Old Man"'
    assert format_renpy_speaker("123") == '"123"'
    assert format_renpy_speaker("Gizemli Adam") == '"Gizemli Adam"'

    # Already quoted strings (preserved as-is)
    assert format_renpy_speaker('"???"') == '"???"'
    assert format_renpy_speaker("'Old Man'") == "'Old Man'"


def test_v2812_pipeline_tl_structure_generation_with_non_identifier_speakers():
    """Test that pipeline generate_native_tlid_content produces syntactically valid Ren'Py output for ???."""
    dialogue_entries = [
        {
            'text': 'Welcome back!',
            'character': '???',
            'file_path': 'game/script.rpy',
            'identifier': 'start_b0d2682f',
            'text_type': 'dialogue'
        },
        {
            'text': 'I am home!',
            'character': 'e',
            'file_path': 'game/script.rpy',
            'identifier': 'start_12345678',
            'text_type': 'dialogue'
        }
    ]

    rpy_output = generate_native_tlid_content(
        entries=dialogue_entries,
        game_dir=Path("/game"),
        target_language="turkish",
        source_language="english",
        engine=None,
        translation_manager=None,
        config=None
    )

    # Must contain valid quoted speaker "???" "" instead of invalid ??? ""
    assert '    # "???" "Welcome back!"' in rpy_output
    assert '    "???" ""' in rpy_output

    # Valid identifier e should stay unquoted e ""
    assert '    # e "I am home!"' in rpy_output
    assert '    e ""' in rpy_output
