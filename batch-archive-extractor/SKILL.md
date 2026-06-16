---
name: batch-archive-extractor
description: |
  Batch extract compressed archives (.zip, .rar, .tar.gz, .7z) from directory trees,
  handle nested archives recursively with convergence detection, fix garbled GBK
  filenames from Python zipfile extraction, delete processed archives, and deal
  with damaged/unrecognized files. Use this skill whenever the user asks to batch
  extract, unpack, unzip, or decompress files across many folders; clean up
  compressed files after extraction; reorganize document archives; handle nested
  compressed files; or fix garbled/mojibake filenames in extracted content. Also
  trigger when the user mentions "解压", "压缩包", "批量解压", "清理压缩包",
  "乱码文件名", "乱码修复", archive extraction, or garbled filenames.
compatibility: |
  Requires Python 3.8+ with zipfile/tarfile (built-in). For .rar support, 7-Zip
  v15.06+ is required (scripts auto-detect at common paths). On Windows, file
  deletion uses os.remove() — NOT PowerShell (tested and proven unreliable).
  GBK filename fix uses cp437→gbk encoding conversion.
---

# Batch Archive Extractor

Systematic workflow for recursively finding, extracting, cleaning up compressed
archives, and fixing encoding issues. Born from processing 300+ government
document archives across 5 fiscal years on a Chinese Windows system.

## CRITICAL: Read this first

Three hard-won lessons that must NOT be repeated:

1. **PowerShell `Shell.Application.InvokeVerb('delete')` is unreliable.**
   It silently fails on many systems. Use Python `os.remove()` instead.
   All scripts now use `os.remove()` for file deletion.

2. **Python `zipfile` mangles GBK-encoded filenames.**
   Archives created on Chinese Windows store filenames in GBK. Python's
   zipfile decodes them as CP437, producing mojibake like `╫⌠╓ñ` instead
   of `佐证`. Fix: re-extract with 7-Zip OR rename using
   `garbled_name.encode('cp437').decode('gbk')`.

3. **Single-pass nested extraction is not enough.**
   Archives can contain archives that contain archives (template recursion).
   Use convergence detection: if count doesn't decrease between rounds, stop.
   Run `deep_extract_loop.py` which loops until convergence.

## Workflow overview (5 phases)

### Phase 1: Scan and assess

Survey target directories — count archives by format:

```bash
find <dir> -type f \( -name "*.zip" -o -name "*.rar" -o -name "*.tar.gz" -o -name "*.7z" \) | wc -l
find <dir> -type f -name "*.zip" | wc -l
find <dir> -type f -name "*.rar" | wc -l
find <dir> -type f -name "*.tar.gz" | wc -l
```

Check available tools:
```bash
# 7-Zip (required for .rar)
ls "E:/7-Zip/7z.exe" 2>/dev/null || ls ~/7za.exe 2>/dev/null || which 7z
```

If 7-Zip is missing, install it:
```bash
winget install 7zip.7zip   # Windows
apt install p7zip-full     # Linux
```

### Phase 2: First-pass extraction

Use `scripts/extract_and_cleanup.py`. Each archive is extracted to a subfolder
named after the archive in the same directory. After successful extraction,
the archive is **deleted** via `os.remove()`.

**Configuration** (edit in-script):
- `BASE_DIRS`: target directories
- `SEVEN_Z`: path to 7-Zip binary
- `KEEP_PATTERNS`: filename patterns to skip

Run:
```bash
python scripts/extract_and_cleanup.py 2>&1 | tee phase2.log
```

### Phase 3: Retry failures

Some .rar files fail because old 7za.exe doesn't support RAR5 format.
Use `scripts/retry_failed.py` with 7-Zip 24.09+ (which handles RAR5).

Edit `FAILED_FILES` list based on Phase 2 log. The script uses 7-Zip which
also handles misnamed files (e.g., .zip that's actually .rar).

### Phase 4: Deep extraction with convergence

Use `scripts/deep_extract_loop.py`. This script loops until:
- Archive count reaches 0, OR
- Count doesn't decrease between rounds (template recursion detected)

**Key logic:** Extracts each archive to its parent directory (flat), deletes
the archive, rescans, and continues. Convergence check prevents infinite
loops from recursive template files.

### Phase 5: Garbled filename fix

If Chinese filenames show as box-drawing characters (╫⌠╓ñ, ║ú┐╤, etc.),
run `scripts/fix_garbled.py`. This detects and fixes GBK→CP437 mojibake.

**Detection:** Files/dirs containing chars in U+2500-U+257F (box-drawing)
or Latin-1 supplement (U+00C0-U+00FF) that look out of place.

**Fix:** `garbled_name.encode('cp437').decode('gbk')` → correct Chinese.

Run verify after fix:
```bash
python scripts/verify_garbled.py
```

## Tool requirements

| Tool | Required | Purpose |
|------|----------|---------|
| Python 3.8+ | Yes | zipfile, tarfile, os.remove |
| 7-Zip 15.06+ | Yes | .rar files (RAR5 format), GBK encoding |
| unzip | Optional | Fallback for .zip |
| tar | Optional | Fallback for .tar.gz |

## Script reference

| Script | Phase | Purpose |
|--------|-------|---------|
| `scripts/extract_and_cleanup.py` | 2 | First-pass extraction + delete |
| `scripts/retry_failed.py` | 3 | Retry with better 7-Zip |
| `scripts/deep_extract_loop.py` | 4 | Loop extraction until convergence |
| `scripts/fix_garbled.py` | 5 | Fix GBK→CP437 mojibake filenames |
| `scripts/verify_garbled.py` | 5 | Audit for remaining garbled names |

## Handling special cases

### Damaged/misnamed files
- `7za failed` → tool version issue, retry with newer 7-Zip
- `File is not a zip file` → extension doesn't match format, pass to 7-Zip
- `invalid stored block lengths` → genuinely corrupted, report to user
- `[WinError 5] Access denied` → file locked by another process, note for manual deletion

### Template recursion (convergence)
If extraction produces the same count of archives (e.g., 163 → 163 → 163),
these are structural template duplicates — identical files appearing in
multiple packages. Stop processing and report to user.

### GBK encoding in zip files
Python's `zipfile.extractall()` produces garbled names for GBK-encoded
archives. Two solutions:
1. Use 7-Zip for extraction instead (handles GBK natively)
2. Fix after extraction with `fix_garbled.py`

For new projects, prefer 7-Zip over Python zipfile to avoid this entirely.

## Post-extraction verification

```bash
# Check remaining archives
find <dir> -type f \( -name "*.zip" -o -name "*.rar" -o -name "*.tar.gz" \) | wc -l

# Check garbled filenames
python scripts/verify_garbled.py
```

A clean result: 0 archives, 0 garbled names (except intentionally kept files).
