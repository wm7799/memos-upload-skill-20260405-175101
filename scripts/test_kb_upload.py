#!/usr/bin/env python3
"""
测试 MemOS 知识库文件上传 API 的多种格式
"""
import os
import json
import base64
import requests

# 配置
API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "basec32f88c6-9dd3-4061-82c8-f0fa0e85a284"

headers = {
    "Authorization": f"Token {API_KEY}",
    "Content-Type": "application/json"
}

def test_upload(content_type, content_value, description):
    """测试上传格式"""
    print(f"\n=== 测试: {description} ===")
    payload = {
        "knowledgebase_id": KB_ID,
        "file": [
            {
                "content": content_value
            }
        ]
    }

    try:
        resp = requests.post(
            f"{BASE_URL}/add/knowledgebase-file",
            headers=headers,
            json=payload,
            timeout=10
        )
        print(f"状态码: {resp.status_code}")
        print(f"响应: {resp.text}")
        return resp.status_code == 200
    except Exception as e:
        print(f"异常: {e}")
        return False

# 测试 1: 直接文本内容（Markdown）
test1_content = """# 测试文档
这是测试上传的文档内容。
## 测试
- 列表项1
- 列表项2
"""
test_upload(test1_content, test1_content, "直接 Markdown 文本")

# 测试 2: Base64 编码
test2_content = base64.b64encode(test1_content.encode()).decode()
test_upload(test2_content, test2_content, "Base64 编码文本")

# 测试 3: 数据 URL 格式
test3_content = f"data:text/markdown;base64,{base64.b64encode(test1_content.encode()).decode()}"
test_upload(test3_content, test3_content, "Data URL 格式")

# 测试 4: 模拟文件 URL（本地文件路径，如果存在）
test_file = "/root/.openclaw/workspace/learning-notes/2026-03-17-1330.md"
if os.path.exists(test_file):
    # 读取文件内容并 Base64 编码
    with open(test_file, 'r') as f:
        file_content = f.read()
    encoded = base64.b64encode(file_content.encode()).decode()
    test_upload(encoded, f"Base64 编码的本地文件 ({test_file})")

print("\n=== 测试完成 ===")
