import pytest

from sfdfont import SfdValidationError


def test_font_copies_isolate_nested_mutations(font_copy):
    first = font_copy('BoxesAndBounds.sfd')
    second = font_copy('BoxesAndBounds.sfd')
    original = second.dump_to_bytes()
    first.metadata.font_name = 'EditedFont'
    first.metadata.records[0].value += b' edited'
    first.layer_infos[1].name = 'EditedLayer'
    first.glyphs[0].width += 1
    first.glyphs[0].layers[0].contours[0].points[0].x += 1
    assert second.dump_to_bytes() == original
    assert font_copy('BoxesAndBounds.sfd').dump_to_bytes() == original


def test_font_copies_preserve_opaque_edit_protection(font_copy):
    font = font_copy('BoxesAndBounds.sfd')
    font.glyphs[0].layers[0].contours[0].points[0].x += 1
    with pytest.raises(SfdValidationError, match='uninterpreted'):
        font.dump_to_bytes()
