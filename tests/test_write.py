import io

import pytest

from sfdfont import (
    SfdBitmapGlyph,
    SfdBitmapStrike,
    SfdContour,
    SfdFont,
    SfdGlyph,
    SfdLayer,
    SfdLayerInfo,
    SfdPoint,
    SfdRecord,
    SfdReference,
    SfdValidationError,
)


def make_font():
    font = SfdFont()
    font.metadata.font_name = 'Test'
    font.metadata.comments = '中文😀 + = " \\ ~\nnext'
    font.glyphs = [
        SfdGlyph(
            'A',
            5,
            65,
            65,
            600,
            layers=[
                SfdLayer(
                    1,
                    [
                        SfdContour(
                            [
                                SfdPoint(0, 0),
                                SfdPoint(10.125, 20, 'l'),
                                SfdPoint(0, 0, 'l'),
                            ]
                        )
                    ],
                )
            ],
        ),
        SfdGlyph('A.alt', 8, -1, -1, 600, layers=[SfdLayer(1, references=[SfdReference(5, 65)])]),
    ]
    font.bitmap_strikes = [
        SfdBitmapStrike(
            12,
            10,
            2,
            glyphs=[
                SfdBitmapGlyph(5, 65, 6, 0, 8, -1, 0, b'\x80\0\x40\0'),
            ],
        )
    ]
    return font


def test_construct_edit_and_write(tmp_path):
    font = make_font()
    font.glyphs[0].width = 700
    font.metadata.comments = 'edited😀'
    path = tmp_path.joinpath('test.sfd')
    font.save(path)
    assert b'Width: 700\n' in path.read_bytes()
    output = io.BytesIO()
    font.dump(output)
    assert not output.closed
    assert output.getvalue() == path.read_bytes()


def test_opaque_records_preserved_and_edits_rejected(assets_dir):
    font = SfdFont.load(assets_dir.joinpath('fontforge', 'BoxesAndBounds.sfd'))
    assert font.metadata.records
    font.glyphs[0].width += 1
    font.glyphs[0].layers[0].contours[0].points[0].x += 1
    with pytest.raises(SfdValidationError, match='uninterpreted'):
        font.dump_to_bytes()
    font.metadata.records.clear()
    for glyph in font.glyphs:
        glyph.records.clear()
        for layer in glyph.layers:
            layer.records.clear()
    assert b'Width: 379\n' in font.dump_to_bytes()


@pytest.mark.parametrize(
    'operation',
    [
        pytest.param(lambda f: setattr(f.glyphs[1], 'glyph_id', 5), id='duplicate-glyph-id'),
        pytest.param(lambda f: setattr(f.glyphs[1], 'encoding', 65), id='duplicate-encoding'),
        pytest.param(lambda f: setattr(f.glyphs[0], 'unicode', 0xD800), id='surrogate-unicode'),
        pytest.param(lambda f: setattr(f.glyphs[0], 'width', 32768), id='width-overflow'),
        pytest.param(lambda f: setattr(f.glyphs[1].layers[0].references[0], 'target', 100), id='dangling-reference'),
        pytest.param(lambda f: f.glyphs[0].layers[0].references.append(SfdReference(8)), id='cyclic-reference'),
        pytest.param(lambda f: setattr(f.bitmap_strikes[0].glyphs[0], 'data', b''), id='bitmap-length'),
        pytest.param(lambda f: setattr(f.metadata, 'font_name', 'bad\nname'), id='multiline-font-name'),
        pytest.param(lambda f: setattr(f.layer_infos[1], 'index', True), id='boolean-layer-index'),
        pytest.param(lambda f: setattr(f.layer_infos[1], 'index', 1.0), id='float-layer-index'),
        pytest.param(lambda f: setattr(f.layer_infos[1], 'quadratic', 2), id='invalid-curve-order'),
        pytest.param(lambda f: setattr(f.layer_infos[1], 'background', 2), id='invalid-background-flag'),
        pytest.param(lambda f: setattr(f.glyphs[0].layers[0], 'index', 1.0), id='float-glyph-layer-index'),
        pytest.param(lambda f: setattr(f, 'multilayer', 2), id='invalid-multilayer-flag'),
        pytest.param(lambda f: setattr(f, 'grid_quadratic', 2), id='invalid-grid-order'),
        pytest.param(lambda f: f.metadata.records.append(SfdRecord('EndSplineFont', b'')), id='structural-raw-record'),
    ],
)
def test_invalid_model_is_rejected_before_truncating_file(tmp_path, operation):
    font = make_font()
    operation(font)
    path = tmp_path.joinpath('keep.sfd')
    path.write_bytes(b'keep')
    with pytest.raises(SfdValidationError):
        font.save(path)
    assert path.read_bytes() == b'keep'


@pytest.mark.parametrize('field', ['font_name', 'full_name', 'family_name', 'weight', 'version', 'encoding'])
@pytest.mark.parametrize(
    'value', ['Name\\', 'Name\\\\', ' Name', 'Name ', '\tName', 'Name\t', 'Name\n', 'Name\r', 'Name\0']
)
def test_plain_metadata_rejects_lossy_text_before_writing(tmp_path, field, value):
    font = SfdFont()
    setattr(font.metadata, field, value)
    with pytest.raises(SfdValidationError, match='plain text'):
        font.validate()
    stream = io.BytesIO(b'keep')
    with pytest.raises(SfdValidationError, match='plain text'):
        font.dump(stream)
    assert stream.getvalue() == b'keep'
    path = tmp_path.joinpath('keep.sfd')
    path.write_bytes(b'keep')
    with pytest.raises(SfdValidationError, match='plain text'):
        font.save(path)
    assert path.read_bytes() == b'keep'


def test_plain_metadata_preserves_internal_spaces_backslashes_and_unicode():
    font = SfdFont()
    font.metadata.font_name = 'TestFont'
    font.metadata.full_name = 'Test 中文 \\Name'
    font.metadata.family_name = 'Test Family'
    font.metadata.weight = 'Semi Bold'
    font.metadata.version = '1.000 beta'
    font.metadata.copyright = 'Copyright \\holder\nnotice\\'
    assert SfdFont.parse(font.dump_to_bytes()) == font


@pytest.mark.parametrize('scope', ['definition', 'glyph'])
@pytest.mark.parametrize('index', [True, False, 1.0, None, '1', -1, 0x80000000])
def test_layer_indices_require_nonnegative_integers(scope, index):
    font = SfdFont(glyphs=[SfdGlyph('A', 0, layers=[SfdLayer(1)])])
    layer = font.layer_infos[1] if scope == 'definition' else font.glyphs[0].layers[0]
    layer.index = index
    with pytest.raises(SfdValidationError, match='layer ID'):
        font.validate()


@pytest.mark.parametrize(
    ('scope', 'field'),
    [('definition', 'quadratic'), ('definition', 'background'), ('font', 'multilayer'), ('font', 'grid_quadratic')],
)
@pytest.mark.parametrize('value', [0, 1, 2, -1, None, '1'])
def test_layer_flags_require_booleans(scope, field, value):
    font = SfdFont()
    target = font.layer_infos[1] if scope == 'definition' else font
    setattr(target, field, value)
    with pytest.raises(SfdValidationError, match='flag'):
        font.validate()


@pytest.mark.parametrize('version', ['1.0', '2.0', '3.0', '3.1', '3.2'])
def test_valid_layer_indices_and_flags_roundtrip(version):
    font = SfdFont(version=version)
    for info in font.layer_infos:
        info.quadratic = True
    if version not in ('1.0', '2.0'):
        font.layer_infos.append(SfdLayerInfo(2, quadratic=True, name='Auxiliary', background=True))
    font.glyphs = [SfdGlyph('A', 0, layers=[SfdLayer(info.index) for info in font.layer_infos])]
    font.grid_quadratic = True
    font.guidelines = [SfdContour([SfdPoint(10, 20)])]
    assert SfdFont.parse(font.dump_to_bytes()) == font


def test_short_writing_stream():
    class ShortWriter(io.BytesIO):
        def write(self, data):
            return super().write(data[:7])

    font = make_font()
    output = ShortWriter()
    font.dump(output)
    assert output.getvalue() == font.dump_to_bytes()


def test_long_reference_chain_does_not_use_python_recursion():
    font = SfdFont()
    font.glyphs = [SfdGlyph(str(i), i, layers=[SfdLayer(1, references=[SfdReference(i + 1)])]) for i in range(1500)]
    font.glyphs.append(SfdGlyph('end', 1500))
    font.validate()


def test_old_core_output():
    font = make_font()
    font.version = '1.0'
    data = font.dump_to_bytes()
    assert data.startswith(b'SplineFontDB: 1.0\n')
    assert b'Order2: 0\n' in data


@pytest.mark.parametrize('scope', ['font', 'glyph', 'layer'])
@pytest.mark.parametrize(
    ('keyword', 'value'),
    [
        ('Refer:', b'999 -1 N 1 0 0 1 0 0 0'),
        ('Ref:', b'65 -1 N 1 0 0 1 0 0 0'),
        ('AltUni:', b'66'),
        ('AltUni2:', b'000042.ffffffff.0'),
        ('Comments:', b'hello'),
        ('Width:', b'700'),
        ('GridOrder2:', b'1'),
        ('StartChar:', b'A'),
    ],
)
def test_structural_raw_records_are_rejected_before_saving(tmp_path, scope, keyword, value):
    font = SfdFont(glyphs=[SfdGlyph('A', 0, layers=[SfdLayer(1)])])
    items = {
        'font': font.metadata.records,
        'glyph': font.glyphs[0].records,
        'layer': font.glyphs[0].layers[0].records,
    }[scope]
    items.append(SfdRecord(keyword, value))
    with pytest.raises(SfdValidationError, match='structural'):
        font.validate()
    path = tmp_path.joinpath('keep.sfd')
    path.write_bytes(b'keep')
    with pytest.raises(SfdValidationError, match='structural'):
        font.save(path)
    assert path.read_bytes() == b'keep'


def test_unknown_raw_records_still_roundtrip_in_all_scopes():
    font = SfdFont(glyphs=[SfdGlyph('A', 0, layers=[SfdLayer(1)])])
    for items in (font.metadata.records, font.glyphs[0].records, font.glyphs[0].layers[0].records):
        items.append(SfdRecord('Unknown:', b'preserved'))
    assert SfdFont.parse(font.dump_to_bytes()) == font
