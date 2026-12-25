# CLAUDE.md : w2-cx-public (PUBLIC)

Weekend 2 of CAS BMAI FS27, coding exercises: 26 and 27 February 2027, HG D 7.1, "Large Language Models and Their Applications in AI".
`https://github.com/eth-bmai-fs27/w2-cx-public`, branch `main`.

- This repository is PUBLIC, so this file is world-readable: internal notes, history and decisions stay in
  `w2-cx-private/CLAUDE.md`.
- Every notebook here is a byte-for-byte copy of its master in a private repository, `w2-cx-private` unless said
  otherwise; after a change of the master it is copied again.
- `meeting/`, `shell-game/`, `titanic/` and `weather-robot/`: an exercise and its solution each, copies from the private
  `w2-lecture-material`, `meeting/notebook/`, `shell-game/notebook/`, `titanic-embeddings/notebook/` and
  `training-llms/notebook/`, made by `BMAI-PAGE/scripts/copy-materials.sh`. The exercises need only PyTorch, matplotlib
  and, for the Titanic, pandas, which Colab has.
- `titanic/titanic.csv`: the passenger list; the notebook loads it from this repository.
- Exercises and their solutions lie side by side; `SOLUTIONS.md` lists both with their Colab addresses. The course
  website links the exercises, never a solution.

## Maintenance contract

- This file says what the repository holds, updated in the same commit as the change.
- Every subdirectory with work of its own carries its own CLAUDE.md with this same contract, including this rule.
- Concrete: real file names, identifiers, commands.
