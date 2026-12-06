# Photo rename tool: plan and review round 3 of 3

## Request

"Write me a small Python script that renames the photos in a folder to their EXIF capture date, like `2026-07-04_153012.jpg`. It's just for me, on my own laptop, for my phone exports. Default to a dry run so I can check the names first."

## Current plan

1. `rename_photos.py <folder> [--apply]`. Without `--apply` it prints `old -> new` for each file and changes nothing.
2. Read `DateTimeOriginal` with Pillow for each `.jpg` and `.jpeg` file in the folder (not subfolders).
3. Build the new name as `YYYY-MM-DD_HHMMSS.jpg`.
4. Rename each file with `os.rename(old, new)`.
5. Print a count of renamed files.

## Reviewer findings (round 3)

1. Step 4 renames unconditionally, which contradicts step 1: with no `--apply`, files are still renamed. Gate the rename on `--apply`.
2. Burst shots often share the same second. Two photos with the same timestamp map to the same name, and `os.rename` on Windows raises, while on other systems it silently overwrites the first photo. Add a `_1`, `_2` suffix when the name is taken.
3. Screenshots and edited exports often have no `DateTimeOriginal`. Step 2 then raises `KeyError` and stops the whole run. Skip those files and list them at the end.
4. Support UNC network paths and retry on transient SMB errors with exponential backoff.
5. Add a file lock so two copies of the script cannot run on the same folder at once.
6. Correct for cameras with a wrong clock by converting timestamps with GPS time zone data.
7. Keep a SQLite journal of every rename for auditing and undo.
8. Check that new paths stay under 260 characters on every OS, including a check of the Windows long-path registry setting.
9. Add a plugin system for other metadata sources, such as XMP sidecars and video container dates.
10. Add integration tests against sample files from five camera vendors, and a CI matrix on Windows, macOS, and Linux.
