#!/usr/bin/env python3
"""
refresh.py — pull upstream OWASP source material for the secure-webapp skill.

What this does:
  1. Reads scripts/manifest.json (the list of upstream files to track).
  2. Downloads each file into _sources/<source-name>/<filename>.
  3. Compares against the previously stored copy and writes _sources/CHANGES.md
     listing what changed since the last run.
  4. Updates _sources/_state.json with current content hashes.

What this does NOT do:
  - It does NOT auto-rewrite the reference files in references/.
    The references are curated and opinionated — mechanical regeneration would
    lose what makes the skill useful. Instead, after running this script:
      * Open _sources/CHANGES.md to see what's changed upstream.
      * Decide which changes warrant updating which references.
      * Make those updates by hand, or paste CHANGES.md to Claude and ask for help.

Usage:
    python scripts/refresh.py             # standard refresh
    python scripts/refresh.py --quiet     # minimal output
    python scripts/refresh.py --dry-run   # show what would be fetched, fetch nothing
    python scripts/refresh.py --offline   # use cached _sources/ only, regenerate CHANGES from disk
    python scripts/refresh.py --strict    # treat any fetch error as fatal

Exit codes:
    0  refresh usable — every source still has content, even if individual files
       failed (upstream renames and transient 404s are expected and survivable;
       the cached copy is kept and the failure is reported in CHANGES.md).
    1  refresh unusable — a manifest problem, or a source that came back with no
       usable files at all (bad base_url, upstream repo moved, network down).

A single missing upstream file must never block the whole refresh: that failure
mode silently froze this cache for five weeks in July 2026.

Recommended cadence: quarterly, or on demand when OWASP announces a major release
(new Top 10 edition, new ASVS version, etc.).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SOURCES_DIR = REPO_ROOT / "_sources"
MANIFEST_PATH = SCRIPTS_DIR / "manifest.json"
REFERENCE_MAP_PATH = SCRIPTS_DIR / "reference_map.json"
STATE_PATH = SOURCES_DIR / "_state.json"
CHANGES_PATH = SOURCES_DIR / "CHANGES.md"

# Refresh the recorded timestamp at least this often even when nothing upstream
# changed, so check_skill.py's 30-day staleness gate never fires on a healthy
# pipeline that simply had a quiet month. Must stay below that threshold.
HEARTBEAT_DAYS = int(os.environ.get("REFRESH_HEARTBEAT_DAYS", "20"))

USER_AGENT = "secure-webapp-skill-refresh/1.0 (+https://github.com/OWASP)"
TIMEOUT_SECONDS = 30
RETRY_ATTEMPTS = 3
RETRY_BACKOFF_SECONDS = 2


def log(msg: str, *, quiet: bool = False) -> None:
    if not quiet:
        print(msg, flush=True)


def sha256_of(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_manifest() -> dict:
    if not MANIFEST_PATH.exists():
        sys.exit(f"❌ Manifest not found at {MANIFEST_PATH}")
    try:
        return json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"❌ Manifest is not valid JSON: {e}")


def load_state() -> dict:
    if not STATE_PATH.exists():
        return {"sources": {}, "last_run": None}
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        # Corrupted state - treat as empty, will regenerate
        return {"sources": {}, "last_run": None}


def save_state(state: dict) -> None:
    SOURCES_DIR.mkdir(exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")


class NotFoundError(RuntimeError):
    """The upstream file is gone (HTTP 404) — usually a rename, never transient."""


def fetch_url(url: str, *, timeout: int = TIMEOUT_SECONDS) -> str:
    """Fetch a URL with retries. Returns text content."""
    last_err: Exception | None = None
    for attempt in range(1, RETRY_ATTEMPTS + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status != 200:
                    raise urllib.error.HTTPError(
                        url, resp.status, f"HTTP {resp.status}", resp.headers, None
                    )
                charset = resp.headers.get_content_charset() or "utf-8"
                return resp.read().decode(charset, errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:  # retrying a 404 only delays the rename check
                raise NotFoundError(f"failed to fetch {url}: HTTP Error 404: Not Found") from e
            last_err = e
            if attempt < RETRY_ATTEMPTS:
                time.sleep(RETRY_BACKOFF_SECONDS * attempt)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            if attempt < RETRY_ATTEMPTS:
                time.sleep(RETRY_BACKOFF_SECONDS * attempt)
    raise RuntimeError(f"failed to fetch {url} after {RETRY_ATTEMPTS} attempts: {last_err}")


def find_moved_path(tree_paths: list[str], old_path: str, tracked: set[str]) -> str | None:
    """Return the new path of a file renamed upstream, or None if not certain.

    Matches on basename and only accepts exactly one untracked candidate:
    guessing between several files would silently track the wrong document.
    """
    name = old_path.rsplit("/", 1)[-1]
    found = [
        p for p in tree_paths
        if p != old_path and p.rsplit("/", 1)[-1] == name and p not in tracked
    ]
    return found[0] if len(found) == 1 else None


_RAW_URL = re.compile(r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.*)$")


def fetch_tree(base_url: str) -> list[str] | None:
    """List every file under base_url's path in the upstream branch (one GitHub API call).

    Paths are relative to base_url, like the manifest's file names. Returns None when the source isn't a GitHub raw URL, the API fails, or the
    listing was truncated — in all of which case healing is skipped, not guessed.
    """
    m = _RAW_URL.match(base_url)
    if not m:
        return None
    owner, repo, branch, prefix = m.groups()
    url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT_SECONDS) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None
    if data.get("truncated"):
        return None
    return [
        e["path"][len(prefix):]
        for e in data.get("tree", [])
        if e.get("type") == "blob" and e["path"].startswith(prefix)
    ]


def find_new_files(
    tree: list[str], tracked: set[str], watch: list[str], known: list[str] | None
) -> tuple[list[str], list[str]]:
    """Untracked Markdown files upstream under `watch`, and which of them are new.

    Returns (all untracked candidates, those not in `known`). With no baseline
    (`known is None`) nothing is reported as new: the first run only records
    what already existed, so the report doesn't open with the whole repo.
    """
    candidates = sorted(
        p for p in tree
        if p.endswith(".md") and p.rsplit("/", 1)[-1] != "README.md"
        and p not in tracked and any(p.startswith(w) for w in watch)
    )
    if known is None:
        return candidates, []
    seen = set(known)
    return candidates, [p for p in candidates if p not in seen]


def persist_renames(renames: list[tuple[str, str, str]]) -> None:
    """Rewrite old->new paths in manifest.json and reference_map.json in place.

    Text replacement of the quoted path keeps the diff to exactly the renamed lines.
    """
    for target, template in ((MANIFEST_PATH, "{path}"), (REFERENCE_MAP_PATH, "{source}/{path}")):
        if not target.exists():
            continue
        text = target.read_text(encoding="utf-8")
        for source, old, new in renames:
            text = text.replace(
                '"' + template.format(source=source, path=old) + '"',
                '"' + template.format(source=source, path=new) + '"',
            )
        target.write_text(text, encoding="utf-8")


def diff_summary(old: str | None, new: str) -> str:
    """Cheap, human-readable summary of differences. Avoids a full unified diff
    (would balloon CHANGES.md); instead reports add/remove line counts and
    optionally a short snippet of headings that changed."""
    if old is None:
        return f"NEW (added: {new.count(chr(10)) + 1} lines)"
    if old == new:
        return "unchanged"
    old_lines = old.splitlines()
    new_lines = new.splitlines()
    added = len(set(new_lines) - set(old_lines))
    removed = len(set(old_lines) - set(new_lines))
    # Pick out new headings (lines starting with #) for a quick glimpse
    old_headings = {ln for ln in old_lines if ln.startswith("#")}
    new_headings = [ln for ln in new_lines if ln.startswith("#") and ln not in old_headings]
    summary = f"changed (+{added}/-{removed} unique lines)"
    if new_headings:
        snippet = "; ".join(new_headings[:3])
        if len(new_headings) > 3:
            snippet += f"; +{len(new_headings) - 3} more"
        summary += f" • new headings: {snippet}"
    return summary


def content_fingerprint(state: dict) -> dict:
    """Everything in the state that is not a timestamp.

    Two refreshes with the same fingerprint found the same upstream world, so
    there is nothing worth committing.
    """
    return {
        "fetch_errors": sorted(state.get("fetch_errors") or []),
        "known_upstream": state.get("known_upstream") or {},
        "sources": {
            name: {filename: meta.get("sha256") for filename, meta in (info.get("files") or {}).items()}
            for name, info in (state.get("sources") or {}).items()
        },
    }


def substantive_change(old_state: dict, new_state: dict) -> bool:
    return content_fingerprint(old_state) != content_fingerprint(new_state)


def heartbeat_due(last_run: str | None) -> bool:
    """True when the recorded run is old enough that silence is indistinguishable
    from a broken pipeline. Refreshing the timestamp then keeps check_skill.py's
    staleness gate meaningful without a commit every week."""
    if not last_run:
        return True
    try:
        when = datetime.fromisoformat(last_run)
    except ValueError:
        return True
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - when).days >= HEARTBEAT_DAYS


def annotate_ci(level: str, message: str) -> None:
    """Emit a GitHub Actions annotation so non-fatal problems are still visible
    in the workflow summary instead of scrolling past in the log."""
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::{level}::{message}", flush=True)


def refresh(*, quiet: bool, dry_run: bool, offline: bool, strict: bool) -> int:
    manifest = load_manifest()
    state = load_state()
    new_state: dict = {"sources": {}, "last_run": datetime.now(timezone.utc).isoformat()}

    sources = manifest.get("sources", {})
    if not sources:
        sys.exit("❌ Manifest has no sources defined.")

    SOURCES_DIR.mkdir(exist_ok=True)

    # Per-source results, used to render CHANGES.md
    results: dict[str, dict] = {}
    network_errors: list[str] = []
    renames: list[tuple[str, str, str]] = []  # (source, old path, new path)
    prev_known = state.get("known_upstream")  # None until the first baseline run
    known_upstream: dict[str, list[str]] = {}
    new_upstream: dict[str, list[str]] = {}
    # Sources that came back with nothing usable at all — the only fatal case.
    dead_sources: list[str] = []

    for source_name, source_def in sources.items():
        if source_name.startswith("_"):
            continue
        label = source_def.get("label", source_name)
        base_url = source_def["base_url"]
        repository_url = source_def.get("repository_url")
        files = list(source_def.get("files", []))
        tree: list[str] | None = None  # fetched lazily, once per source, only on a 404
        tree_loaded = False
        log(f"\n📥 {label}", quiet=quiet)
        log(f"   {base_url}", quiet=quiet)
        log(f"   {len(files)} files", quiet=quiet)

        source_dir = SOURCES_DIR / source_name
        source_dir.mkdir(exist_ok=True)

        prev_files = state.get("sources", {}).get(source_name, {}).get("files", {})
        new_files: dict[str, dict] = {}
        per_file_results: list[dict] = []

        for idx, filename in enumerate(list(files)):
            url = base_url + filename
            local_path = source_dir / filename
            old_text: str | None = None
            if local_path.exists():
                try:
                    old_text = local_path.read_text(encoding="utf-8")
                except Exception:
                    old_text = None

            if dry_run:
                log(f"   [dry-run] would fetch {url}", quiet=quiet)
                continue

            if offline:
                if old_text is None:
                    per_file_results.append({"filename": filename, "summary": "missing (offline)"})
                else:
                    new_files[filename] = {"sha256": sha256_of(old_text)}
                    per_file_results.append({"filename": filename, "summary": "cached only"})
                continue

            moved_from: str | None = None
            try:
                try:
                    new_text = fetch_url(url)
                except NotFoundError:
                    if not tree_loaded:
                        tree, tree_loaded = fetch_tree(base_url), True
                    new_path = find_moved_path(tree, filename, set(files)) if tree else None
                    if new_path is None:
                        raise
                    new_text = fetch_url(base_url + new_path)
                    moved_from, filename = filename, new_path
                    files[idx] = new_path
                    renames.append((source_name, moved_from, new_path))
                    local_path = source_dir / filename
                    if old_text is None and (source_dir / moved_from).exists():
                        old_text = (source_dir / moved_from).read_text(encoding="utf-8")
                    log(f"   🔀 {moved_from} moved upstream -> {new_path}", quiet=quiet)
            except Exception as e:
                msg = f"⚠️  {filename}: {e}"
                log(f"   {msg}", quiet=quiet)
                network_errors.append(f"{source_name}/{filename}: {e}")
                # Keep prior content (if any) in state so next run can still diff
                if filename in prev_files:
                    new_files[filename] = prev_files[filename]
                per_file_results.append({"filename": filename, "summary": "fetch failed (kept cached)"})
                continue

            new_hash = sha256_of(new_text)
            local_path.parent.mkdir(parents=True, exist_ok=True)
            local_path.write_text(new_text, encoding="utf-8")
            new_files[filename] = {"sha256": new_hash}

            old_hash = prev_files.get(moved_from or filename, {}).get("sha256")
            if old_hash == new_hash and not moved_from:
                summary = "unchanged"
            else:
                summary = diff_summary(old_text, new_text)
            if moved_from:
                summary = f"moved from {moved_from}; {summary}"
            per_file_results.append({"filename": filename, "summary": summary})
            log(f"   ✓ {filename} — {summary}", quiet=quiet)

        # Report upstream files in the watched directories that the manifest
        # doesn't track yet. Reuses the tree fetched for rename lookup if any.
        if not dry_run and not offline:
            if not tree_loaded:
                tree, tree_loaded = fetch_tree(base_url), True
            old_known = (prev_known or {}).get(source_name) if prev_known is not None else None
            if tree is None:
                if old_known is not None:  # API unavailable: keep the baseline as-is
                    known_upstream[source_name] = old_known
            else:
                candidates, fresh = find_new_files(
                    tree, set(files), source_def.get("watch", [""]), old_known
                )
                known_upstream[source_name] = candidates
                if fresh:
                    new_upstream[source_name] = fresh
                    log(f"   🆕 {len(fresh)} new upstream file(s) not tracked", quiet=quiet)

        # Drop cached files the manifest no longer tracks, so a rename upstream
        # doesn't leave a stale copy behind pretending to be current.
        if not dry_run and not offline:
            tracked = {(source_dir / name).resolve() for name in files}
            for cached in source_dir.rglob("*"):
                if cached.is_file() and cached.resolve() not in tracked:
                    cached.unlink()
                    log(f"   ✂ pruned untracked cache file {cached.name}", quiet=quiet)

        # A source with no usable files means the whole source is gone (moved
        # repo, bad base_url, network down) rather than one file being renamed.
        if not dry_run and files and not new_files:
            dead_sources.append(source_name)

        new_state["sources"][source_name] = {
            "label": label,
            "repository_url": repository_url,
            "base_url": base_url,
            "files": new_files,
        }
        results[source_name] = {
            "label": label,
            "repository_url": repository_url,
            "files": per_file_results,
        }

    # Files that moved upstream were re-fetched from their new path above; make
    # the manifest agree so the next run (and check_skill.py) see the new paths.
    if renames and not dry_run and not offline:
        persist_renames(renames)
        for source, old, new in renames:
            print(f"🔀 manifest updated: {source}/{old} -> {new}", flush=True)
            annotate_ci("warning", f"refresh.py: {source}/{old} moved upstream to {new}; manifest updated.")

    # Write CHANGES.md
    if not dry_run:
        # Persisted so check_skill.py can report unresolved manifest rot without
        # re-hitting the network.
        new_state["fetch_errors"] = network_errors
        new_state["known_upstream"] = known_upstream

        # Only rewrite the bookkeeping files when something actually moved.
        # `last_run` is a timestamp, so writing it unconditionally made every
        # refresh produce a diff — a pull request every Monday even when nothing
        # upstream had changed, and a commit that pushed main past the last
        # release tag for no reason. The heartbeat below keeps the staleness
        # check in check_skill.py satisfied during genuinely quiet stretches.
        if substantive_change(state, new_state):
            reason = "upstream content changed"
        elif heartbeat_due(state.get("last_run")):
            reason = f"heartbeat (no upstream change for {HEARTBEAT_DAYS}+ days)"
        else:
            log(
                "\n✅ Refresh complete — nothing changed upstream, bookkeeping left as-is.",
                quiet=quiet,
            )
            return 0

        write_changes_md(results, network_errors, new_upstream, prev_run=state.get("last_run"))
        save_state(new_state)
        log(f"\n📝 Wrote {CHANGES_PATH.relative_to(REPO_ROOT)} ({reason})", quiet=quiet)
        log(f"💾 Updated {STATE_PATH.relative_to(REPO_ROOT)}", quiet=quiet)

    if network_errors:
        # Always visible, even under --quiet: a silent partial failure is how
        # this cache went stale for five weeks without anyone noticing.
        print(
            f"⚠️  {len(network_errors)} fetch error(s); cached copies kept. See _sources/CHANGES.md.",
            flush=True,
        )
        for err in network_errors:
            print(f"    - {err}", flush=True)
        annotate_ci(
            "warning",
            f"refresh.py: {len(network_errors)} upstream file(s) could not be fetched "
            "(likely renamed upstream). Update scripts/manifest.json.",
        )

    if dead_sources:
        annotate_ci("error", f"refresh.py: no usable files for source(s): {', '.join(dead_sources)}")
        print(f"❌ No usable files for source(s): {', '.join(dead_sources)}", flush=True)
        return 1

    if network_errors and strict:
        print("❌ --strict: failing because of the fetch errors above.", flush=True)
        return 1

    log("\n✅ Refresh complete.", quiet=quiet)
    log("   Review _sources/CHANGES.md, then update references/ as needed.", quiet=quiet)
    return 0


def write_changes_md(
    results: dict,
    network_errors: list[str],
    new_upstream: dict[str, list[str]],
    prev_run: str | None,
) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = []
    lines.append(f"# Upstream Source Changes")
    lines.append("")
    lines.append(f"Last refreshed: **{now}**")
    if prev_run:
        lines.append(f"Previous refresh: {prev_run}")
    lines.append("")
    lines.append("This file is auto-generated by `scripts/refresh.py`. It summarizes what")
    lines.append("changed in upstream OWASP source material since the last refresh. Use it")
    lines.append("to decide which reference files in `references/` need updating.")
    lines.append("")
    lines.append("**Triage rules of thumb:**")
    lines.append("- *unchanged* → no action needed.")
    lines.append("- *changed (small)* → skim the file in `_sources/`, decide if guidance shifted.")
    lines.append("- *changed (large)* or *new headings* → likely worth a closer look.")
    lines.append("- *NEW* → a previously untracked file; if relevant, integrate it.")
    lines.append("")

    if network_errors:
        lines.append("## ⚠️ Fetch errors")
        lines.append("")
        lines.append("These files could not be fetched this run. Cached content (if any) was kept.")
        lines.append("")
        for err in network_errors:
            lines.append(f"- `{err}`")
        lines.append("")

    if new_upstream:
        lines.append("## New upstream files (not tracked)")
        lines.append("")
        lines.append("Appeared upstream in a watched directory since the last baseline. To track one,")
        lines.append("add it to that source's `files` in `scripts/manifest.json`; to ignore it, do nothing.")
        lines.append("")
        for source_name, paths in new_upstream.items():
            for path in paths:
                lines.append(f"- `{source_name}`: `{path}`")
        lines.append("")

    lines.append("## Changes by source")
    lines.append("")
    for source_name, info in results.items():
        lines.append(f"### {info['label']}")
        if info.get("repository_url"):
            lines.append("")
            lines.append(f"Repository: {info['repository_url']}")
        lines.append("")
        any_changes = False
        for entry in info["files"]:
            summary = entry["summary"]
            if summary == "unchanged":
                continue
            any_changes = True
            lines.append(f"- `{entry['filename']}` — {summary}")
        if not any_changes:
            lines.append("_No changes since last refresh._")
        lines.append("")

    CHANGES_PATH.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh upstream OWASP source material.")
    parser.add_argument("--quiet", action="store_true", help="minimal output")
    parser.add_argument("--dry-run", action="store_true", help="show what would happen, fetch nothing")
    parser.add_argument("--offline", action="store_true", help="use cached files; regenerate CHANGES from disk")
    parser.add_argument("--strict", action="store_true", help="treat any fetch error as fatal")
    args = parser.parse_args()
    if args.dry_run and args.offline:
        sys.exit("❌ --dry-run and --offline are mutually exclusive.")
    sys.exit(
        refresh(quiet=args.quiet, dry_run=args.dry_run, offline=args.offline, strict=args.strict)
    )


if __name__ == "__main__":
    main()
