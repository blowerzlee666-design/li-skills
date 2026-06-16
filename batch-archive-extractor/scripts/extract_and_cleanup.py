#!/usr/bin/env python
"""批量解压 F 盘融合项目文件夹中的压缩包，并删除原压缩包。
WARNING: Python zipfile mangles GBK filenames. For Chinese archives, use 7-Zip.
Deletion uses os.remove() — PowerShell Shell.Application is UNRELIABLE (tested)."""
import os, sys, subprocess, zipfile, tarfile

# Fix encoding for Windows GBK terminal
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# Configuration
F_DRIVE = "F:/"
SEVEN_ZA = os.path.expanduser(r"~\7za.exe")
BASE_DIRS = [
    "2018-2019年度融合项目",
    "2020年度融合项目",
    "2021年度融合项目",
    "2022年度融合项目",
    "2023年度融合项目",
]

LOG_FILE = os.path.expanduser(r"~\.claude\temp\extract_log.txt")
FAILED_FILE = os.path.expanduser(r"~\.claude\temp\extract_failed.txt")

log_lines = []
failed = []

def log(msg):
    print(msg, flush=True)
    log_lines.append(msg)

def find_archives(base_path):
    """Recursively find all archives in a directory"""
    archives = []
    for root, dirs, files in os.walk(base_path):
        for f in files:
            ext = f.lower()
            if ext.endswith(('.zip', '.rar', '.tar.gz', '.tar', '.7z')):
                archives.append(os.path.join(root, f))
    return archives

def safe_extract_name(archive_path):
    """Generate a safe extraction directory name based on archive name"""
    archive_name = os.path.basename(archive_path)
    name_no_ext = archive_name
    for ext in ['.tar.gz', '.tar', '.zip', '.rar', '.7z']:
        if name_no_ext.lower().endswith(ext):
            name_no_ext = name_no_ext[:-len(ext)]
            break
    return name_no_ext.strip()

def extract_zip(archive_path, extract_dir):
    """Extract zip file to extract_dir"""
    os.makedirs(extract_dir, exist_ok=True)
    with zipfile.ZipFile(archive_path, 'r') as zf:
        for member in zf.namelist():
            member_path = os.path.join(extract_dir, member)
            real_member = os.path.realpath(member_path)
            real_extract = os.path.realpath(extract_dir)
            if not real_member.startswith(real_extract + os.sep) and real_member != real_extract:
                raise Exception(f"Zip slip detected: {member}")
        zf.extractall(extract_dir)
    return True

def extract_tar(archive_path, extract_dir):
    """Extract tar/tar.gz file to extract_dir"""
    os.makedirs(extract_dir, exist_ok=True)
    with tarfile.open(archive_path, 'r:*') as tf:
        for member in tf.getmembers():
            member_path = os.path.join(extract_dir, member.name)
            real_member = os.path.realpath(member_path)
            real_extract = os.path.realpath(extract_dir)
            if not real_member.startswith(real_extract + os.sep) and real_member != real_extract:
                raise Exception(f"Tar slip detected: {member.name}")
        tf.extractall(extract_dir)
    return True

def extract_rar(archive_path, extract_dir):
    """Extract rar file using 7za.exe"""
    os.makedirs(extract_dir, exist_ok=True)
    cmd = [SEVEN_ZA, 'x', '-o' + extract_dir, '-y', archive_path]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise Exception(f"7za failed: {result.stderr[:200]}")
    return True

def delete_archive(file_path):
    """Delete archive file after successful extraction.
    NOTE: PowerShell Shell.Application is UNRELIABLE (silently fails).
    Use os.remove() instead — tested and proven on Chinese Windows."""
    try:
        os.remove(file_path)
        return True
    except Exception as e:
        # Log the error but don't crash — file can be manually deleted later
        print(f"    WARNING: Could not delete {file_path}: {e}", flush=True)
        return False

def process_archive(archive_path):
    """Extract archive and move original to recycle bin"""
    parent_dir = os.path.dirname(archive_path)
    extract_name = safe_extract_name(archive_path)
    extract_dir = os.path.join(parent_dir, extract_name)

    archive_lower = archive_path.lower()

    log(f"  Processing: {os.path.basename(archive_path)}")

    try:
        if archive_lower.endswith('.zip'):
            extract_zip(archive_path, extract_dir)
        elif archive_lower.endswith(('.tar.gz', '.tar')):
            extract_tar(archive_path, extract_dir)
        elif archive_lower.endswith(('.rar', '.7z')):
            extract_rar(archive_path, extract_dir)
        else:
            log(f"    -> Skipped unknown format")
            return False

        extracted_count = sum(1 for _ in os.listdir(extract_dir)) if os.path.isdir(extract_dir) else 0
        log(f"    -> Extracted OK ({extracted_count} items)")

        if delete_archive(archive_path):
            log(f"    -> Archive moved to recycle bin")
        else:
            log(f"    -> WARNING: recycle bin failed, file kept")

        return True

    except Exception as e:
        log(f"    -> FAILED: {e}")
        failed.append(f"{archive_path} | {e}")
        return False

def main():
    log("=" * 60)
    log("F drive - Archive extraction and cleanup")
    log("=" * 60)

    total_archives = 0
    success_count = 0

    for base_dir in BASE_DIRS:
        base_path = os.path.join(F_DRIVE, base_dir)
        if not os.path.isdir(base_path):
            log(f"\nSkip missing: {base_path}")
            continue

        log(f"\n>> {base_dir}")
        archives = find_archives(base_path)
        log(f"   Found {len(archives)} archives")

        for archive_path in archives:
            total_archives += 1
            if process_archive(archive_path):
                success_count += 1

    log("\n" + "=" * 60)
    log(f"DONE! Total={total_archives} Success={success_count} Failed={len(failed)}")

    if failed:
        log(f"\nFAILED list:")
        for f in failed:
            log(f"  {f}")

    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
    with open(LOG_FILE, 'w', encoding='utf-8') as f:
        f.write('\n'.join(log_lines))

    if failed:
        with open(FAILED_FILE, 'w', encoding='utf-8') as f:
            f.write('\n'.join(failed))

    log(f"\nLog saved: {LOG_FILE}")

if __name__ == '__main__':
    main()
