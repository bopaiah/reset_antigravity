import argparse
import os
import shutil
import re
import sys
from pathlib import Path


def _next_available_path(path: Path) -> Path:
    """Return a non-existing path by appending an incrementing suffix if needed."""
    if not path.exists():
        return path

    # Keep the original requirement (`.md.bak`) as the base, then add a numeric suffix.
    i = 1
    while True:
        candidate = Path(str(path) + f".{i}")
        if not candidate.exists():
            return candidate
        i += 1


def rename_to_bak(file_path: Path) -> None:
    """Rename file to `<name>.bak` (e.g., `GEMINI.md` -> `GEMINI.md.bak`)."""
    bak_path = _next_available_path(Path(str(file_path) + ".bak"))
    file_path.rename(bak_path)
    print(f"Renamed: {file_path} -> {bak_path}")

def reset_antigravity_recursive(root_dir: Path = Path("."), clear_global: bool = True):
    # 1. Clear Global App Data (System Level)
    if clear_global:
        app_data = os.getenv('APPDATA')
        if app_data:
            ag_path = Path(app_data) / "Antigravity"
            targets = ["auth-tokens", "Cache", "Code Cache", "GPUCache"]

            print(f"--- Cleaning Global AppData ---")
            for target in targets:
                target_path = ag_path / target
                if target_path.exists():
                    try:
                        if target_path.is_dir():
                            shutil.rmtree(target_path)
                        else:
                            os.remove(target_path)
                        print(f"Successfully removed global: {target}")
                    except Exception as e:
                        print(f"Could not remove {target}: {e}")
        else:
            print("--- Skipping Global AppData (APPDATA not set) ---")
    else:
        print("--- Skipping Global AppData (disabled by flag) ---")

    # 2. Recursive Project Cleanup (Current Dir + Subfolders)
    root_dir = Path(root_dir)
    print(f"\n--- Searching for Project Metadata Files under: {root_dir.resolve()} ---")
    # NOTE: Matching is case-insensitive.
    md_files_to_backup = {"gemini.md", "claude.md"}
    files_to_remove = {".agent"}
    
    for root, dirs, files in os.walk(root_dir):
        # Patching .git/config if found in any sub-repo
        if ".git" in dirs:
            git_config_path = Path(root) / ".git" / "config"
            if git_config_path.exists():
                patch_git_config(git_config_path)

        # Backing up target .md files and removing .agent files
        for filename in files:
            filename_lc = filename.lower()
            file_path = Path(root) / filename

            if filename_lc in md_files_to_backup:
                try:
                    rename_to_bak(file_path)
                except Exception as e:
                    print(f"Error renaming {file_path} to .bak: {e}")
                continue

            if filename_lc in files_to_remove:
                try:
                    os.remove(file_path)
                    print(f"Removed: {file_path}")
                except Exception as e:
                    print(f"Error removing {file_path}: {e}")

def patch_git_config(config_path):
    try:
        with open(config_path, 'r') as f:
            content = f.read()
        
        # Removes worktreeConfig = true line
        new_content = re.sub(r'^\s*worktreeConfig\s*=\s*true\s*$', '', content, flags=re.MULTILINE)
        
        if content != new_content:
            with open(config_path, 'w') as f:
                f.write(new_content)
            print(f"Patched: {config_path}")
    except Exception as e:
        print(f"Failed to patch {config_path}: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=(
            "Recursively back up GEMINI/CLAUDE .md files (rename to .md.bak), delete .agent files, "
            "and patch any .git/config files (remove 'worktreeConfig = true')."
        )
    )
    parser.add_argument("--root", default=".", help="Root directory to scan (default: current directory)")
    # NOTE: argparse help strings use old-style `%` formatting, so percent signs must be escaped.
    parser.add_argument(
        "--skip-global",
        action="store_true",
        help="Skip cleaning %%APPDATA%%/Antigravity",
    )
    parser.add_argument("-y", "--yes", action="store_true", help="Proceed without confirmation prompt")
    args = parser.parse_args()

    if not args.yes:
        # Avoid crashing (EOFError) when run non-interactively.
        if not sys.stdin.isatty():
            print("Refusing to run without confirmation in non-interactive mode. Re-run with --yes.")
            raise SystemExit(2)

        confirm = input(
            "This will recursively BACKUP GEMINI/CLAUDE .md files (rename to .md.bak), DELETE .agent files, "
            "and patch ALL .git/configs found. Proceed? (y/n): "
        )
        if confirm.lower() != 'y':
            raise SystemExit(0)

    reset_antigravity_recursive(root_dir=Path(args.root), clear_global=not args.skip_global)
    print("\nRecursive reset complete.")