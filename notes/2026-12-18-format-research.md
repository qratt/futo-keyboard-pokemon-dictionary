# Research: FUTO Keyboard custom dictionary format (2026-12-18)

Source: shallow clone of `github.com/futo-org/android-keyboard` (the actual repo
name; `futo-org/keyboard-android` 404s) at `~/tmp/futo-keyboard-repo`.

## What FUTO accepts as a "custom dictionary"

Two distinct import paths in `ImportResourceActivity.kt` + `DictionaryFactory`:

1. **Resource import (Settings → Languages & Models → Dictionary → Import).**
   `determineFileKind()` sniffs the first 4 bytes:
   - magic `0x9BC13AFE` → AOSP binary dictionary → `FileKind.Dictionary`.
   - gzip / "dict" text magic → explicitly rejected with hint
     `ImportedWordListInsteadOfDict` ("This file appears to be a source wordlist
     … compile it externally using dicttool").
   So **plain-text `.combined`/`.txt` word lists are NOT importable**; only the
   compiled binary `.dict` is. (Exception: Japanese personal-dict text formats
   msime/tango/gboard, and a Chinese dict — irrelevant for English.)

2. **Personal dictionary (Android `UserDictionary` provider).** One word at a
   time via UI; `UserDictionaryIO` reads/writes the provider. No bulk file import
   for non-Japanese locales (`localeSupportsFileImport` is `ja`-only).

## Binary format = AOSP dictionary, version 202

- `java/res/raw/main.dict` (the shipped fallback) is a **34-byte stub**, not a
  real dictionary — real per-locale dictionaries are split assets
  (`main_<locale>`) fetched at build time (`java/res-bundle/download-bundles.py`
  pulls e.g. a ja Mozc dict). So there is no full example `.dict` in the repo.
- Reader: `BinaryDictionary` → JNI `latinime_BinaryDictionary_open` →
  `DictionaryStructureWithBufferPolicyFactory::newPolicyForFileDict`.
  `header_policy.h::getFormatVersionNumber()` accepts **202, 402, 403** and
  rejects 2/201; `newPolicyForFileDict` dispatches **202 → v2 PatriciaTriePolicy**
  and **rejects v4 (402/403) for file dicts** (v4 is on-memory/directory only).
  ⇒ **For an imported file dictionary, the only working version is 202.**
- Header/trie layout documented in `java/src/org/futo/inputmethod/latin/makedict/
  FormatSpec.java` (magic, version, header size, attribute k/v pairs, then
  Patricia-trie PtNode arrays; char encoding 1-byte latin-1 / 3-byte for >0xFF;
  flags byte for terminal/children/bigrams/etc.).

## Encoding toolchain

- `tools/dicttool` (AOSP `dicttool`/`makedict`) is the official converter:
  combined text → binary. Default output version is `FormatSpec.VERSION202`
  (`DictionaryMaker.java`), exactly what the file reader wants. It is an
  AOSP `java_binary_host` (needs the Android tree + JNI), so it does not build
  on this VM as-is.
- The pure-Java `Ver2DictEncoder` lives in `tests/src/.../makedict/` (used by
  dicttool for v2). The v4 encoder needs JNI (`BinaryDictionary`), so v2/202 is
  the practical path.
- **Harness built here:** compiled the repo's `Ver2DictEncoder` +
  `CombinedInputOutput` + makedict support classes (with tiny stubs for
  `Subtypes`, `android.text.TextUtils`, `javax.annotation`, and
  constants-only `BinaryDictionary`/`Dictionary`) into `~/tmp/dictbuild/out`,
  plus `MakedictHarness` (combined → .dict). This is the encoder FUTO itself
  ships for v2, so the output is format-faithful.

## Matching / casing behaviour (affects entry design)

- Trie search lowercases both sides (`CharUtils::toBaseLowerCase`,
  `dictionary_utils.cpp`), and accents are stripped via `BASE_CHARS` → entries
  match regardless of case/accent when typed.
- Suggestions are re-capitalized from the input's caps mode
  (`Suggest.getTransformedSuggestedWordInfo`), so storing canonical capitalized
  names is fine; FUTO handles display casing.
- **Spaces commit the current word** (`InputLogic.handleSeparatorEvent`), so a
  composing word never contains a space ⇒ multi-word entries can't match during
  normal typing. The bundled dictionaries have ~zero multi-word entries (one
  French exception "parce que"). We keep multi-word canonical names for
  completeness but document this limitation.
- Max word length 48 code points (`DICTIONARY_MAX_WORD_LENGTH`); `f` is 0–255
  log-scale (`MAX_PROBABILITY 255`).

## Verification done here

- `verify_dict.py`: independent from-scratch implementation of the v202 layout.
  Parses the produced `pokemon_en.dict`, walks the full trie, and checks byte-exact
  coverage of the body. Result: magic/header OK, **3767/3767 words + frequencies
  round-trip exactly**, coverage OK.
- Not verifiable on this VM: actual on-device suggestion behavior (no Android
  device/emulator). The format correctness is established by using FUTO's own
  encoder + an independent decoder.
