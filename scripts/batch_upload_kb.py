#!/usr/bin/env python3
"""
批量上传学习笔记到 MemOS 知识库

步骤：
1. 将每个 Markdown 文件上传到 MemOS 资源库，获取文件 URL
2. 使用文件 URL 调用 knowledgebase-file API 添加到知识库
"""

import os
import json
import time
import requests
from pathlib import Path

# 配置
API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "base9342b8af-ccae-4f61-9e8d-8e680bdf5ee2"  # 新创建的知识库
NOTES_DIR = Path("/root/.openclaw/workspace/learning-notes")

headers_token = {
    "Authorization": f"Token {API_KEY}"
}

def upload_file_to_resource(filepath):
    """上传文件到 MemOS 资源库，返回文件信息"""
    try:
        with open(filepath, 'rb') as f:
            files = {
                'file': (filepath.name, f, 'text/markdown')
            }
            # 尝试不同的资源上传端点
            endpoints = [
                f"{BASE_URL}/post/resource",
                f"{BASE_URL}/upload/resource",
                f"{BASE_URL}/resource/upload",
                f"{BASE_URL}/file/upload"
            ]
            
            for endpoint in endpoints:
                try:
                    resp = requests.post(endpoint, headers=headers_token, files=files, timeout=30)
                    if resp.status_code == 200:
                        data = resp.json()
                        if data.get("code") == 0:
                            return {
                                "success": True,
                                "file_id": data.get("data", {}).get("id"),
                                "url": data.get("data", {}).get("url"),
                                "endpoint": endpoint
                            }
                except Exception:
                    continue
                    
        return {"success": False, "error": "All upload endpoints failed"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def add_file_to_knowledgebase(file_url, filename):
    """将文件添加到知识库"""
    payload = {
        "knowledgebase_id": KB_ID,
        "file": [
            {
                "content": file_url,
                "name": filename
            }
        ]
    }
    
    try:
        resp = requests.post(
            f"{BASE_URL}/add/knowledgebase-file",
            headers={**headers_token, "Content-Type": "application/json"},
            json=payload,
            timeout=30
        )
        
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                return {
                    "success": True,
                    "file_id": data.get("data", [{}])[0].get("id") if data.get("data") else None,
                    "status": data.get("data", [{}])[0].get("status", "UNKNOWN")
                }
        return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:100]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def main():
    """主函数：批量上传所有笔记"""
    md_files = list(NOTES_DIR.glob("*.md"))
    total = len(md_files)
    
    print(f"找到 {total} 个 Markdown 文件")
    print(f"目标知识库: {KB_ID}")
    print("=" * 60)
    
    log_file = Path("/root/.openclaw/workspace/temp/kb-upload-log.jsonl")
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    success_count = 0
    fail_count = 0
    
    for idx, md_file in enumerate(md_files, 1):
        print(f"[{idx}/{total}] 处理: {md_file.name}")
        
        # 步骤 1: 上传到资源库
        resource_result = upload_file_to_resource(md_file)
        if not resource_result["success"]:
            print(f"  ❌ 资源上传失败: {resource_result.get('error')}")
            log_entry = {
                "file": str(md_file),
                "step": "resource_upload",
                "success": False,
                "error": resource_result.get("error"),
                "timestamp": time.time()
            }
            fail_count += 1
        else:
            file_url = resource_result.get("url") or f"https://memos.memtensor.cn/resource/{resource_result.get('file_id')}"
            print(f"  ✅ 资源上传成功: {file_url}")
            
            # 步骤 2: 添加到知识库
            kb_result = add_file_to_knowledgebase(file_url, md_file.name)
            if kb_result["success"]:
                print(f"  ✅ 知识库添加成功: {kb_result.get('file_id')} (状态: {kb_result.get('status')})")
                log_entry = {
                    "file": str(md_file),
                    "step": "knowledgebase_add",
                    "success": True,
                    "file_id": kb_result.get("file_id"),
                    "status": kb_result.get("status"),
                    "url": file_url,
                    "timestamp": time.time()
                }
                success_count += 1
            else:
                print(f"  ❌ 知识库添加失败: {kb_result.get('error')}")
                log_entry = {
                    "file": str(md_file),
                    "step": "knowledgebase_add",
                    "success": False,
                    "error": kb_result.get("error"),
                    "url": file_url,
                    "timestamp": time.time()
                }
                fail_count += 1
        
        # 记录日志
        with open(log_file, 'a') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        
        # 避免触发限流
        if idx % 10 == 0:
            print(f"  进度: {idx}/{total}, 成功: {success_count}, 失败: {fail_count}")
            time.sleep(2)
        else:
            time.sleep(0.5)
    
    print("=" * 60)
    print(f"批量上传完成！")
    print(f"总计: {total}, 成功: {success_count}, 失败: {fail_count}")
    print(f"详细日志: {log_file}")
    
    # 生成摘要报告
    summary = {
        "total": total,
        "success": success_count,
        "fail": fail_count,
        "knowledgebase_id": KB_ID,
        "completed_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    summary_file = Path("/root/.openclaw/workspace/temp/kb-upload-summary.json")
    with open(summary_file, 'w') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"摘要报告: {summary_file}")

if __name__ == "__main__":
    main()
