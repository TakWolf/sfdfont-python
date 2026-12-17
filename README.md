# SfdFont - Python

[![Python](https://img.shields.io/badge/python-3.11-brightgreen?style=flat-square)](https://www.python.org)
[![PyPI](https://img.shields.io/pypi/v/sfdfont?style=flat-square)](https://pypi.org/project/sfdfont/)

A library for [FontForge Spline Font Database (SFD)](https://fontforge.org/docs/techref/sfdformat.html) files.

## Installation

```shell
pip install sfdfont
```

## Tutorial

### Load, query and edit

Replace `input.sfd` with the path to your font. Loaded fonts retain uninterpreted
data, which can restrict changes to outlines and glyph identities; text and glyph
advances can be edited. See [editing limits](#editing-limits) for the full policy.

```python
from sfdfont import SfdFont

font = SfdFont.load('input.sfd')
for glyph in font.iter_glyphs():
    print(glyph.name, glyph.unicode, glyph.width)

for glyph in font.find_glyphs_by_unicode(ord('A')):
    glyph.width += 20
font.metadata.full_name = 'Example Regular'
font.save('output.sfd')
```

`find_glyphs_by_unicode()` and `find_glyphs_by_name()` return lists of the font's
actual glyph objects; editing them updates the font. An absent value returns an
empty list. Unicode queries also include alternate mappings without a variation
selector. `iter_glyphs()` and these queries include CID subfonts in stored order.

`find_glyph_by_encoding()` returns one glyph or `None`, including `DupEnc` aliases.
An encoding slot is distinct from a Unicode code point; CID encoding queries
return the first matching subfont.

See [examples/load_save.py](examples/load_save.py) for a repository example using
an original FontForge test font.

### Read and write bytes or streams

```python
from io import BytesIO
from pathlib import Path

from sfdfont import SfdFont

font = SfdFont.parse(Path('input.sfd').read_bytes())
encoded = font.dump_to_bytes()

output = BytesIO()
font.dump(output)
assert output.getvalue() == encoded
```

`parse()` also accepts a binary input stream; `dump()` writes to a binary output
stream. Neither method closes a caller-supplied stream. `parse_text()` accepts a
Python string and encodes it as UTF-8 before parsing. Read existing files as bytes
so the parser can decode their original UTF-8 or legacy text.

### Create outlines

```python
from sfdfont import SfdContour, SfdFont, SfdGlyph, SfdLayer, SfdPoint

contour = SfdContour(
    [
        SfdPoint(0, 0),
        SfdPoint(300, 700, 'l'),
        SfdPoint(600, 0, 'l'),
        SfdPoint(0, 0, 'l'),
    ]
)
font = SfdFont(
    glyphs=[
        SfdGlyph(
            name='A',
            glyph_id=0,
            encoding=65,
            unicode=65,
            width=600,
            layers=[SfdLayer(index=1, contours=[contour])],
        ),
    ]
)
font.metadata.font_name = 'OutlineExample'
font.metadata.family_name = 'OutlineExample'
font.metadata.full_name = 'OutlineExample Regular'
font.save('outlines.sfd')
```

Layer 1 is the default foreground layer; layer 0 is the background layer. Newly
constructed glyphs default to the `W` flag (explicit width), so FontForge retains
blank glyphs such as spaces. See [examples/create_outlines.py](examples/create_outlines.py).

### Edit record models

Additional font, glyph and layer fields are stored as `SfdRecord` objects. The
following rules distinguish direct edits from decoded values:

| Access | Apply changes |
| --- | --- |
| Font attributes, `font.metadata` attributes and queried glyph objects | Assign attributes directly. |
| `Model.from_record(record)` | Replace the original record with `model.to_record()`. |
| `metadata.find_metric()`, `metadata.find_text()` and `font.find_lookup()` | Pass the edited value to `set_metric()`, `set_text()` or `set_lookup()`. |

The `find_*()` helpers in the last row return independent values or `None`.
`set_*()` replaces the corresponding definition or appends it if missing;
metadata helpers reject ambiguous duplicate records.

This example requires a glyph named `A` with an `AnchorPoint:` in its glyph
records. It reads the record, edits its decoded value, writes it back and saves:

```python
from sfdfont import SfdAnchor, SfdFont

font = SfdFont.load('input.sfd')
glyphs = font.find_glyphs_by_name('A')
if not glyphs:
    raise ValueError('The font has no glyph named A')
glyph = glyphs[0]

for index, record in enumerate(glyph.records):
    if record.keyword == 'AnchorPoint:':
        anchor = SfdAnchor.from_record(record)
        anchor.y += 20
        glyph.records[index] = anchor.to_record()
        break
else:
    raise ValueError('The glyph has no anchor in its glyph records')

font.save('anchors.sfd')
```

For a record stored in a layer, replace the entry in that layer's `records` list.
Replace existing fields rather than appending duplicates. Referenced glyphs,
lookup subtables and anchor classes must exist in the font. See
[examples/edit_anchors.py](examples/edit_anchors.py) for a complete edit using DejaVuSerif.

### Edit font information

Core fields such as `font_name`, `family_name`, `full_name`, `weight`, `version`
and `encoding` are attributes of `font.metadata`. Additional numeric metrics and
plain text records use the helpers described above:

```python
from sfdfont import SfdFont, SfdFontMetric, SfdFontText

font = SfdFont.load('input.sfd')
font.metadata.set_metric(SfdFontMetric('TTFWeight:', 500))
font.metadata.set_text(SfdFontText('DefaultBaseFilename:', 'Example-Regular'))
font.save('metadata.sfd')
```

`SfdFontText` supports `FONDName:`, `DefaultBaseFilename:` and `XUID:`. Core plain
text attributes and these records reject CR/LF, NUL, leading/trailing spaces or
tabs, and trailing backslashes that would alter SFD line interpretation.
`copyright` uses escaped text and supports line breaks and trailing backslashes;
`comments` and `font_log` use SFD UTF-7 strings. See the
[font information models](docs/advanced-usage.md#edit-font-information) and
[plain text models](docs/advanced-usage.md#edit-plain-font-metadata) for field details.

### Configure read limits

`load()`, `parse()` and `parse_text()` accept an optional `limits` argument:

```python
from sfdfont import SfdFont, SfdReadLimits

limits = SfdReadLimits(max_bytes=128 * 1024 * 1024)
font = SfdFont.load('input.sfd', limits=limits)
```

Default budgets are 64 MiB of input, 100,000 glyphs, 2,000,000 points, 1,000,000
hint entries and 64 MiB of cumulative decoded binary payloads. Glyph, point and
hint limits apply across a whole MM/CID document, including history. `max_hints`
counts stem/diagonal entries, activation intervals, counter masks and
minimum-distance entries. Exceeding a budget raises `SfdLimitError`, a subclass
of `SfdParseError`.

## Advanced features

[Advanced usage](docs/advanced-usage.md) describes field semantics, legacy forms
and editing restrictions. The examples below use repository assets and should
be run from a source checkout; see [Development](#development).

### Font information and metadata

| Topic | Models and details | Example |
| --- | --- | --- |
| Gasp, optical size, numeric metrics, PANOSE and OS/2 masks/vendor | [Font information](docs/advanced-usage.md#edit-font-information) | [create_font_info.py](examples/create_font_info.py) |
| Timestamps, identifiers and raw sfnt revision | [Header fields](docs/advanced-usage.md#edit-font-information) | [create_font_header.py](examples/create_font_header.py) |
| FOND name, default filename and XUID | [Plain text](docs/advanced-usage.md#edit-plain-font-metadata) | [create_font_text.py](examples/create_font_text.py) |
| WOFF XML text and version components | [WOFF metadata](docs/advanced-usage.md#edit-woff-metadata) | [create_woff_metadata.py](examples/create_woff_metadata.py) |
| Legacy style and language names | [Style mapping names](docs/advanced-usage.md#retain-legacy-style-mapping-names) | [create_legacy_names.py](examples/create_legacy_names.py) |
| TeX font parameters and glyph metrics | [TeX data](docs/advanced-usage.md#edit-tex-data) | [create_tex.py](examples/create_tex.py) |

### Layout and naming

| Topic | Models and details | Example |
| --- | --- | --- |
| Lookups, contexts, kerning classes and AAT state machines | [Layout](docs/advanced-usage.md#edit-layout) | [edit_layout.py](examples/edit_layout.py) |
| Mark attachment classes and filtering sets | [Mark groups](docs/advanced-usage.md#mark-attachment-classes-and-filtering-sets) | [create_mark_filter.py](examples/create_mark_filter.py) |
| Positioning, substitutions, pair kerning, carets and anchors | [Glyph layout](docs/advanced-usage.md#edit-glyph-positioning-and-anchors) | [edit_anchors.py](examples/edit_anchors.py) |
| Legacy SFD 1.0 bindings and ScriptLang tables | [Legacy layout](docs/advanced-usage.md#edit-legacy-sfd-10-layout) | [edit_legacy_layout.py](examples/edit_legacy_layout.py) |
| BASE baselines and language/feature extents | [Baselines](docs/advanced-usage.md#edit-baselines) | [create_baselines.py](examples/create_baselines.py) |
| JSTF priorities, extenders and lookup actions | [Justification](docs/advanced-usage.md#edit-justification) | [create_justification.py](examples/create_justification.py) |
| Macintosh feature and setting names | [Mac feature names](docs/advanced-usage.md#edit-mac-feature-names) | [create_mac_features.py](examples/create_mac_features.py) |
| OpenType feature labels and extended character variants | [Feature names](docs/advanced-usage.md#edit-opentype-feature-names) | [create_feature_names.py](examples/create_feature_names.py) |

### Other editable records

| Topic | Models and details | Example |
| --- | --- | --- |
| Historical encoding remaps | [Encoding ranges](docs/advanced-usage.md#historical-encoding-remaps) | [create_encoding_remap.py](examples/create_encoding_remap.py) |
| Raw UFO glyph groups and kerning | [Groups](docs/advanced-usage.md#retain-ufo-groups-and-raw-kerning) | [create_groups.py](examples/create_groups.py) |
| MATH constants, variants, assemblies and corner kerning | [MATH data](docs/advanced-usage.md#edit-math-data) | [edit_math.py](examples/edit_math.py) |
| PostScript stems, diagonal hints, counter masks and minimum distances | [Hints](docs/advanced-usage.md#edit-postscript-hints) | [edit_hints.py](examples/edit_hints.py) |
| Private dictionary values and ShortTable words/names | [Private and ShortTable](docs/advanced-usage.md#edit-private-dictionaries-and-shorttable-words) | [edit_private.py](examples/edit_private.py) |

## Supported formats and boundaries

SFD versions 1.0, 2.0, 3.0, 3.1 and 3.2 are supported, including the editable
records listed above and these structures:

- Outlines with layer definitions, `m`/`l`/`c` operations, controls, flags, names,
  clipping paths, hint masks and TrueType point indices. Layer settings determine
  curve order. Closing endpoints are retained. Point/counter masks are limited
  to 96 bits. Spiro points are retained without regenerating curves.
- Glyph encodings, alternate Unicode/variation mappings, encoding aliases,
  vector references, guidelines and state flags. Loaded flags, including their
  absence, are preserved.
- Bitmap strikes with 1/2/4/8-bit depths, properties and references. Grayscale
  uses one byte per sample; monochrome rows use packed bits.
- Type 3 fonts through `font.multilayer`, glyph `layer_count` and `layer.paint`,
  including fill/stroke settings, gradients and glyph-pattern brushes.
- Multiple Master families through `font.multiple_master`: axes, positions,
  weights, axis maps, named instances and master fonts. The root is the default
  font; `multiple_master.instances` contains the masters.
- CID containers through `font.cid` and `font.subfonts`. Layout definitions belong
  in the container; outline references are checked within each subfont.
- SFD 3.1/3.2 undo/redo history in the corresponding layer's `records`, with
  operation boundaries and nested data checked against read limits.
- Binary images, TrueType tables/instructions, old Type 1 charstrings/subroutines,
  terminated text blocks and ordinary additional records. Payloads, pickled data
  and MM PostScript subroutines are retained without execution or unpickling.

Versions 0/4, sfdir directories, asfd recovery files and the optional Hanyang
`BeginCompositionRules` extension are unsupported. The library does not render,
shape, generate TTF/OTF/WOFF files, execute undo operations or interpolate MM fonts.
Accepting a version header does not imply every extension is supported.

### Editing limits

Writing preserves model semantics and normalizes whitespace and numeric spelling;
it does not promise byte-for-byte reproduction. `save()` validates and serializes
before opening the destination; `dump()` does so before writing to the stream.
You can also call `font.validate()` to check a model without writing it.

For loaded fonts with retained uninterpreted dependencies, supported edits include
metadata text, glyph advances/flags, bitmap pixels, guidelines, paint, Private
values, ShortTable words/names and validated layout, MATH, hint, baseline,
justification and Mac feature name parameters. Each model's additional restrictions
are described in [Advanced usage](docs/advanced-usage.md).

Glyph identities, outlines, layer structure and uninterpreted data remain
protected when retained records may depend on them. Container-level dependencies
also protect CID subfonts and MM instances. Explicitly removing dependent opaque
data permits supported geometry edits; keep a source copy when that data matters.
Newly constructed fonts can define their own glyph identities and outlines.

Duplicate glyph IDs/encoding slots, dangling/cyclic references and inconsistent
bitmap dimensions are rejected. Historical files requiring implicit repair may
therefore fail to load. SFD 1.0 glyph counts are historical capacity hints;
later-version counts must match the actual count, except the CID `-1` sentinel.

| Error | Meaning |
| --- | --- |
| `SfdParseError` | Malformed SFD input. |
| `SfdUnsupportedError` | An unsupported version or structure. |
| `SfdLimitError` | A configured read budget was exceeded; also a `SfdParseError`. |
| `SfdValidationError` | An invalid model or an edit that violates retained dependencies. |

## Development

```shell
uv sync
uv run -m ruff check --fix
uv run -m ruff format
uv run -m pytest
```

## References

- [FontForge - GitHub](https://github.com/fontforge/fontforge)
- [FontForge - Spline Font Database](https://fontforge.org/docs/techref/sfdformat.html)

## License

[MIT License](LICENSE)
