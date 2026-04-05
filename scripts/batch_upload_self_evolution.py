#!/usr/bin/env python3
"""
批量上传 self-evolution 笔记到 MemOS 知识库 - 续批

处理 self-evolution/notes/ 目录下的 1508 个 Markdown 文件
"""

import os
import json
import time
import base64
import requests
from pathlib import Path
from datetime import datetime

# 配置
API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "base9342b8af-ccae-4f61-9e8d-8e680bdf5ee2"
NOTES_DIR = Path("/root/.openclaw/workspace/self-evolution/notes")

headers = {
    "Authorization": f"Token {API_KEY}",
    "Content-Type": "application/json"
}

def create_data_url(content, mime_type="text/markdown"):
    b64_content = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:{mime_type};base64,{b64_content}"

def upload_to_knowledgebase(filepath, data_url, filename):
    payload = {
        "knowledgebase_id": KB_ID,
        "file": [{"content": data_url, "name": filename}]
    }
    try:
        resp = requests.post(f"{BASE_URL}/add/knowledgebase-file", headers=headers, json=payload, timeout=30)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                file_data = data.get("data", [{}])[0] if data.get("data") else {}
                return {"success": True, "file_id": file_data.get("id"), "status": file_data.get("status", "PROCESSING")}
            else:
                return {"success": False, "error": f"API: {data.get('message', 'Unknown')}"}
        else:
            return {"success": False, "error": f"HTTP {resp.status_code}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def main():
    md_files = sorted(NOTES_DIR.glob("*.md"))
    total = len(md_files)

    print(f"🚀 开始第二批：self-evolution 笔记上传")
    print(f"   知识库 ID: {KB_ID}")
    print(f"   文件总数: {total}")
    print(f"   起始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    log_dir = Path("/root/.openclaw/workspace/temp")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "kb-upload-log-batch2.jsonl"
    summary_file = log_dir / "kb-upload-summary-batch2.json"

    success_count = 0
    fail_count = 0

    for idx, md_file in enumerate(md_files, 1):
        print(f"[{idx:4d}/{total}] 处理: {md_file.name}")

        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            # 尝试其他编码
            for enc in ['gbk', 'gb2312', 'latin-1']:
                try:
                    with open(md_file, 'r', encoding=enc) as f:
                        content = f.read()
                    print(f"  ⚠️  使用编码: {enc}")
                    break
                except:
                    continue
            else:
                print(f"  ❌ 无法解码，跳过")
                fail_count += 1
                continue

        data_url = create_data_url(content)
        kb_result = upload_to_knowledgebase(md_file, data_url, md_file.name)

        if kb_result["success"]:
            print(f"  ✅ 成功: {kb_result['file_id']} ({kb_result['status']})")
            success_count += 1
        else:
            print(f"  ❌ 失败: {kb_result.get('error')}")
            fail_count += 1

        if idx % 50 == 0:
            print(f"  📊 进度: {idx}/{total}, 成功: {success_count}, 失败: {fail_count}")

        time.sleep(0.2)

    print("=" * 60)
    print(f"✅ 批次2完成！")
    print(f"   总计: {total}")
    print(f"   成功: {success_count}")
    print(f"   失败: {fail_count}")
    print(f"   完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    summary = {
        "batch": 2,
        "source_dir": str(NOTES_DIR),
        "total": total,
        "success": success_count,
        "fail": fail_count,
        "knowledgebase_id": KB_ID,
        "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2)
    print(f"   摘要: {summary_file}")

if __name__ == "__main__":
    main()
