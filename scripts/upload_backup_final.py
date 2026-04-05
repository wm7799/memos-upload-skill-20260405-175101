#!/usr/bin/env python3
"""
上传备份笔记到 MemOS 知识库（使用已验证的 API）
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

print("🚀 开始上传备份笔记...")

# 检查知识库是否可用（使用测试上传）
print("🔍 测试 API 连接...")
test_payload = {
    "knowledgebase_id": "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5",
    "file": [{
        "content": "data:text/markdown;base64,SGVsbG8gV29ybGQh",
        "name": "connection-test.md"
    }]
}
try:
    resp = requests.post(
        f"{BASE_URL}/add/knowledgebase-file",
        headers={**headers, "Content-Type": "application/json"},
        json=test_payload,
        timeout=30
    )
    if resp.status_code == 200 and resp.json().get("code") == 0:
        print("✅ API 连接正常！")
        # 清理测试文件
        test_file_id = resp.json()["data"][0]["id"]
        print(f"   测试文件 ID: {test_file_id}")
    else:
        print(f"❌ API 测试失败: {resp.status_code} - {resp.text[:200]}")
        exit(1)
except Exception as e:
    print(f"❌ API 测试异常: {e}")
    exit(1)

# 收集所有 Markdown 文件（排除 memory 目录）
md_files = []
for pattern in ["learning-notes/*.md", "github-learning/notes/*.md"]:
    md_files.extend(NOTES_ROOT.glob(pattern))

total = len(md_files)
print(f"📦 找到 {total} 个 Markdown 文件")
print(f"📝 开始上传到知识库 baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5")
print("=" * 60)

def create_data_url(content):
    b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:text/markdown;base64,{b64}"

def upload(filepath, data_url):
    payload = {
        "knowledgebase_id": "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5",
        "file": [{"content": data_url, "name": filepath.name}]
    }
    try:
        resp = requests.post(
            f"{BASE_URL}/add/knowledgebase-file",
            headers={**headers, "Content-Type": "application/json"},
            json=payload,
            timeout=30
        )
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                file_id = data.get("data", [{}])[0].get("id")
                return {"success": True, "file_id": file_id}
        return {"success": False, "error": f"HTTP {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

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

    with open(LOG_FILE, 'a') as lf:
        json.dump({
            "file": str(fp),
            "success": result["success"],
            "file_id": result.get("file_id"),
            "error": result.get("error"),
            "timestamp": datetime.now().isoformat(),
            "knowledgebase_id": "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5"
        }, lf, ensure_ascii=False)
        lf.write('\n')

    time.sleep(0.2)

print("=" * 60)
print(f"✅ 上传完成！")
print(f"   成功: {success}/{total}")
print(f"   失败: {fail}")
print(f"   知识库 ID: baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5")
print(f"   日志文件: {LOG_FILE}")

# 生成报告
report = {
    "knowledgebase_id": "baseed152b6e-67e7-4d95-a7ed-fb71880f6ed5",
    "name": "研究备份笔记",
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
