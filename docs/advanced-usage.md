# Advanced usage

[Back to README](../README.md#advanced-features)

These models decode SFD records into independent editable values. Apply changes by
replacing the original entry in `font.metadata.records`, `glyph.records` or
`layer.records`, or by using the corresponding `set_*()` helper. See the
[complete record-editing example](../README.md#edit-record-models) and
[editing limits](../README.md#editing-limits) before editing a loaded font.

The linked example scripts use the repository's `assets` and `build` directories.
Run them from a source checkout, for example `uv run -m examples.edit_layout`.

## Edit layout

`SfdLookup`, `SfdContext`, `SfdKerningClass` and `SfdStateMachine` provide
`from_record()` / `to_record()` conversions. Decoded objects are independent:
replace the entry in `font.metadata.records` to apply changes. Likewise,
`font.find_lookup(name)` returns an independent lookup; use `font.set_lookup()`
to replace or append its definition.

See [examples/edit_layout.py](../examples/edit_layout.py) for a complete edit of
vertical kerning classes in the original VKern font.

## Mark attachment classes and filtering sets

`SfdMarkClasses` and `SfdMarkSets` read and write the counted multiline
`MarkAttachClasses:` and `MarkAttachSets:` records. Each `SfdMarkGroup` contains
a display name and a list of existing glyph names.

The classes list omits implicit class 0: its first group has index 1. The first
filtering set has index 0. Lookup flags select a class with `class_index << 8`,
or a filtering set with `0x10 | (set_index << 16)`. Class members must be disjoint;
filtering sets may overlap. References and table duplication are checked when
validating the font. Names and group order remain protected while other opaque
data is retained, and existing groups' membership can be edited.

These models also use `from_record()` / `to_record()` with explicit replacement
in `font.metadata.records`. See [examples/create_mark_filter.py](../examples/create_mark_filter.py) for a complete
example that writes empty combining glyphs and a filtered substitution lookup.

## Edit glyph positioning and anchors

`SfdPosition` and `SfdPairPosition` contain `SfdPositionValue` objects with offsets,
advances and device adjustments. `SfdSubstitution` covers single, multiple,
alternate and ligature substitutions. `SfdKerningPairs` / `SfdKerningPair` cover
horizontal and vertical pair lists; `SfdLigatureCarets` stores insertion positions.
These models target the modern records with a `2` suffix, in SFD 2.0 and later.
Legacy SFD 1.0 records have separate models described below; no implicit format
conversion is performed.

Referenced lookup subtables and target glyphs must already exist in the font.
Use `SfdAnchor` for `AnchorPoint:` records in either legacy or modern SFD.
Replace the original entry in `glyph.records` or the corresponding `layer.records`
to apply the change. Anchors retain their role, ligature component index, device
adjustments and optional TrueType point index. `SfdAnchorClasses` /
`SfdAnchorClass` describe modern class definitions in `font.metadata.records`.
See [examples/edit_anchors.py](../examples/edit_anchors.py) for a complete edit using DejaVuSerif.

## Edit legacy SFD 1.0 layout

`SfdScriptLanguages` reads the counted `ScriptLang:` table as `lists` of
`SfdScriptLanguage(script, languages)` entries. Tags contain exactly four ASCII
characters, including padding spaces such as `'SRB '`. Both historical bare tags
and quoted tags are accepted. An explicit table is checked against legacy
layout indices, with `0xfffe` / `0xffff` retained as special values. Missing
tables are not synthesized. Existing table bindings remain protected when
uninterpreted dependencies are retained; this is not a migration to modern lookups.

`SfdLegacyPst` covers `Position:`, `PairPos:`, substitution/ligature records and
`LCarets:`. Its `SfdLegacyBinding` retains optional flags, script/language index,
and either a four-byte tag or a Mac feature/setting pair. `positions` contains
one or two `SfdPositionValue` objects; `glyphs` and `carets` retain the appropriate
record's tokens or insertion positions.

`SfdLegacyKerningPairs` / `SfdLegacyKerningPair` support `Kerns:`, `KernsSLI:`,
`KernsSLIF:`, `VKernsSLIF:`, `KernsSLIFO:` and `VKernsSLIFO:`. The `SLIFO` forms
use glyph IDs; the other forms use encoding slots. `SfdLegacyAnchorClasses` /
`SfdLegacyAnchorClass` retain old feature tags, flags, script/language indices,
merge fields and optional class types.

Omitted fields remain omitted. A later optional numeric field requires all its
preceding fields. Caret records need a tag or both numeric prefix fields to make
the count unambiguous. Old `PairPos:` records preserve an explicit `|` separator
when present. Existing bindings and targets remain protected after loading while
legacy or other opaque dependencies are retained; positioning, kerning, caret and
device-adjustment values can be changed. Historical unresolved glyph targets are
preserved without repair or promotion to modern lookups.

See [examples/edit_legacy_layout.py](../examples/edit_legacy_layout.py) for a complete edit of the original VKern font.

## Historical encoding remaps

`SfdEncodingRemap.from_records(font.metadata.records)` decodes a `RemapN:`
declaration and its `Remap:` entries, including entries interleaved with other
metadata records. `to_records()` produces a declaration followed by the entries.
Each `SfdEncodingRange(first, last, base)` describes an inclusive range of external
32-bit codes mapped to internal encoding slots as `base + code - first`. `base`
is an encoding-slot offset. It is not a subfont ID, and remaps are not limited to
CID fonts. Counts and destination integer bounds are checked; order and overlapping
ranges are preserved. The library does not apply or synchronize remaps with glyph
encodings. Existing mappings remain protected when loading dependent data.
See [examples/create_encoding_remap.py](../examples/create_encoding_remap.py) for a construction example.

## Edit font information

`SfdGaspTable` contains a `version` and ordered `SfdGaspRange(ppem, flags)` entries.
Each ppem value is an inclusive upper limit; limits must strictly increase.
Unknown flag bits are retained. Empty tables and lists without a final `65535`
limit are preserved without adding ranges.

Use `from_record()` / `to_record()` and replace the entry in
`font.metadata.records` when editing. The library checks counts and integer bounds;
it does not render glyphs or apply the grid-fitting flags.

`SfdDesignSize(size, range=None, style_id=None, names=None)` retains the optical
design size in tenths of a point. A range is a `(bottom, top)` pair with an exclusive
lower and inclusive upper bound; it must be supplied together with `style_id`.
Optional `SfdStyleName(language, name)` entries use Windows language IDs and SFD
UTF-7 text. Omitted fields remain omitted; names require a range/style group.
Both the historical space-separated range and the usual `bottom-top` form can be
read; writing uses the latter. The library does not infer style names or compile
the OpenType size feature.

`SfdFontMetric(keyword, value)` covers PFM family, weight/width, line gaps, OS/2
and hhea metrics, offset flags, styles, embedding flags and OS/2 version fields.

`find_metric()` returns an independent object or `None`; apply edits with
`set_metric()`. Historical `PfmWeight:` and `HHead*` aliases are recognized.
Signed 16-bit fields decode unsigned bit patterns to their native signed value;
PFM family uses an unsigned byte and boolean fields use integers 0/1. StyleMap
accepts the hexadecimal forms FontForge writes. Values and offset flags remain
separate: the library does not compute absolute metrics from outline bounds or
validate the font for OpenType generation.

`SfdFontRealMetric(keyword, value)` covers ItalicAngle, UnderlinePosition,
UnderlineWidth, StrokeWidth, UFOAscent and UFODescent. These use the same
`find_metric()` / `set_metric()` helpers. Values must be finite; decimal points,
historical decimal commas and exponents are accepted when reading, and writing
uses decimal points. No outline transformation or metric scaling is applied.

`SfdPanose.values` contains ten unsigned byte values, defaulting to ten zeros;
legacy signed-byte spellings are also accepted when reading. `SfdOs2Mask`
represents `OS2CodePages:` or `OS2UnicodeRanges:` as one unsigned integer with
64 or 128 bits. SFD stores the least significant 32-bit word first; unknown bits
are retained. `SfdOs2Vendor.vendor` contains exactly four bytes, including any
historical NUL padding. It is a fixed byte field rather than UTF-7 text.
These models also use explicit `from_record()` / `to_record()` conversions.

See [examples/create_font_info.py](../examples/create_font_info.py) for a complete example.

Header information also uses `SfdFontMetric`: CreationTime and ModificationTime
retain signed 64-bit seconds since 1970, UniqueID uses signed 32-bit storage, and
UseUniqueID, UseXUID and NeedsXUIDChange are integer 0/1 flags. Timestamps are not
refreshed and identifiers are not generated automatically. `SfdSfntRevision.value`
retains the raw unsigned 32-bit pattern of the 16.16 revision field, including
FontForge's `0x44445555` unset sentinel; it is independent of the version string.
See [examples/create_font_header.py](../examples/create_font_header.py).

## Edit WOFF metadata

`SfdWoffMetadata(text)` reads and writes the `woffMetadata:` SFD UTF-7 string,
retaining XML text, significant whitespace and line breaks without parsing or
executing XML. Use explicit `from_record()` / `to_record()` replacement in
`font.metadata.records`.

WOFF version components use `SfdFontMetric('woffMajor:', value)` and
`SfdFontMetric('woffMinor:', value)` with `metadata.find_metric()` / `set_metric()`.
Their signed 32-bit stored values remain independent, including FontForge's
`0x4455` unset sentinel; missing components are not inferred. This preserves SFD
data and does not check a generated WOFF header. While metadata text is retained,
the existing protection for glyph identities and outlines remains in effect.
See [examples/create_woff_metadata.py](../examples/create_woff_metadata.py) for a complete example.

## Edit plain font metadata

`SfdFontText(keyword, text)` reads and writes `FONDName:`, `DefaultBaseFilename:`
and `XUID:` as plain line text, including UTF-8 and legacy text on input.
Quotes and SFD UTF-7 sequences in these fields remain literal text.

`find_text()` returns an independent model or `None`; `set_text()` replaces the
record in place or appends a missing one. Existing duplicate records retain their
order, but these helpers reject ambiguous duplicates. Individual records also
support explicit `from_record()` / `to_record()` conversion.

Line breaks, NUL, trailing continuation backslashes and outer spaces/tabs that
would change on writing are rejected. `XUID` remains uninterpreted PostScript text;
its numeric-array semantics are not checked. `UseXUID` and `NeedsXUIDChange` remain
independent metrics. Retaining these records continues to protect glyph identities
and outlines while allowing text edits. See [examples/create_font_text.py](../examples/create_font_text.py).

## Retain legacy style mapping names

`SfdStyleMapName(keyword, name, quoted=True)` reads and writes `OS2StyleName:`,
`StyleMapFamilyName:` and `OS2FamilyName:`. Both SFD UTF-7 strings and older
unquoted text are supported, with the original form retained. Ordered legacy
records and repeated names are retained; no StyleMap fallback or name-table
migration is applied automatically.

Family-name prefixes before a `LangName:` are stored in that
`SfdLanguageNames.style_map_family_names` list as `SfdStyleMapName` objects and
written immediately before it.
Prefixes after the last language record remain in `font.metadata.records`.
This preserves the ordering needed by FontForge's legacy interpretation while
keeping the language's own name values unchanged. FontForge may normalize or
discard legacy fields on import. See [examples/create_legacy_names.py](../examples/create_legacy_names.py).

## Retain UFO groups and raw kerning

`SfdGlyphGroup(name, glyphs)` reads and writes `Group:`; `SfdGroupKerningPair`
stores a `GroupKern:` or `GroupVKern:` record with `left`, `right` and a signed
32-bit `offset`. Names use SFD UTF-7. These are raw UFO preservation records;
they do not create or update native kerning classes or glyph kerning pairs.

Use explicit `from_record()` / `to_record()` replacement in `font.metadata.records`.
Historical unresolved names, duplicate records and their order are retained
without repair. Existing group membership, pair targets and referenced native
class names remain protected while these bindings are retained; raw offsets can
be edited. UFO export may prefer FontForge's native kerning data over raw offsets.
See [examples/create_groups.py](../examples/create_groups.py) for a complete example.

## Edit TeX data

`SfdTexData(kind, design_size, parameters)` retains the font-level `TeXData:`
record: kind 0/1/2/3 is unset/text/math-symbol/math-extension, followed by a raw
design size and exactly 22 signed 32-bit parameters. Design size uses 20 fractional
bits in points; other parameters retain their stored fixed-point values.
Parameters default to 22 zeros.

`SfdTexMetrics(height, depth, legacy=None)` stores a glyph's two signed 16-bit
metrics; `32767` is the undefined sentinel. The optional two-value `legacy`
tuple retains the obsolete four-value form. Historical zero-value fixups are
not applied, and the library does not synchronize TeXData with DesignSize.
FontForge may recompute redundant sizes or apply its old metric fixups on import.

Both models use explicit `from_record()` / `to_record()` replacement in font
metadata or glyph/layer records, respectively. The library does not produce TFM
files or evaluate TeX layout. See [examples/create_tex.py](../examples/create_tex.py).

## Edit baselines

`SfdBaselines` reads and writes `BaseHoriz:` / `BaseVert:` records. Its `tags`
list defines the order of each `SfdBaselineScript.positions` list;
`default_baseline` selects an index in that list.

Replace the original entry in `font.metadata.records` to apply the change.
`SfdBaselineExtent` stores optional language/feature tags and descent/ascent
ranges. Extents form an ordered list: depth 0 starts a language range, depth 1
starts a feature range inside it; larger depths retain further nesting.
While opaque dependencies are retained, tags, script order and extent hierarchy
remain protected; coordinates, ranges and the default baseline can be edited.
See [examples/create_baselines.py](../examples/create_baselines.py) for a complete example.

## Edit justification

`SfdJustification` contains `SfdJustificationScript` objects with optional extender
glyph lists and `SfdJustificationLanguage` objects. Each language has an ordered
list of `SfdJustificationPriority` objects with six optional lookup-name lists:
`enable_shrink`, `disable_shrink`, `max_shrink`, `enable_extend`, `disable_extend`
and `max_extend`. `None` omits a list; `[]` retains an explicitly empty list.

Replace the entry in `font.metadata.records` to apply changes. Extenders must name
existing glyphs and actions must name existing lookups. Maximum shrink/extend
lists require OpenType positioning lookups. Script/language tags and their order
remain protected while opaque dependencies are retained; priorities, actions and
extender membership can be edited. No justification algorithm is executed.
See [examples/create_justification.py](../examples/create_justification.py) for a complete example.

## Edit Mac feature names

`SfdMacFeatures` contains `SfdMacFeature` objects with a feature number, `is_mutex`
flag, byte-sized `default_setting`, names and `SfdMacSetting` objects. Features
and settings each require at least one `SfdMacName`; an empty name is allowed.

Replace the entry in `font.metadata.records` to apply changes. `SfdMacName.data`
contains bytes in its declared Macintosh encoding, not SFD UTF-7. Octal escapes
retain control bytes, high bytes, quotes and backslashes; NUL is rejected.
Feature/setting numbers and name encoding/language order remain protected while
opaque dependencies are retained; name bytes, mutex flags and defaults can be
edited. Feature defaults may refer to built-in settings outside this name table.
See [examples/create_mac_features.py](../examples/create_mac_features.py) for a complete example.

The library preserves escaped name bytes on roundtrip. FontForge 20251009 drops
octal-escaped Mac name bytes when importing SFD; names using plain ASCII without
escapes avoid this FontForge limitation.

## Edit OpenType feature names

`SfdFeatureNames(tag, names, trailer=None)` describes an `OtfFeatName:` record.
Each `SfdFeatureName` contains a Windows language ID and a label. Simple labels
work for stylistic sets and historical character variants. Extended `cv` labels
also contain `tooltip`, `sample` and a counted `parameters` list; an empty list
is distinct from an omitted list.

Use explicit `from_record()` / `to_record()` replacement in `font.metadata.records`.
Tags, language order, parameter counts and the reserved character-variant trailer
remain protected while opaque dependencies are retained. Labels, tooltips, sample
text and existing parameter names can be edited. The trailer is preserved without
interpreting it as character mappings. See [examples/create_feature_names.py](../examples/create_feature_names.py).

FontForge 20251009 only retains simple character-variant labels on import;
extended fields require a newer FontForge implementation.

## Edit MATH data

MATH constants and glyph metrics use `SfdMathValue`; assemblies use
`SfdGlyphAssembly` / `SfdGlyphPart`, size variants use `SfdGlyphVariants`, and
corner kerning uses `SfdMathKern` / `SfdMathKernEntry`. These models also use
`from_record()` / `to_record()`; replace an existing record when editing a field.
Do not append a second copy of the same glyph field.

Device adjustments map each ppem in a contiguous range to a signed correction;
include explicit zeros for unchanged sizes. Assembly components and variants must
name existing glyphs in the font. The final corner-kern entry's height is retained
although OpenType does not use it. See [examples/edit_math.py](../examples/edit_math.py) for a complete example
using an upstream test font.

## Edit PostScript hints

`SfdStemHints` / `SfdStemHint` describe `HStem:` and `VStem:` records, including
ghost flags and activation intervals. `SfdDiagonalHints` / `SfdDiagonalHint`
retain old eight-coordinate `DStem:` or six-coordinate `DStem2:` records; only
the latter can contain activation intervals. Coordinates and intervals are
preserved without recomputing the hints.

Replace the original entry in `glyph.records` or `layer.records` to apply the
change. `SfdCounterMasks` stores masks as byte strings, each one to twelve bytes.
`SfdMinimumDistances` / `SfdMinimumDistance` retain obsolete axis and point-pair
bindings, including the `-1` sentinel; they do not resolve or apply those distances.
While dependent data is retained after loading, hint counts, minimum-distance
bindings and outlines remain protected. Existing stem/diagonal coordinates,
activation intervals and counter-mask bytes can be edited.

See [examples/edit_hints.py](../examples/edit_hints.py) for a complete edit of Ambrosia.

## Edit Private dictionaries and ShortTable words

`SfdPrivateDict` contains ordered `SfdPrivateEntry` objects. Keys are ASCII tokens;
values are bytes containing PostScript source, with significant whitespace retained.
Decoding removes SFD line continuations before counting value bytes. Duplicate keys
and empty values retain their position; values are not interpreted or executed.

`SfdShortTable` stores a four-character `tag` and ordered `SfdShortTableWord`
objects. Each word has a `value` in `-32768..65535` and an optional `name` for
the `cvt ` table. Word values retain their written signed or unsigned form;
the models do not validate or execute TrueType programs.

Both models use explicit replacement in `font.metadata.records`. Existing values
and CVT names can be edited after loading. Private key order, table tags and word
counts remain protected while dependent data is retained. Literal backslash-newline
sequences cannot be represented in a Private value and are rejected when writing.
See [examples/edit_private.py](../examples/edit_private.py) for an edit of Ambrosia's blue zones.
