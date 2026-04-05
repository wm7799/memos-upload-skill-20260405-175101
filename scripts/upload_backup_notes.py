#!/usr/bin/env python3
"""
上传备份笔记到新知识库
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
NOTES_ROOT = Path("/root/.openclaw/workspace/temp")
LOG_FILE = NOTES_ROOT / "kb-upload-backup.jsonl"

headers = {"Authorization": f"Token {API_KEY}"}

print("🚀 开始创建新知识库...")

# 1. 创建新知识库
kb_name = f"研究备份笔记-{datetime.now().strftime('%Y-%m-%d')}"
kb_desc = "从压缩包恢复的研究笔记（2026-04-02备份）"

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
            kb_id = data.get("data", {}).get("id")
            print(f"✅ 知识库创建成功！")
            print(f"   名称: {kb_name}")
            print(f"   ID: {kb_id}")
        else:
            print(f"❌ 创建失败: {data.get('message')}")
            kb_id = None
    else:
        print(f"❌ HTTP {resp.status_code}")
        kb_id = None
except Exception as e:
    print(f"❌ 异常: {e}")
    kb_id = None

if not kb_id:
    print("无法创建知识库，请检查 API 连接")
    exit(1)

print(f"\n📦 使用知识库 ID: {kb_id}")
print()

# 2. 收集所有 Markdown 文件（排除 memory 目录）
md_files = []
for pattern in ["learning-notes/*.md", "github-learning/notes/*.md"]:
    md_files.extend(NOTES_ROOT.glob(pattern))

total = len(md_files)
print(f"找到 {total} 个 Markdown 文件")
print(f"开始上传...")
print("=" * 60)

# 3. 上传函数
def create_data_url(content):
    b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:text/markdown;base64,{b64}"

def upload(filepath, data_url):
    payload = {"knowledgebase_id": kb_id, "file": [{"content": data_url, "name": filepath.name}]}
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

# 4. 开始上传
success = 0
fail = 0

for idx, fp in enumerate(sorted(md_files), 1):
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
            print(f"[{idx:03d}/{total}] ❌ 无法解码: {fp.name}")
            fail += 1
            continue

    data_url = create_data_url(content)
    result = upload(fp, data_url)

    if result["success"]:
        print(f"[{idx:03d}/{total}] ✅ {fp.name}")
        success += 1
    else:
        print(f"[{idx:03d}/{total}] ❌ {fp.name}: {result.get('error')}")
        fail += 1

    # 记录日志
    with open(LOG_FILE, 'a') as lf:
        json.dump({
            "file": str(fp),
            "success": result["success"],
            "file_id": result.get("file_id"),
            "error": result.get("error"),
            "timestamp": datetime.now().isoformat(),
            "knowledgebase_id": kb_id
        }, lf, ensure_ascii=False)
        lf.write('\n')

    time.sleep(0.2)

print("=" * 60)
print(f"✅ 上传完成！")
print(f"   成功: {success}/{total}")
print(f"   失败: {fail}")
print(f"   知识库 ID: {kb_id}")
print(f"   日志文件: {LOG_FILE}")

# 5. 生成报告
report = {
    "knowledgebase_id": kb_id,
    "name": kb_name,
    "description": kb_desc,
    "total_files": total,
    "success": success,
    "fail": fail,
    "timestamp": datetime.now().isoformat(),
    "log_file": str(LOG_FILE)
}

report_file = NOTES_ROOT / "upload-backup-report.json"
with open(report_file, 'w') as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

print(f"📊 报告文件: {report_file}")
