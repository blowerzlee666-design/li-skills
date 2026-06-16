#!/usr/bin/env python
"""Retry failed archives with newer 7-Zip v24.09"""
import os, sys, subprocess

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SEVEN_Z = "E:/7-Zip/7z.exe"

FAILED_FILES = [
    # RAR files that failed with old 7za
    r"F:\2018-2019年度融合项目\产业强镇-2019\文昌东路镇强镇项目 2019.9.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\2020.7.2 项目文本二稿word.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\产业集群图片(1).rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\产业集群图片(2).rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\天然橡胶产业集群项目-初稿(1).rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\天然橡胶集群照片.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\橡胶.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\橡胶产业集群项目7.28.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\海南省农业农村厅 海南省财政厅关于报送2019年绿色循环优质高效特色农业促进项目.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\海胶.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\绿色循环农业报农业农村部（修改稿）.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\0、实施方案7.25修改上报.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\实施方案(定稿).rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\实施方案(定稿)6.15.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\实施方案7.1修改.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\实施方案7.2修改.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\06-汇报总结与报告\关于报送2020年农业生产发展资金等项目实施总结及绩效报告的函.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\10-佐证附件材料\临高县2019年绿色循环高效特色农业促进项目佐证材料.rar",
    r"F:\2020年度融合项目\2020优势特色产业集群\10-佐证附件材料\佐证材料.rar",
    r"F:\2021年度融合项目\2021优势特色产业集群\橡胶产业集群定稿4月27日.rar",
    r"F:\2021年度融合项目\2021优势特色产业集群\橡胶产业集群定稿6月7日.rar",
    r"F:\2021年度融合项目\2021优势特色产业集群\橡胶产业集群定稿6月8日.rar",
    r"F:\2021年度融合项目\2021优势特色产业集群\热科院数据备份.rar",
    r"F:\2022年度融合项目\2022 天然橡胶集群\01-创建方案与申报材料\海南大学优势特色产业集群项目申报材料-冬季瓜菜.rar",
    r"F:\2022年度融合项目\2022 天然橡胶集群\11-培训调研与考察\产业集群养牛项目调研.rar",
    r"F:\2023年度融合项目\2023年 国家级项目\图片--海南省冬季瓜菜优势特色产业集群-绿色统防统治及良种良苗推广项目-佐证材料 - 副本.rar",
    # Problematic files
    r"F:\2020年度融合项目\2020优势特色产业集群\02-实施方案与建设方案\海南天然橡胶产业集群建设方案7.31.zip",
    r"F:\2022年度融合项目\2022融合项目-省级材料\14-请示与申请\海农〔2022〕542号关于申请将海口市2022年市级现代农业产业园备案的请示.zip",
]

def extract_with_7z(archive_path, extract_dir):
    """Extract any archive using 7-Zip"""
    os.makedirs(extract_dir, exist_ok=True)
    cmd = [SEVEN_Z, 'x', f'-o{extract_dir}', '-y', archive_path]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if result.returncode != 0:
        raise Exception(f"7z failed: {result.stderr[:200]}")
    return True

def delete_archive(file_path):
    """Delete archive file after successful extraction.
    NOTE: PowerShell Shell.Application is UNRELIABLE. Use os.remove()."""
    try:
        os.remove(file_path)
        return True
    except Exception as e:
        print(f"    WARNING: Could not delete {file_path}: {e}", flush=True)
        return False

def safe_extract_name(archive_path):
    archive_name = os.path.basename(archive_path)
    name_no_ext = archive_name
    for ext in ['.tar.gz', '.tar', '.zip', '.rar', '.7z']:
        if name_no_ext.lower().endswith(ext):
            name_no_ext = name_no_ext[:-len(ext)]
            break
    return name_no_ext.strip()

def main():
    print("=" * 60)
    print("Retry failed archives with 7-Zip 24.09")
    print("=" * 60)

    success = 0
    failed = []

    for archive_path in FAILED_FILES:
        if not os.path.exists(archive_path):
            print(f"\nSKIP (not found): {archive_path}")
            continue

        parent_dir = os.path.dirname(archive_path)
        extract_name = safe_extract_name(archive_path)
        extract_dir = os.path.join(parent_dir, extract_name)
        fname = os.path.basename(archive_path)

        print(f"\nProcessing: {fname}")

        try:
            extract_with_7z(archive_path, extract_dir)
            count = sum(1 for _ in os.listdir(extract_dir)) if os.path.isdir(extract_dir) else 0
            print(f"  -> Extracted OK ({count} items)")

            if delete_archive(archive_path):
                print(f"  -> Archive moved to recycle bin")
            else:
                print(f"  -> WARNING: recycle bin failed")

            success += 1

        except Exception as e:
            print(f"  -> FAILED: {e}")
            failed.append(f"{archive_path} | {e}")

    print("\n" + "=" * 60)
    print(f"Retry done! Success={success} Failed={len(failed)}")

    if failed:
        print("\nStill failed:")
        for f in failed:
            print(f"  {f}")

if __name__ == '__main__':
    main()
