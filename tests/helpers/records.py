from sfdfont import SfdRecord
from sfdfont._parser import record
from sfdfont._reader import Reader


def parse_record(data: bytes) -> SfdRecord:
    reader = Reader(data)
    item = record(reader, reader.word())
    assert not reader.word()
    return item
