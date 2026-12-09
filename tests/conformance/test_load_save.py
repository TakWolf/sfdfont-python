from pathlib import Path

from sfdfont import SfdFont


def test_load_save(test_font_path: Path, tmp_path: Path) -> None:
    load_path = test_font_path
    save_path = tmp_path.joinpath(test_font_path.name)
    font = SfdFont.load(load_path)
    font.save(save_path)
    saved_data = save_path.read_bytes()
    saved_font = SfdFont.load(save_path)
    assert saved_font == font
    saved_font.save(save_path)
    assert save_path.read_bytes() == saved_data
