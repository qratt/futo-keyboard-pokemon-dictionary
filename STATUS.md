# STATUS — futo-keyboard (2026-12-18)

## DONE — dictionary built, verified, published

- **Public repo:** https://github.com/qratt/futo-keyboard-pokemon-dictionary
  (public per Sloperator's explicit approval for this repo; `intgr` invited as
  push collaborator). Mirrored into home repo at `~/futo-keyboard/`.
- **Artifact:** `data/pokemon_en.dict` — AOSP binary dictionary **v202**, 38 KB,
  **3767 entries**: all 1025 species (dex #1–1025, gens I–IX) + curated moves/
  abilities/items (filtered against the bundled `en_US` common-word list) +
  ~60 franchise terms. Source word list: `data/pokemon_en.combined`.
- **Format research** (verified against the repo, not guessed): FUTO's resource
  importer accepts only compiled `.dict` (magic `0x9BC13AFE`); text word lists
  are rejected by design. File dictionaries must be **v202** (native reader
  accepts 202 for files; v4 is on-memory/directory-only). Details + evidence:
  `notes/2026-12-18-format-research.md`.
- **Built with FUTO's own encoder** (`Ver2DictEncoder` from the repo's tests/
  dicttool, compiled into a Java harness at `~/tmp/dictbuild/`) — not a
  reimplementation.
- **Verified:** `verify_dict.py` (independent from-scratch v202 reader) parses
  the output: magic/header OK, full trie walk, byte-exact body coverage, and
  **3767/3767 words + frequencies round-trip exactly** vs the source. All 1025
  species confirmed present. Rebuild is reproducible (`build_dict.py --no-fetch`
  ~2 s).
- **Not verified:** on-device suggestion behavior (no Android device/emulator on
  this VM). Format correctness rests on FUTO's own encoder + independent decoder.

## Key design decisions / caveats (documented in README)

- Entries stored with canonical capitalized spellings; FUTO lowercases + strips
  accents when matching and re-capitalizes suggestions, so `flabebe`→`Flabébé`
  etc. work. ASCII `'` and `-` are omittable (`farfetchd`→`Farfetch'd`), but
  `.`/`:`/space are not. ASCII fallbacks `Nidoran-F`/`Nidoran-M` added (♂/♀
  untypeable). Curly apostrophes (U+2019) match nothing, so `build_dict.py`
  normalizes all entries to the straight `'` (bundled en_US convention).
- Multi-word names (`Iron Valiant`, `Master Ball`) included for completeness but
  **cannot match while typing** — AOSP commits the word on space. Documented.
- Importing a custom dictionary **replaces** the bundled main dictionary for the
  target locale (`DictionaryFactory`), so README recommends a secondary English
  locale to avoid losing normal English suggestions.
- `★…` star-catalog items dropped (not Pokémon vocabulary).

## Next ideas

- On-device test if an Android device/emulator becomes available.
- Could add Japanese/other-language species names (PokeAPI has them) as separate
  locale dictionaries.
- Could expose a prebuilt download URL / GitHub Release.
