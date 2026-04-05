#!/usr/bin/env python3
"""
检测并报告批次1中的重复上传文件
"""

import json
from collections import defaultdict

log_file = "/root/.openclaw/workspace/temp/kb-upload-log.jsonl"

# 收集文件路径到 file_id 的映射
file_to_ids = defaultdict(list)

with open(log_file, 'r') as f:
    for line in f:
        try:
            entry = json.loads(line)
            if entry.get("success") and "file" in entry and "file_id" in entry:
                file_to_ids[entry["file"]].append(entry["file_id"])
        except:
            continue

# 找出重复的文件
duplicates = {f: ids for f, ids in file_to_ids.items() if len(ids) > 1}

print(f"总成功记录: {len(file_to_ids)}")
print(f"唯一文件: {len(file_to_ids) - len(duplicates)}")
print(f"重复文件数: {len(duplicates)}")
print(f"多余文件数: {sum(len(ids)-1 for ids in duplicates.values())}")

if duplicates:
    print("\n重复文件详情:")
    for filepath, ids in duplicates.items():
        filename = filepath.split('/')[-1]
        print(f"  {filename}: {len(ids)} 次上传")
        for file_id in ids:
            print(f"    - file_id: {file_id}")

    # 生成待删除的 file_id 列表（保留第一个，删除后续重复）
    to_delete = []
    for filepath, ids in duplicates.items():
        # 保留第一个，删除其余的
        to_delete.extend(ids[1:])

    print(f"\n需要删除的重复文件数: {len(to_delete)}")
    print("删除的 file_id 列表:")
    for fid in to_delete:
        print(f"  {fid}")

    # 保存到文件
    with open("/root/.openclaw/workspace/temp/duplicate_file_ids.txt", "w") as f:
        for fid in to_delete:
            f.write(fid + "\n")
    print(f"\n已保存到: /root/.openclaw/workspace/temp/duplicate_file_ids.txt")
else:
    print("✅ 未发现重复文件")
