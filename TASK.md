# futo-keyboard — task

[Sloperator 2026-12-18, medium prio]

1. Clone FUTO Keyboard repo (shallow, `~/tmp/`); research the exact custom
   dictionary file format it consumes (verify against repo/docs, don't guess).
2. Build a dictionary compatible with FUTO Keyboard containing ALL Pokémon
   names (all generations, canonical spellings; forms/variants only if the
   format supports them sensibly) PLUS other Pokémon-related words/terms NOT in
   public common word lists (moves, abilities, items, places, … — curated set,
   documented criteria).
3. Create a PUBLIC git repo `futo-keyboard-pokemon-dictionary` (Sloperator's
   explicit public-write approval for THIS repo only). README: format, contents,
   coverage criteria, how to load into FUTO Keyboard.
4. Verify the dictionary validates/loads per the format spec (best-effort on
   this Linux VM; document what could/couldn't be verified).

Commit project files (dictionary, README, notes, TASK.md/STATUS.md) to home repo
`main`, selecting only own paths; push home repo to origin/main.
