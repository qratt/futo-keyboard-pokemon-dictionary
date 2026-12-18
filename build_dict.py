#!/usr/bin/env python3
"""Build the FUTO Keyboard Pokemon dictionary from PokeAPI data.

Pipeline:
  1. Fetch species/move/ability/item lists + per-entry English names from
     PokeAPI (cached under ~/tmp/pkfetch/cache).
  2. Curate: all 1025 species + moves/abilities/items NOT already in the
     bundled en_US word list + curated franchise terms.
  3. Emit data/pokemon_en.combined (AOSP combined wordlist format).
  4. Compile to data/pokemon_en.dict with the FUTO repo's own Ver2DictEncoder
     (via the Java harness in ~/tmp/dictbuild, see notes/).
  5. Verify with verify_dict.py (independent format implementation).

Usage: build_dict.py [--no-fetch]
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time
import urllib.request
from collections import Counter

CACHE = os.path.expanduser("~/tmp/pkfetch/cache")
PKDATA = os.path.expanduser("~/tmp/pkdata")
HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS_CP = os.path.expanduser("~/tmp/dictbuild/out")

# AOSP frequency scale: 0..255 log-scale (255 = most frequent).
# Bundled en_US top words sit ~222; we rank custom vocab above mid-frequency
# common words but below the very top, so exact matches win without crowding.
F_SPECIES = 210
F_MOVE = 180
F_ABILITY = 170
F_ITEM = 160
F_EXTRA = 150

USER_AGENT = {"User-Agent": "futo-keyboard-pokemon-dictionary/1.0"}


def fetch(url: str) -> dict:
    """GET a PokeAPI URL with on-disk caching."""
    key = url.replace("https://pokeapi.co/api/v2/", "").replace("/", "_")
    path = os.path.join(CACHE, key + ".json")
    if os.path.exists(path):
        with open(path, "rb") as f:
            return json.loads(f.read())
    req = urllib.request.Request(url, headers=USER_AGENT)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
    os.makedirs(CACHE, exist_ok=True)
    with open(path, "wb") as f:
        f.write(json.dumps(data).encode())
    return data


def fetch_all() -> None:
    os.makedirs(CACHE, exist_ok=True)
    for endpoint, count in [("pokemon-species", 1025), ("move", 938),
                            ("ability", 375), ("item", 2223)]:
        listing = fetch(f"https://pokeapi.co/api/v2/{endpoint}?limit=100000")
        assert listing["count"] == count, f"{endpoint}: {listing['count']} != {count}"
        for i, ref in enumerate(listing["results"]):
            fetch(ref["url"])
            if (i + 1) % 250 == 0:
                print(f"  {endpoint}: {i + 1}/{count}", file=sys.stderr)


def english_name(entry: dict) -> str | None:
    for n in entry.get("names", []):
        if n["language"]["name"] == "en":
            return n["name"]
    return None


def load_en_names(kind: str) -> dict[str, str]:
    """slug -> canonical English name, from cached PokeAPI entries."""
    out: dict[str, str] = {}
    for path in glob.glob(f"{CACHE}/{kind}_*.json"):
        entry = json.load(open(path))
        en = english_name(entry)
        if en:
            out[entry["name"]] = en
    return out


def load_species() -> list[dict]:
    out = []
    for path in sorted(glob.glob(f"{CACHE}/pokemon-species_*.json")):
        entry = json.load(open(path))
        en = english_name(entry)
        out.append({"id": entry["id"], "name": entry["name"], "en": en,
                    "gen": entry.get("generation", {}).get("name"),
                    "is_default": entry.get("is_default")})
    out.sort(key=lambda s: s["id"])
    return out


def load_common_words() -> set[str]:
    """Lowercased words of the bundled en_US dictionary (collision filter)."""
    repo = os.path.expanduser("~/tmp/futo-keyboard-repo/dictionaries/en_US_wordlist.combined.gz")
    import gzip
    words = set()
    with gzip.open(repo, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith(" word="):
                w = line.split("=", 1)[1].split(",", 1)[0]
                words.add(w.lower())
    return words


# Curated franchise terms beyond species/moves/abilities/items.
# Criteria: well-known Pokemon-specific vocabulary that (a) is not an official
# species/move/ability/item name already covered, (b) is NOT in the bundled
# en_US word list, (c) a Pokemon player would plausibly type.
EXTRAS = [
    "Pocket Monster", "Pokédex", "Pokedex", "Gym Leader", "Elite Four",
    "Team Rocket", "Team Magma", "Team Aqua", "Team Galactic", "Team Plasma",
    "Team Flare", "Team Yell", "Team Star", "Neo Team Rocket", "Rocket Grunt",
    "Effort Value", "Effort Values", "Ability Patch", "Mightiest Mark",
    "Tera", "Terastallize", "Tera Raid", "Dynamax", "Gigantamax", "Z-Move",
    "Z Power", "Z Crystal", "IV", "EV", "HM", "TR", "Technical Record",
    "Max Move", "Kanto", "Johto", "Hoenn", "Sinnoh", "Unova", "Kalos",
    "Alola", "Galar", "Galarian", "Paldea", "Eternamax",
    "Orange Islands", "Sevii Islands", "Ruins of Conflict", "Ruins of Abundance",
    "Silph Co", "Devon Corporation", "Aether Paradise", "Altar of the Sunne",
    "Altar of the Moone", "Max Lair", "Tera Raid Den", "Ash Ketchum", "Satoshi",
    "Egg Group", "Egg Moves", "Held Item", "Shiny Lock", "Alpha Pokémon",
    "Tera Shard", "Mystery Gift", "Union Circle", "Battle Tower",
    "Battle Frontier", "Poke Ball", "Pokeball", "PokéRap", "Pokéstar",
    "Pokéathalon", "Gotta catch 'em all",
]


def _norm(w: str) -> str:
    """Compare key: lowercase, drop spaces/apostrophes/periods/hyphens so that
    'Mr. Mime' collides with 'mrmime' etc. across the common-word filter."""
    return w.lower().replace(" ", "").replace("’", "'").replace(".", "").replace("-", "")


def build_words() -> dict[str, tuple[int, str, str]]:
    """word-lowercase -> (freq, category, display)."""
    common_norm = {_norm(c) for c in load_common_words()}
    out: dict[str, tuple[int, str, str]] = {}

    def add(word: str, freq: int, cat: str) -> None:
        w = word.strip()
        # FUTO's matcher folds accents/case and omits only ASCII ' and -; the
        # curly apostrophe (U+2019) matches nothing, so normalize to the
        # straight form (the bundled en_US dictionary uses it exclusively).
        w = w.replace("\u2019", "'")
        if not w or len(w) > 47 or any(c in w for c in ",=\n\r"):
            return
        out.setdefault(w.lower(), (freq, cat, w))

    # ASCII fallbacks for symbol names (keyboards cannot produce ♀/♂).
    add("Nidoran-F", F_SPECIES, "species")
    add("Nidoran-M", F_SPECIES, "species")
    for s in load_species():
        add(s["en"], F_SPECIES, "species")
    for kind, freq in [("move", F_MOVE), ("ability", F_ABILITY), ("item", F_ITEM)]:
        for slug, name in load_en_names(kind).items():
            if _norm(name) in common_norm:
                continue  # already a common word; skip per task criteria
            if name.startswith("★"):
                continue  # star-catalog items, not Pokemon vocabulary
            add(name, freq, kind)
    for w in EXTRAS:
        if _norm(w) in common_norm:
            continue  # already a common word; skip per task criteria
        add(w, F_EXTRA, "extra")
    return out


def emit_combined(words: dict[str, tuple[int, str, str]]) -> str:
    path = os.path.join(HERE, "data", "pokemon_en.combined")
    lines = [
        "# FUTO Keyboard - Pokemon dictionary (AOSP combined wordlist format)",
        "# Canonical English names from PokeAPI (pokeapi.co), national dex #1-1025 + curated terms.",
        "# Rebuild with build_dict.py; binary artifact: pokemon_en.dict (AOSP v202 binary).",
        "dictionary=pokemon_en:en,locale=en_US,description=Pokemon dictionary,"
        f"date={int(time.time())},version=1",
    ]
    for key in sorted(words):
        freq, cat, orig = words[key]
        lines.append(f" word={orig},f={freq},originalFreq={freq}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return path


def compile_dict(combined: str) -> str:
    out = os.path.join(HERE, "data", "pokemon_en.dict")
    subprocess.run(["java", "-cp", HARNESS_CP, "MakedictHarness", combined, out],
                   check=True, stderr=subprocess.DEVNULL)
    return out


def verify(dict_path: str) -> None:
    subprocess.run([sys.executable, os.path.join(HERE, "verify_dict.py"), dict_path],
                   check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-fetch", action="store_true", help="use cached PokeAPI data")
    args = ap.parse_args()
    if not args.no_fetch:
        fetch_all()
    words = build_words()
    print("categories:", dict(Counter(v[1] for v in words.values())))
    combined = emit_combined(words)
    print("combined:", combined)
    dict_path = compile_dict(combined)
    print("dict:", dict_path)
    verify(dict_path)
    print("OK")


if __name__ == "__main__":
    main()
