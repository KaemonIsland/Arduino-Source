# Smart Collection Scanner — experimental read-only test build

This branch adds a separate **Pokémon HOME > Smart Collection Scanner (Read Only)** panel to the current fork. It does not add a live sorter, and does not change the old sorters' default behavior.

## Windows installation

The GitHub Actions Windows build workflow uploads a full build plus a standalone executable. The fork is newer than the 0.70.10 release. **Do not replace the executable in a working 0.70.10 folder with an executable from a different source revision without checking its dependent files/resources.** Use a separate extracted full build; keep the existing folder untouched. When the full build has the expected portable layout, copy only a backup of the existing `UserSettings` folder into the equivalent new folder while both applications are closed. The new build's resources and dependencies should stay with its own executable. No Pico reflashing is required by this read-only scanner itself. Hardware compatibility and settings migration have not yet been tested.

## First hardware test

1. Confirm HOME Premium and English UI. Connect the capture card and Pico using the existing configured setup.
2. Open HOME and go to the desired box grid with a normal red cursor; do not hold a Pokémon.
3. Open the Smart Collection Scanner (Read Only) panel. Leave Number of Boxes to Scan at **1**.
4. Start scanning. This program uses the existing verified navigation routines, switches the summary view with up to two Y presses, checks the Judge banner, and rechecks after R. The user observed that Judge stays active after R but resets when a new summary is opened from the box grid.
5. See the `smart_collection-box-N-to-M.json` output. Slot indices are relative to that scanned range. The filename records the one-based HOME box range. Send the JSON output and a few test screenshots (privately) for validation.

The output stores six `judge_ratings`, `judge_complete`, natural `best_count`, and `hyper_trained_count`. A partial or unavailable scan has null counts. Language-of-origin is intentionally blank in Judge scans because the banner obscures that tag. Each rating is accepted only if at least two OCR preprocessing passes recognize the same valid label. This is an experimental English 16:9 layout; live OCR, screen transitions, slot identities and all label types still need hardware validation.

The current scanner is read-only, with no move/release/trade path. It does not implement category placement. A future separate planner will consume verified data and preserve the approved special-category priorities and National Dex gaps.

## Build

Run the existing **C++ CI Serial Programs Windows Default** workflow from this branch in the fork's Actions tab. A fork may require manually enabling Actions first. The full build is preferable until exact executable/resource compatibility is confirmed.
