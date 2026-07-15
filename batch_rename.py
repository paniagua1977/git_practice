#!/usr/bin/env python3
"""Batch file renaming tool with prefix, date, and suffix support."""

import os
import sys
import argparse
from datetime import datetime
from pathlib import Path

PICTURE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tiff", ".tif",
    ".webp", ".svg", ".ico", ".heic", ".heif", ".raw", ".cr2", ".nef",
}

TEXT_EXTENSIONS = {
    ".txt", ".md", ".csv", ".log", ".json", ".xml", ".yaml", ".yml",
    ".ini", ".cfg", ".conf", ".html", ".htm", ".css", ".js", ".py",
    ".rst", ".tex", ".rtf", ".tsv",
}

SUPPORTED_EXTENSIONS = PICTURE_EXTENSIONS | TEXT_EXTENSIONS


def get_files(folder, file_type):
    """Return sorted list of supported files in the folder."""
    folder = Path(folder)
    if not folder.is_dir():
        print(f"Error: '{folder}' is not a valid directory.")
        sys.exit(1)

    if file_type == "pictures":
        allowed = PICTURE_EXTENSIONS
    elif file_type == "text":
        allowed = TEXT_EXTENSIONS
    else:
        allowed = SUPPORTED_EXTENSIONS

    files = [
        f for f in sorted(folder.iterdir())
        if f.is_file() and f.suffix.lower() in allowed
    ]
    return files


def build_new_name(original, prefix, date_format, suffix, counter, pad_width):
    """Build the new filename from the components."""
    ext = original.suffix
    stem = original.stem

    parts = []
    if prefix:
        parts.append(prefix)
    if date_format:
        parts.append(datetime.now().strftime(date_format))
    parts.append(f"{counter:0{pad_width}d}")
    if suffix:
        parts.append(suffix)

    new_stem = "_".join(parts)
    return original.parent / (new_stem + ext)


def preview_renames(files, prefix, date_format, suffix, start, pad_width):
    """Show a preview table of old -> new names."""
    renames = []
    for i, f in enumerate(files):
        new_path = build_new_name(f, prefix, date_format, suffix, start + i, pad_width)
        renames.append((f, new_path))

    max_old = max(len(f.name) for f, _ in renames) if renames else 0
    print(f"\n{'Original':<{max_old + 2}} -> New Name")
    print("-" * (max_old + 40))
    for old, new in renames:
        print(f"{old.name:<{max_old + 2}} -> {new.name}")
    print()
    return renames


def execute_renames(renames):
    """Perform the actual file renames."""
    for old, new in renames:
        if new.exists():
            print(f"Skipped: '{new.name}' already exists.")
            continue
        old.rename(new)
        print(f"Renamed: {old.name} -> {new.name}")


def interactive_mode():
    """Run the renamer interactively with prompts."""
    folder = input("Enter folder path [.]: ").strip() or "."

    print("\nFile type filter:")
    print("  1. All (pictures + text)")
    print("  2. Pictures only")
    print("  3. Text files only")
    choice = input("Choose [1]: ").strip() or "1"
    file_type = {"1": "all", "2": "pictures", "3": "text"}.get(choice, "all")

    files = get_files(folder, file_type)
    if not files:
        print("No matching files found.")
        return

    print(f"\nFound {len(files)} file(s):")
    for f in files:
        print(f"  {f.name}")

    prefix = input("\nPrefix (leave blank for none): ").strip()
    print("\nDate format options:")
    print("  1. YYYY-MM-DD  (e.g. 2026-07-15)")
    print("  2. YYYYMMDD    (e.g. 20260715)")
    print("  3. DD-MM-YYYY  (e.g. 15-07-2026)")
    print("  4. None")
    date_choice = input("Choose [4]: ").strip() or "4"
    date_formats = {"1": "%Y-%m-%d", "2": "%Y%m%d", "3": "%d-%m-%Y", "4": ""}
    date_format = date_formats.get(date_choice, "")

    suffix = input("Suffix (leave blank for none): ").strip()

    start = input("Starting number [1]: ").strip()
    start = int(start) if start.isdigit() else 1

    pad_width = len(str(start + len(files) - 1))
    pad_width = max(pad_width, 2)

    renames = preview_renames(files, prefix, date_format, suffix, start, pad_width)

    confirm = input("Proceed with renaming? [y/N]: ").strip().lower()
    if confirm == "y":
        execute_renames(renames)
        print("Done!")
    else:
        print("Cancelled.")


def main():
    parser = argparse.ArgumentParser(
        description="Batch rename picture and text files with prefix, date, and suffix."
    )
    parser.add_argument("folder", nargs="?", help="Target folder (interactive if omitted)")
    parser.add_argument("-p", "--prefix", default="", help="Prefix for new filenames")
    parser.add_argument("-s", "--suffix", default="", help="Suffix for new filenames")
    parser.add_argument(
        "-d", "--date-format", default="",
        help="Date format string (e.g. %%Y-%%m-%%d). Use 'YYYY-MM-DD', 'YYYYMMDD', or 'DD-MM-YYYY' as shortcuts."
    )
    parser.add_argument(
        "-t", "--type", choices=["all", "pictures", "text"], default="all",
        help="File type filter (default: all)"
    )
    parser.add_argument("--start", type=int, default=1, help="Starting number (default: 1)")
    parser.add_argument("-y", "--yes", action="store_true", help="Skip confirmation prompt")

    args = parser.parse_args()

    if args.folder is None:
        interactive_mode()
        return

    shortcuts = {
        "YYYY-MM-DD": "%Y-%m-%d",
        "YYYYMMDD": "%Y%m%d",
        "DD-MM-YYYY": "%d-%m-%Y",
    }
    date_format = shortcuts.get(args.date_format, args.date_format)

    files = get_files(args.folder, args.type)
    if not files:
        print("No matching files found.")
        return

    pad_width = len(str(args.start + len(files) - 1))
    pad_width = max(pad_width, 2)

    renames = preview_renames(files, args.prefix, date_format, args.suffix, args.start, pad_width)

    if args.yes:
        execute_renames(renames)
        print("Done!")
    else:
        confirm = input("Proceed with renaming? [y/N]: ").strip().lower()
        if confirm == "y":
            execute_renames(renames)
            print("Done!")
        else:
            print("Cancelled.")


if __name__ == "__main__":
    main()
