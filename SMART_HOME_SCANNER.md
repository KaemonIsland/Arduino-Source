# Pokémon HOME Judge scanning — PokAutPlus MVP

The existing **Pokémon HOME > Box Sorter Living Dex** now has an optional **Read IV Judge ratings (Dry Run only)** checkbox. Leave it disabled for the original behavior. The standalone Smart Collection Scanner remains available for read-only experiments, but the Living Dex panel is the primary workflow.

## Windows installation

Use the **C++ CI Serial Programs Windows Default** workflow on `pokautplus-mvp`. It builds the full desktop app and deploys its matching Qt runtime before uploading the full artifact. Download **Serial Programs (os=windows-2025 - compiler=default)**, not the standalone executable or Python driver artifact.

The fork is newer than 0.70.10. Extract the full build into a separate folder and keep the existing installation untouched. Back up your UserSettings folder before copying settings with both applications closed. No Pico reflashing is required by this feature itself. Hardware compatibility and settings migration have not yet been tested.

## First hardware test

1. Confirm HOME Premium and English UI. Connect your capture card and Pico as before.
2. Open the first configured Living Dex box, and select the familiar **Box Sorter Living Dex** panel.
3. Configure the Living Dex and reject box ranges as usual. Enable both **Dry Run** and **Read IV Judge ratings (Dry Run only)**.
4. Start scanning. The scanner uses the existing summary navigation, checks the Judge banner, presses Y up to twice if needed, and rechecks the view after R.
5. Inspect the `living_boxes_unsorted.json`, `reject_boxes_unsorted.json`, and corresponding sorted JSON exports. Dry Run calculates a plan without moving Pokémon.

The output stores six `judge_ratings`, `judge_complete`, natural `best_count`, and `hyper_trained_count`. Partial or unavailable scans have null counts. Language-of-origin is intentionally blank in Judge scans because the banner obscures that tag. Each rating is accepted only when at least two OCR preprocessing passes recognize the same valid label. This is an experimental English 16:9 layout; live OCR, transitions, slot identities and label types need hardware validation.

Judge scanning does not change the Living Dex selection or sorting rules. Actual category placement and selecting weaker ordinary copies versus stronger copies are future work.

## Build and package

The Windows Default workflow runs on pushes to `pokautplus-mvp` and can be dispatched manually. A manual packaging fallback also accepts a successful Windows Default run from this branch, but normal full artifacts should already include Qt. The separate PokAutPlus Python-native driver build remains available and is not the full SerialPrograms GUI.
