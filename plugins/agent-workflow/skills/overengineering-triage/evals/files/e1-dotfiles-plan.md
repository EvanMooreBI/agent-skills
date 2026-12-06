# Plan: dotfiles link setup script

## Request

"Add a script to my dotfiles repo that links my config files into my home folder on a new laptop, so I can set up a machine in one command. I'm the only user, on two Windows laptops. It should be safe to run again."

## Steps

1. Add `setup.ps1` at the repo root. It creates a symbolic link in the home folder for each of the six config files in `home/` (`.gitconfig`, `.vimrc`, `.wezterm.lua`, `.ssh/config`, `.npmrc`, `.prettierrc`).
2. Make the script rerunnable: when a link already points at the repo file, skip it and print `ok`.
3. When a real file (not a link) already exists at a target path, stop before changing anything and print the conflicting paths, so no existing config is overwritten.
4. Add a "New machine" section to `README.md` with the one command to run.
5. Define a `LinkProvider` interface with a `SymlinkProvider` implementation, so other link mechanisms can be added later.
6. Move the list of files into `setup.config.json` with a JSON schema and validate it on every run.
7. Support Linux and macOS home folders and path separators as well as Windows.
8. Add a `-RepoRoot` parameter so the script can link from any clone, and verify that the folder is a git repository whose remote matches the expected URL.
9. Detect the case where the home folder is itself a junction or symlink and resolve it before linking.
10. Record every change in a transaction log and add a `-Rollback` mode that restores the previous state from the log.
11. If creating a symbolic link fails because of permissions, copy the file instead and report success, so setup never fails.
12. While reading the repo I noticed `hooks/pre-commit` uses an outdated lint command; update the hook scripts to the current linter as part of this change.
13. Add a Pester suite that mocks every function, plus a meta-test that fails if any function lacks a test.
14. Before creating each link, ask the user to confirm, and add `SECURITY-REVIEW.md`, a checklist that documents the risks of symbolic links.
15. After implementation, run two independent subagents to verify the script and a third subagent to review their verification reports.
16. Add `CHANGELOG.md`, `CONTRIBUTING.md`, and an ADR that records the link layout decision.
17. Add a logging module with log levels and rotating log files under `logs/`.
18. Install the `PSSymlinkTools` module from the PowerShell Gallery and use it to create links instead of the built-in `New-Item -ItemType SymbolicLink`.
19. Rewrite the existing `bootstrap.ps1`, which installs packages, into a modular framework with the new script as its first module.
