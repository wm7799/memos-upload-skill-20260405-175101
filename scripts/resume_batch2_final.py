#!/usr/bin/env python3
"""
批次2续传：从断点继续上传，确保不重复
"""

import os
import json
import time
import base64
import requests
from pathlib import Path

API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "base9342b8af-ccae-4f61-9e8d-8e680bdf5ee2"
NOTES_DIR = Path("/root/.openclaw/workspace/self-evolution/notes")
LOG_FILE = Path("/root/.openclaw/workspace/temp/kb-upload-log-batch2.jsonl")

headers = {"Authorization": f"Token {API_KEY}"}

def create_data_url(content):
    b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:text/markdown;base64,{b64}"

def upload(filepath, data_url):
    payload = {"knowledgebase_id": KB_ID, "file": [{"content": data_url, "name": filepath.name}]}
    try:
        resp = requests.post(f"{BASE_URL}/add/knowledgebase-file", headers={**headers, "Content-Type": "application/json"}, json=payload, timeout=30)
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

all_files = sorted(NOTES_DIR.glob("*.md"))
remaining = [f for f in all_files if str(f) not in uploaded]

total = len(all_files)
completed = len(uploaded)
remaining_count = len(remaining)

print(f"🚀 批次2续传 (self-evolution/notes)")
print(f"   总文件: {total}")
print(f"   已上传: {completed}")
print(f"   剩余: {remaining_count}")
print(f"   开始时间: {time.strftime('%H:%M:%S')}")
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
            print(f"[{idx}/{remaining_count}] ❌ 无法解码: {fp.name}")
            fail += 1
            continue

    data_url = create_data_url(content)
    result = upload(fp, data_url)

    if result["success"]:
        print(f"[{idx}/{remaining_count}] ✅ {fp.name}")
        success += 1
    else:
        print(f"[{idx}/{remaining_count}] ❌ {fp.name}: {result.get('error')}")
        fail += 1

    # 记录日志
    with open(LOG_FILE, 'a') as lf:
        json.dump({"file": str(fp), "success": result["success"], "file_id": result.get("file_id"), "error": result.get("error")}, lf, ensure_ascii=False)
        lf.write('\n')

    time.sleep(0.2)

print("=" * 60)
print(f"✅ 批次2完成！")
print(f"   成功: {success}/{remaining_count}")
print(f"   失败: {fail}")
print(f"   总计完成: {completed + success}/{total}")
