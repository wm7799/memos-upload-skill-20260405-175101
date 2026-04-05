#!/usr/bin/env python3
"""
批量上传学习笔记到 MemOS 知识库 - 完整版（包含子目录）

使用 data: URL 方案，无需外部存储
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
NOTES_DIR = Path("/root/.openclaw/workspace/learning-notes")

# 请求头
headers = {
    "Authorization": f"Token {API_KEY}",
    "Content-Type": "application/json"
}

def create_data_url(content, mime_type="text/markdown"):
    """将内容转换为 data: URL"""
    b64_content = base64.b64encode(content.encode('utf-8')).decode('ascii')
    return f"data:{mime_type};base64,{b64_content}"

def upload_to_knowledgebase(filepath, data_url, filename):
    """上传文件到知识库"""
    payload = {
        "knowledgebase_id": KB_ID,
        "file": [
            {
                "content": data_url,
                "name": filename
            }
        ]
    }
    
    try:
        resp = requests.post(
            f"{BASE_URL}/add/knowledgebase-file",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        if resp.status_code == 200:
            data = resp.json()
            if data.get("code") == 0:
                file_data = data.get("data", [{}])[0] if data.get("data") else {}
                return {
                    "success": True,
                    "file_id": file_data.get("id"),
                    "status": file_data.get("status", "PROCESSING"),
                    "size_mb": file_data.get("sizeMB", 0)
                }
            else:
                return {"success": False, "error": f"API error: {data.get('message', 'Unknown')}"}
        else:
            return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:100]}"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def main():
    """主函数：批量上传所有笔记（包含子目录）"""
    # 递归查找所有 .md 文件
    md_files = sorted(NOTES_DIR.rglob("*.md"))
    total = len(md_files)
    
    print(f"🚀 开始批量上传学习笔记到 MemOS 知识库")
    print(f"   知识库 ID: {KB_ID}")
    print(f"   文件总数: {total}")
    print(f"   扫描目录: {NOTES_DIR}")
    print(f"   开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    # 日志文件
    log_dir = Path("/root/.openclaw/workspace/temp")
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "kb-upload-log.jsonl"
    summary_file = log_dir / "kb-upload-summary.json"
    
    success_count = 0
    fail_count = 0
    results = []
    
    for idx, md_file in enumerate(md_files, 1):
        relative_path = md_file.relative_to(NOTES_DIR)
        print(f"[{idx:3d}/{total}] 处理: {relative_path}")
        
        # 读取文件
        try:
            with open(md_file, 'r', encoding='utf-8') as f:
                content = f.read()
        except Exception as e:
            print(f"  ❌ 读取失败: {e}")
            log_entry = {
                "file": str(md_file),
                "relative_path": str(relative_path),
                "step": "read_file",
                "success": False,
                "error": str(e),
                "timestamp": time.time()
            }
            fail_count += 1
            results.append(log_entry)
            with open(log_file, 'a', encoding='utf-8') as lf:
                lf.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
            continue
        
        # 创建 data URL
        data_url = create_data_url(content)
        print(f"  📦 大小: {len(content)} 字符 → Data URL: {len(data_url)} 字符")
        
        # 上传到知识库
        kb_result = upload_to_knowledgebase(md_file, data_url, md_file.name)
        
        if kb_result["success"]:
            print(f"  ✅ 成功: file_id={kb_result['file_id']}, 状态={kb_result['status']}, 大小={kb_result['size_mb']:.2f}MB")
            log_entry = {
                "file": str(md_file),
                "relative_path": str(relative_path),
                "step": "knowledgebase_add",
                "success": True,
                "file_id": kb_result.get("file_id"),
                "status": kb_result.get("status"),
                "size_mb": kb_result.get("size_mb"),
                "timestamp": time.time()
            }
            success_count += 1
        else:
            print(f"  ❌ 失败: {kb_result.get('error')}")
            log_entry = {
                "file": str(md_file),
                "relative_path": str(relative_path),
                "step": "knowledgebase_add",
                "success": False,
                "error": kb_result.get("error"),
                "timestamp": time.time()
            }
            fail_count += 1
        
        results.append(log_entry)
        
        # 记录日志
        with open(log_file, 'a', encoding='utf-8') as lf:
            lf.write(json.dumps(log_entry, ensure_ascii=False) + '\n')
        
        # 进度报告
        if idx % 20 == 0:
            print(f"  📊 进度: {idx}/{total}, 成功: {success_count}, 失败: {fail_count}")
        
        # 避免触发限流 - 每10个文件暂停1秒
        if idx % 10 == 0:
            time.sleep(1)
        else:
            time.sleep(0.2)
    
    print("=" * 60)
    print(f"✅ 批量上传完成！")
    print(f"   总计: {total}")
    print(f"   成功: {success_count} ✅")
    print(f"   失败: {fail_count} ❌")
    print(f"   成功率: {success_count/total*100:.1f}%")
    print(f"   完成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"   详细日志: {log_file}")
    
    # 生成摘要报告
    summary = {
        "total": total,
        "success": success_count,
        "fail": fail_count,
        "success_rate": f"{success_count/total*100:.1f}%",
        "knowledgebase_id": KB_ID,
        "completed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "files": results
    }
    
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    print(f"   摘要报告: {summary_file}")
    
    # 如果有失败的文件，列出它们
    if fail_count > 0:
        failed_files = [r for r in results if not r["success"]]
        print(f"\n⚠️  失败文件 ({fail_count} 个):")
        for fr in failed_files[:10]:
            print(f"   - {Path(fr['file']).name}: {fr.get('error', 'Unknown error')}")
        if fail_count > 10:
            print(f"   ... 还有 {fail_count - 10} 个失败文件，请查看日志")
    
    return summary

if __name__ == "__main__":
    main()
