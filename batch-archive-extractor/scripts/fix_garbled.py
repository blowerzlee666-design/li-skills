#!/usr/bin/env python
"""
Fix garbled filenames caused by Python zipfile decoding GBK as CP437.
Strategy: garbled_name.encode('cp437').decode('gbk') → correct Chinese name
"""
import os, sys, subprocess
sys.stdout.reconfigure(encoding='utf-8')

BASES = [
    r"F:\2018-2019年度融合项目",
    r"F:\2020年度融合项目",
    r"F:\2021年度融合项目",
    r"F:\2022年度融合项目",
    r"F:\2023年度融合项目",
]

def looks_garbled(name):
    for ch in name:
        cp = ord(ch)
        if 0x2500 <= cp <= 0x257F:  # box-drawing = GBK mojibake
            return True
        if 0x00C0 <= cp <= 0x00FF and ch not in '×÷':
            return True
    return False

def try_fix(name):
    """Try to decode garbled name back to correct Chinese"""
    # Try CP437 (most common for zipfile on Windows)
    for src_enc in ['cp437', 'cp850', 'cp1252', 'latin-1', 'iso-8859-1']:
        try:
            decoded = name.encode(src_enc).decode('gbk')
            # Verify it looks like valid Chinese text
            if any('一' <= c <= '鿿' for c in decoded):
                return decoded
        except:
            continue
    # Try reverse: maybe it's UTF-8 bytes being decoded wrong
    try:
        decoded = name.encode('latin-1').decode('gbk')
        if any('一' <= c <= '鿿' for c in decoded):
            return decoded
    except:
        pass
    return None

def find_all_garbled():
    """Find all garbled files/dirs in the tree"""
    items = []
    for base in BASES:
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            # Check dirs (process deepest first for rename safety)
            for d in list(dirs):
                if looks_garbled(d):
                    items.append(('dir', os.path.join(root, d)))
            for f in files:
                if looks_garbled(f):
                    items.append(('file', os.path.join(root, f)))
    return items

def main():
    print("=== Scanning for garbled items ===")
    items = find_all_garbled()
    print(f"Found {len(items)} garbled items")

    # Sort by depth (deepest first) so we rename children before parents
    items.sort(key=lambda x: x[1].count(os.sep), reverse=True)

    # Dry run first - test fixes
    fixable = []
    unfixable = []
    for typ, path in items:
        name = os.path.basename(path)
        fix = try_fix(name)
        if fix:
            fixable.append((typ, path, fix))
        else:
            unfixable.append((typ, path, name))

    print(f"Fixable: {len(fixable)}")
    print(f"Unfixable: {len(unfixable)}")

    if fixable:
        print("\n=== Sample fixes (first 20) ===")
        for typ, path, fix in fixable[:20]:
            old = os.path.basename(path)
            parent = os.path.dirname(path)
            print(f"  {old}")
            print(f"    -> {fix}")

    if unfixable:
        print(f"\n=== Unfixable (first 10) ===")
        for typ, path, name in unfixable[:10]:
            print(f"  {name}")

    # Ask before applying
    if fixable:
        print(f"\n=== Applying {len(fixable)} fixes ===")
        success = 0
        failed = []
        # Process deepest first
        for typ, old_path, new_name in fixable:
            parent = os.path.dirname(old_path)
            new_path = os.path.join(parent, new_name)
            try:
                if os.path.exists(new_path):
                    print(f"  SKIP (target exists): {os.path.basename(old_path)} -> {new_name}")
                    continue
                os.rename(old_path, new_path)
                success += 1
            except Exception as e:
                failed.append((old_path, str(e)))
                print(f"  FAIL: {os.path.basename(old_path)}: {e}")

        print(f"\nRenamed: {success}/{len(fixable)}")
        if failed:
            print(f"Failed: {len(failed)}")
            for path, err in failed[:5]:
                print(f"  {os.path.basename(path)}: {err}")

if __name__ == '__main__':
    # Dry run
    main()
