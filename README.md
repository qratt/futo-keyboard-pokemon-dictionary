# futo-keyboard-pokemon-dictionary

A custom dictionary for [FUTO Keyboard](https://futo.org/keyboard/) containing
**all 1025 Pokémon species** (national dex #1–1025, generations I–IX, canonical
English spellings from [PokeAPI](https://pokeapi.co)) plus curated
Pokémon-related vocabulary (moves, abilities, items, places, mechanics, and
franchise terms) that is **not** already in public common word lists.

## Install / load into FUTO Keyboard

**Download:** [`pokemon_en.dict`](https://github.com/qratt/futo-keyboard-pokemon-dictionary/releases/download/v1/pokemon_en.dict)
from the [v1 release](https://github.com/qratt/futo-keyboard-pokemon-dictionary/releases/tag/v1)
(38 KB, AOSP binary format v202 — the only format FUTO's importer accepts).

1. Install/enable FUTO Keyboard and make sure you have a **secondary language
   slot** to park the dictionary in (see [limitation #2](#known-limitations-please-read)
   — never your primary locale, or it replaces your normal dictionary). Any
   distinct locale works: a second English (`en_GB`), or an obscure one you
   don't type in (Esperanto `eo` — verified on-device 2026-12-20). To add one:
   **Settings → Languages → *Add Language*** (bottom of the list) → search the
   language → pick a layout (`qwerty`).
2. Make the slot **active for prediction**: on the language's settings card,
   enable the **multilingual typing** toggle (the same mechanism that lets one
   language feed suggestions for another). Without this the dictionary exists
   but won't merge into your keystrokes.
3. **Settings → Languages → *Import dictionary or model*** (bottom of the list)
   → pick the downloaded `pokemon_en.dict`. The importer accepts `.dict` files
   only — the `.combined` text file is rejected by design.
4. When asked **which language to assign it to**, pick the secondary slot from
   step 1. The picker offers the languages matching the file's `en` header; if
   yours isn't listed it still shows all active languages as a fallback.
5. Type a Pokémon name to test (e.g. `pikachu`, `charizard`, `mewtwo`).

Notes:

- The file's internal `locale=en_US` header does **not** lock it to a slot —
  the slot is the language you choose in step 4. The header only governs native
  matching behavior (English-style proximity handling; FUTO checks the `en`
  prefix, so `en_US`/`en`/`en_GB` behave the same here).
- The assigned slot becomes a **Pokémon-only** main dictionary (a custom main
  dict replaces the bundled one for its locale). That's fine for a dedicated
  slot you don't type in; Pokémon words still merge into suggestions across all
  your active languages via the multilingual bucket.
- If you try to import the `.combined` word list you'll get FUTO's "this is a
  source wordlist" error — expected; use the compiled `.dict` from the release.

## Contents

| File | Description |
|------|-------------|
| `data/pokemon_en.dict` | **The dictionary to import.** AOSP binary format v202, ~38 KB, 3767 entries. Also attached to the [v1 release](https://github.com/qratt/futo-keyboard-pokemon-dictionary/releases/tag/v1). |
| `data/pokemon_en.combined` | Source word list in AOSP "combined" text format (one `word=…,f=…` entry per line). |
| `build_dict.py` | Fetches data from PokeAPI, curates it, emits the `.combined` file, compiles the `.dict`, and verifies it. |
| `verify_dict.py` | Independent reader/validator for the binary format (shares no code with the encoder). |

The dictionary is distributed as a binary `.dict` file in the AOSP dictionary
format (version 202) that FUTO Keyboard's resource importer accepts, together
with the human-readable source word list (`.combined`) and the scripts used to
build and verify it.

## Coverage

- **Species:** all 1025 national-dex Pokémon, canonical English names as used by
  the games/PokeAPI (e.g. `Farfetch'd`, `Flabébé`, `Mr. Mime`, `Ho-Oh`,
  `Iron Valiant`, `Walking Wake`). ASCII fallbacks `Nidoran-F`/`Nidoran-M` are
  included because keyboards cannot type `♀`/`♂`.
- **Moves / abilities / items:** PokeAPI's full move (938), ability (375) and
  item (2223) lists, **filtered** to remove names that already appear in the
  bundled `en_US` common word list (the task criterion: only words *not* in
  public common word lists) and star-catalog placeholder items (`★…`).
- **Curated extras:** franchise/world terms judged Pokémon-specific and not
  common words — regions (Kanto, Johto, Hoenn, Sinnoh, Unova, Kalos, Alola,
  Galar, Paldea), teams (Team Rocket, Team Galactic, …), mechanics (Dynamax,
  Gigantamax, Terastallize, Tera Raid, Z-Move, STAB-adjacent terms, IV/EV/HM/TR),
  places (Silph Co, Aether Paradise, …), and characters (Ash Ketchum, Satoshi).

### Frequency scale

AOSP `f` values are a log-scale probability 0–255 (255 = most frequent; bundled
`en_US` top words sit around 222). This dictionary uses:

| Category | f |
|----------|---|
| Species | 210 |
| Moves | 180 |
| Abilities | 170 |
| Items | 160 |
| Extras | 150 |

This ranks Pokémon vocabulary above mid-frequency common words so exact matches
are offered confidently, without exceeding the very top of the general English
vocabulary.

## Known limitations (please read)

1. **Multi-word entries are present but cannot match while typing.** FUTO (like
   all AOSP-derived keyboards) commits the current word when a space is typed,
   so a composing word never contains a space. Entries such as `Iron Valiant`,
   `Master Ball`, or `Tapu Koko` are included for completeness/canonical
   spelling, but only their individual tokens are ever looked up. Single-word
   entries (the vast majority, including all single-word species names) work
   normally.
2. **Importing replaces the main dictionary for the target locale.** FUTO's
   `DictionaryFactory` uses a custom main dictionary *instead of* the bundled
   one when one is configured for a locale. To keep normal English suggestions,
   import this file for a **secondary** locale — any distinct language slot you
   don't type in works (e.g. `en_GB`, or an obscure one like Esperanto `eo`;
   verified on-device 2026-12-20 with Esperanto + qwerty). A second `en_US`
   subtype does NOT help: dictionary slots are keyed by locale, so it collapses
   into the same slot. The slot becomes a Pokémon-only dictionary that still
   merges into suggestions across all your active languages (multilingual
   bucket). The file itself is locale-agnostic — the slot is chosen at import
   time, so the same `pokemon_en.dict` works for any slot.
   The full problem statement and ranked alternatives (including a
   bulk-additive route via the personal dictionary) are tracked in
   [issue #1](https://github.com/qratt/futo-keyboard-pokemon-dictionary/issues/1).
3. **Matching behavior:** FUTO's trie matcher folds case and accents (typing
   `flabebe` finds `Flabébé`) and treats ASCII `'` and `-` as omittable
   (typing `farfetchd` or `jangmoo` finds `Farfetch'd` / `Jangmo-o`). It does
   NOT fold `.`/`:` or spaces, so `Mr. Mime` / `Type: Null` only match with
   their punctuation typed. Curly apostrophes (U+2019) match nothing, so all
   entries are normalized to the straight `'` — the same convention as the
   bundled en_US dictionary.

## Rebuilding

Requires: Python 3.10+, a JDK (for the FUTO encoder harness), and network access
for the initial PokeAPI fetch (subsequent runs use `--no-fetch` with the cache).

```sh
python3 build_dict.py            # fetch + build + verify
python3 build_dict.py --no-fetch # rebuild from cached PokeAPI data
python3 verify_dict.py data/pokemon_en.dict
```

`build_dict.py` compiles the `.dict` using the FUTO Keyboard repo's own
`Ver2DictEncoder` (AOSP format v202) via a small Java harness; see
`notes/2026-12-18-format-research.md` for the format investigation and the
exact harness setup.

## Verification performed

- `verify_dict.py` (independent implementation of the v202 layout) parses the
  produced `pokemon_en.dict`: magic, header attributes, full Patricia-trie walk,
  and byte-exact coverage of the body. **All 3767 words and frequencies
  round-trip exactly** against the `.combined` source.
- All 1025 species names confirmed present.
- **Verified on-device (2026-12-20):** loaded into FUTO Keyboard on a real
  Android tablet in an obscure secondary-locale slot (Esperanto `eo` + qwerty);
  typing `chariz` surfaced **charizard** in the suggestion strip, with the
  bundled `en_US`/Estonian dictionaries untouched.

## Data & licensing

Species/move/ability/item names and their English spellings are fetched from
[PokeAPI](https://pokeapi.co) (which aggregates Pokémon data; Pokémon and all
related names are trademarks of Nintendo/Creatures Inc./GAME FREAK inc.). This
repository contains no copyrighted game assets — only name strings — and is
provided for interoperability with FUTO Keyboard. The build/verify scripts are
public domain / MIT (see LICENSE).
