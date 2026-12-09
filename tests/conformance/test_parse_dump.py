from pathlib import Path

from sfdfont import SfdFont


def test_parse_dump(test_font_path: Path) -> None:
    data = test_font_path.read_bytes()
    font = SfdFont.parse(data)
    dumped_data = font.dump_to_bytes()
    dumped_font = SfdFont.parse(dumped_data)
    assert dumped_font == font
    assert dumped_font.dump_to_bytes() == dumped_data
