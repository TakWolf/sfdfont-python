from pathlib import Path

import pytest

from sfdfont import SfdFont


@pytest.mark.parametrize(
    'font_file_name',
    [
        'AHBugs.sfd',
        'AddExtremaTest2.sfd',
        'AddExtremumTest.sfd',
        'Ambrosia.sfd',
        'AmbrosiaBold.sfd',
        'AmbrosiaItalic.sfd',
        'BoxesAndBounds.sfd',
        'CMAPEncTest.sfd',
        'Caliban.sfd',
        'DataURI.sfd',
        'DejaVuSerif.sfd',
        'DirectionTest.sfd',
        'Hinting.sfd',
        'ItalicHand.sfd',
        'NimbusLGCUni-Regular.sfd',
        'NumberPoints.sfd',
        'OverlapBugs.sfd',
        'QuadOverlapBugs.sfd',
        'QuadraticConversionBug.sfd',
        'SplineOverlapBug1.sfd',
        'StrokeTests.sfd',
        'VKern.sfd',
    ],
)
def test_file_and_bytes_roundtrip(assets_dir: Path, font_file_name: str, tmp_path: Path) -> None:
    load_path = assets_dir.joinpath('fontforge', font_file_name)
    from_path = SfdFont.load(load_path)
    from_bytes = SfdFont.parse(load_path.read_bytes())
    assert from_bytes == from_path

    encoded = from_bytes.dump_to_bytes()
    save_path = tmp_path.joinpath(font_file_name)
    from_path.save(save_path)
    assert save_path.read_bytes() == encoded

    restored = SfdFont.load(save_path)
    assert restored == from_path
    assert restored.dump_to_bytes() == encoded
