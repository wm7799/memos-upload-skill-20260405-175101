#!/usr/bin/env python3
"""
批次4续传：从断点继续上传到新知识库
"""

import os
import json
import time
import base64
import requests
from pathlib import Path

API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
NEW_KB_ID = "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5"
LOG_FILE = Path("/root/.openclaw/workspace/temp/kb-reupload-new.jsonl")

headers = {"Authorization": f"Token {API_KEY}"}

def create_data_url(content):
    b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:text/markdown;base64,{b64}"

def upload(filepath, data_url):
    payload = {"knowledgebase_id": NEW_KB_ID, "file": [{"content": data_url, "name": filepath.name}]}
    try:
        resp = requests.post(f"{BASE_URL}/add/knowledgebase-file",
                           headers={**headers, "Content-Type": "application/json"},
                           json=payload,
                           timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                file_id = data.get("data", [{}])[0].get("id")
                return {"success": True, "file_id": file_id}
        return {"success": False, "error": f"HTTP {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# 加载已上传的文件集合
uploaded = set()
if LOG_FILE.exists():
    with open(LOG_FILE, 'r') as f:
        for line in f:
            try:
                entry = json.loads(line)
                if entry.get("success"):
                    uploaded.add(entry["file"])
            except:
                pass

# 收集所有唯一文件（转换为 Path 对象）
all_files = set()
for logfile in ["/root/.openclaw/workspace/temp/kb-upload-log.jsonl",
                "/root/.openclaw/workspace/temp/kb-upload-log-batch2.jsonl",
                "/root/.openclaw/workspace/temp/kb-upload-log-batch3.jsonl"]:
    if os.path.exists(logfile):
        with open(logfile, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    if entry.get("success"):
                        all_files.add(entry["file"])
                except:
                    pass

all_files = set(Path(f) for f in all_files)
uploaded = set(Path(f) for f in uploaded)
remaining = sorted(all_files - uploaded)

total = len(all_files)
completed = len(uploaded)
remaining_count = len(remaining)

print(f"🚀 批次4续传（新知识库）")
print(f"   知识库 ID: {NEW_KB_ID}")
print(f"   总文件: {total}")
print(f"   已上传: {completed}")
print(f"   剩余: {remaining_count}")
print(f"   开始: {time.strftime('%H:%M:%S')}")
print("=" * 60)

success = 0
fail = 0

for idx, fp in enumerate(remaining, 1):
    try:
        with open(fp, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        for enc in ['gbk', 'gb2312', 'latin-1']:
            try:
                with open(fp, 'r', encoding=enc) as f:
                    content = f.read()
                break
            except:
                continue
        else:
            print(f"[{idx:04d}/{remaining_count}] ❌ 无法解码: {fp.name}")
            fail += 1
            continue

    data_url = create_data_url(content)
    result = upload(fp, data_url)

    if result["success"]:
        print(f"[{idx:04d}/{remaining_count}] ✅ {fp.name}")
        success += 1
    else:
        print(f"[{idx:04d}/{remaining_count}] ❌ {fp.name}: {result.get('error')}")
        fail += 1

    with open(LOG_FILE, 'a') as lf:
        json.dump({"file": str(fp), "success": result["success"], "file_id": result.get("file_id"), "error": result.get("error")}, lf, ensure_ascii=False)
        lf.write('\n')

    time.sleep(0.2)

print("=" * 60)
print(f"✅ 批次4完成！")
print(f"   成功: {success}/{remaining_count}")
print(f"   失败: {fail}")
print(f"   总计: {completed + success}/{total}")
print(f"   新知识库 ID: {NEW_KB_ID}")
