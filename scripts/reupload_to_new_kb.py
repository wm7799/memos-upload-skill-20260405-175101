#!/usr/bin/env python3
"""
创建新知识库并重新上传所有学习笔记
"""

import os
import json
import time
import base64
import requests
from pathlib import Path
from datetime import datetime

API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"

headers = {"Authorization": f"Token {API_KEY}", "Content-Type": "application/json"}

print("🚀 开始创建新知识库...")

# 1. 创建新知识库
kb_name = f"学习笔记-{datetime.now().strftime('%Y-%m-%d')}"
kb_desc = "OpenClaw 自主学习笔记集合（2026年4月5日重传）"

create_payload = {
    "name": kb_name,
    "description": kb_desc,
    "visibility": "PRIVATE"
}

try:
    resp = requests.post(f"{BASE_URL}/add/knowledgebase", headers=headers, json=create_payload, timeout=30)
    if resp.status_code == 200:
        data = resp.json()
        if data.get("code") == 0:
            new_kb_id = data.get("data", {}).get("id")
            print(f"✅ 知识库创建成功！")
            print(f"   名称: {kb_name}")
            print(f"   ID: {new_kb_id}")
        else:
            print(f"❌ 创建失败: {data.get('message')}")
            # 尝试使用用户提供的新 ID
            new_kb_id = "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5"
            print(f"   使用用户提供的 ID: {new_kb_id}")
    else:
        print(f"❌ HTTP {resp.status_code}")
        new_kb_id = "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5"
        print(f"   使用用户提供的 ID: {new_kb_id}")
except Exception as e:
    print(f"❌ 异常: {e}")
    new_kb_id = "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5"
    print(f"   使用用户提供的 ID: {new_kb_id}")

print(f"\n📦 将使用知识库 ID: {new_kb_id}")

# 2. 收集所有唯一文件
print("\n🔍 收集所有唯一文件...")

all_files = set()
log_files = [
    "/root/.openclaw/workspace/temp/kb-upload-log.jsonl",
    "/root/.openclaw/workspace/temp/kb-upload-log-batch2.jsonl",
    "/root/.openclaw/workspace/temp/kb-upload-log-batch3.jsonl"
]

for log_file in log_files:
    if os.path.exists(log_file):
        with open(log_file, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    if entry.get("success"):
                        all_files.add(entry["file"])
                except:
                    pass

print(f"找到 {len(all_files)} 个唯一文件")
print()

# 3. 上传函数
def create_data_url(content):
    b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:text/markdown;base64,{b64}"

def upload(filepath, data_url):
    payload = {"knowledgebase_id": new_kb_id, "file": [{"content": data_url, "name": Path(filepath).name}]}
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

# 4. 开始重新上传
log_file = "/root/.openclaw/workspace/temp/kb-reupload-new.jsonl"
print(f"📤 开始重新上传到新知识库...")
print(f"   开始时间: {datetime.now().strftime('%H:%M:%S')}")
print("=" * 60)

success = 0
fail = 0

for idx, filepath in enumerate(sorted(all_files), 1):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        for enc in ['gbk', 'gb2312', 'latin-1']:
            try:
                with open(filepath, 'r', encoding=enc) as f:
                    content = f.read()
                break
            except:
                continue
        else:
            print(f"[{idx:04d}/{len(all_files)}] ❌ 无法解码: {Path(filepath).name}")
            fail += 1
            continue

    data_url = create_data_url(content)
    result = upload(filepath, data_url)

    if result["success"]:
        print(f"[{idx:04d}/{len(all_files)}] ✅ {Path(filepath).name}")
        success += 1
    else:
        print(f"[{idx:04d}/{len(all_files)}] ❌ {Path(filepath).name}: {result.get('error')}")
        fail += 1

    # 记录日志
    with open(log_file, 'a') as lf:
        json.dump({
            "file": str(filepath),
            "success": result["success"],
            "file_id": result.get("file_id"),
            "error": result.get("error")
        }, lf, ensure_ascii=False)
        lf.write('\n')

    time.sleep(0.2)

print("=" * 60)
print(f"✅ 重新上传完成！")
print(f"   成功: {success}/{len(all_files)}")
print(f"   失败: {fail}")
print(f"   新知识库 ID: {new_kb_id}")
print(f"   日志文件: {log_file}")
