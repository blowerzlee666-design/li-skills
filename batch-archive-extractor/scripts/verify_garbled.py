import os, sys
sys.stdout.reconfigure(encoding='utf-8')

BASES = [
    r"F:\2018-2019年度融合项目",
    r"F:\2020年度融合项目",
    r"F:\2021年度融合项目",
    r"F:\2022年度融合项目",
    r"F:\2023年度融合项目",
]

def looks_garbled(name):
    """Broader detection: any char that shouldn't be in a Chinese filename"""
    for ch in name:
        cp = ord(ch)
        # Box drawing (U+2500-U+257F) — GBK→CP437 mojibake
        if 0x2500 <= cp <= 0x257F:
            return True, f"box-draw U+{cp:04X} '{ch}'"
        # Latin-1 supplement (U+00C0-U+00FF) excluding common symbols
        if 0x00C0 <= cp <= 0x00FF and ch not in '×÷·':
            # Allow ¡¿ª«»°´ but these are uncommon in normal Chinese filenames
            return True, f"latin-ext U+{cp:04X} '{ch}'"
        # Half-width katakana (U+FF65-U+FF9F) — another mojibake indicator
        if 0xFF65 <= cp <= 0xFF9F:
            return True, f"half-kana U+{cp:04X} '{ch}'"
        # Certain fullwidth forms that are wrong
        # Other suspicious ranges
        if 0x0400 <= cp <= 0x04FF:  # Cyrillic
            return True, f"cyrillic U+{cp:04X} '{ch}'"
        if 0x0370 <= cp <= 0x03FF:  # Greek
            return True, f"greek U+{cp:04X} '{ch}'"
        if 0x1E00 <= cp <= 0x1EFF:  # Latin Extended Additional
            return True, f"latin-ext-add U+{cp:04X} '{ch}'"
    return False, ""

# Also define: what DOES a valid Chinese filename look like?
def has_valid_chinese(name):
    """Check if name contains valid CJK characters"""
    for ch in name:
        cp = ord(ch)
        if (0x4E00 <= cp <= 0x9FFF) or (0x3400 <= cp <= 0x4DBF):
            return True
    return False

print("=" * 60)
print("COMPREHENSIVE GARBLED FILENAME AUDIT")
print("=" * 60)

total_dirs = 0
total_files = 0
garbled_dirs = []
garbled_files = []

for base in BASES:
    if not os.path.isdir(base):
        print(f"\nMISSING: {base}")
        continue
    for root, dirs, files in os.walk(base):
        for d in dirs:
            total_dirs += 1
            is_g, reason = looks_garbled(d)
            if is_g:
                garbled_dirs.append((os.path.join(root, d), reason))
        for f in files:
            total_files += 1
            is_g, reason = looks_garbled(f)
            if is_g:
                garbled_files.append((os.path.join(root, f), reason))

print(f"\nScanned: {total_dirs} directories, {total_files} files")
print(f"Garbled dirs: {len(garbled_dirs)}")
print(f"Garbled files: {len(garbled_files)}")

if garbled_dirs:
    print(f"\n!!! GARBLED DIRECTORIES ({len(garbled_dirs)}) !!!")
    for path, reason in garbled_dirs:
        name = os.path.basename(path)
        parent = os.path.dirname(path)
        print(f"  [{reason}] {name}")
        print(f"    in: {parent}")

if garbled_files:
    print(f"\n!!! GARBLED FILES ({len(garbled_files)}) !!!")
    for path, reason in garbled_files:
        name = os.path.basename(path)
        parent = os.path.dirname(path)
        print(f"  [{reason}] {name}")
        print(f"    in: {parent}")

if not garbled_dirs and not garbled_files:
    print("\n*** ALL CLEAN - No garbled filenames detected ***")

# Also spot-check: random sample of deepest directories
print(f"\n=== SPOT CHECK: deepest directories ===")
deepest = []
for base in BASES:
    if not os.path.isdir(base):
        continue
    for root, dirs, files in os.walk(base):
        depth = root.count(os.sep)
        for d in dirs:
            deepest.append((depth, os.path.join(root, d)))
deepest.sort(key=lambda x: x[0], reverse=True)

for _, path in deepest[:15]:
    name = os.path.basename(path)
    print(f"  depth={path.count(os.sep)}: {name}")
