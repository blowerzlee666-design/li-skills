#!/usr/bin/env python
"""Loop extraction until ZERO archives remain (handles deep nesting)"""
import os, sys, subprocess

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SEVEN_Z = "E:/7-Zip/7z.exe"
BASE_DIRS = [
    "F:/2018-2019年度融合项目",
    "F:/2020年度融合项目",
    "F:/2021年度融合项目",
    "F:/2022年度融合项目",
    "F:/2023年度融合项目",
]

# 要保留的文件（不处理）
KEEP_PATTERNS = [
    "海农〔2022〕542号",
]

def log(msg):
    print(msg, flush=True)

def find_archives(base_path):
    archives = []
    for root, dirs, files in os.walk(base_path):
        for f in files:
            ext = f.lower()
            if ext.endswith(('.zip', '.rar', '.tar.gz', '.tar', '.7z')):
                archives.append(os.path.join(root, f))
    return archives

def should_keep(file_path):
    for k in KEEP_PATTERNS:
        if k in file_path:
            return True
    return False

def extract_to_parent(archive_path):
    parent_dir = os.path.dirname(archive_path)
    cmd = [SEVEN_Z, 'x', f'-o{parent_dir}', '-y', archive_path]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise Exception(f"7z failed: {result.stderr[:200]}")

def delete_archive(file_path):
    """Delete archive file permanently. Called AFTER successful extraction."""
    try:
        os.remove(file_path)
        return not os.path.exists(file_path)
    except Exception as e:
        # Fallback: try move to temp then delete
        try:
            import tempfile, shutil
            tmp = os.path.join(tempfile.gettempdir(), os.path.basename(file_path))
            shutil.move(file_path, tmp)
            os.remove(tmp)
            return True
        except:
            return False

def count_all():
    total = 0
    for base in BASE_DIRS:
        if os.path.isdir(base):
            total += len(find_archives(base))
    return total

def main():
    log("=" * 60)
    log("Deep extraction loop - runs until 0 archives remain")
    log("=" * 60)

    round_num = 0
    prev_count = None
    MAX_ROUNDS = 10  # safety limit

    while round_num < MAX_ROUNDS:
        round_num += 1
        all_archives = []
        for base in BASE_DIRS:
            if os.path.isdir(base):
                all_archives.extend(find_archives(base))

        # Filter out files to keep
        to_process = [a for a in all_archives if not should_keep(a)]
        current_count = len(to_process)

        if current_count == 0:
            kept = len(all_archives)
            log(f"\nRound {round_num}: 0 archives to process ({kept} kept). DONE!")
            break

        # Convergence check: if count didn't decrease, we hit template recursion
        if prev_count is not None and current_count >= prev_count:
            log(f"\nRound {round_num}: {current_count} archives (was {prev_count})")
            log("CONVERGENCE: Count did NOT decrease - template recursion detected!")
            log("These are duplicate template zip files appearing at multiple depths.")
            log("Stopping to avoid infinite loop. Remaining files are structural duplicates.")
            break

        prev_count = current_count
        log(f"\n--- Round {round_num}: {current_count} archives ---")

        success = 0
        for i, archive_path in enumerate(to_process):
            fname = os.path.basename(archive_path)
            try:
                extract_to_parent(archive_path)
                if delete_archive(archive_path):
                    log(f"  [{i+1}/{current_count}] OK+DEL: {fname}")
                else:
                    log(f"  [{i+1}/{current_count}] OK (delete failed): {fname}")
                success += 1
            except Exception as e:
                log(f"  [{i+1}/{current_count}] FAIL: {fname} - {str(e)[:100]}")

        log(f"  Round {round_num} result: {success}/{current_count} success")

        if success == 0:
            log("No progress in this round - breaking")
            break

    # Final summary
    total = count_all()
    log(f"\nFinal archive count: {total}")
    if total > 0:
        log("Remaining files:")
        for base in BASE_DIRS:
            if os.path.isdir(base):
                remaining = find_archives(base)
                for r in remaining:
                    log(f"  {r}")

if __name__ == '__main__':
    main()
