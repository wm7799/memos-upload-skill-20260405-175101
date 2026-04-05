#!/usr/bin/env python3
"""
探索 MemOS API - 测试所有可能的文件上传和知识库操作端点
"""
import requests
import json

API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "base9342b8af-ccae-4f61-9e8d-8e680bdf5ee2"
TEST_FILE = "/root/.openclaw/workspace/learning-notes/2026-03-17-1330.md"

headers = {
    "Authorization": f"Token {API_KEY}",
}

def test_endpoint(method, path, payload=None, files=None, desc=""):
    """测试 API 端点"""
    url = f"{BASE_URL}{path}"
    try:
        if method.upper() == "GET":
            resp = requests.get(url, headers=headers, timeout=10)
        elif method.upper() == "POST":
            if files:
                resp = requests.post(url, headers=headers, files=files, timeout=10)
            elif payload:
                resp = requests.post(url, headers={**headers, "Content-Type": "application/json"}, json=payload, timeout=10)
            else:
                resp = requests.post(url, headers=headers, timeout=10)
        else:
            return f"Unsupported method: {method}"
        
        result = {
            "method": method,
            "path": path,
            "status": resp.status_code,
            "desc": desc,
            "response": resp.text[:200]
        }
        return result
    except Exception as e:
        return {"error": str(e), "path": path}

# 读取测试文件内容
with open(TEST_FILE, 'r') as f:
    file_content = f.read()
    import base64
    b64_content = base64.b64encode(file_content.encode()).decode()

print("=== MemOS API 探索测试 ===\n")

tests = [
    # 1. 知识库文件上传 - 测试 content 为 URL 的方式
    ("POST", "/add/knowledgebase-file", {
        "knowledgebase_id": KB_ID,
        "file": [{"content": "https://cdn.memtensor.com.cn/file/test.docx"}]
    }, None, "使用示例URL上传"),
    
    # 2. 知识库文件上传 - 测试 content 为 base64
    ("POST", "/add/knowledgebase-file", {
        "knowledgebase_id": KB_ID,
        "file": [{"content": b64_content}]
    }, None, "使用base64内容上传"),
    
    # 3. 知识库文件上传 - 测试包含 filename
    ("POST", "/add/knowledgebase-file", {
        "knowledgebase_id": KB_ID,
        "file": [{"content": b64_content, "name": "test.md"}]
    }, None, "带文件名的base64上传"),
    
    # 4. 资源上传测试 - POST /resource
    ("POST", "/post/resource", None, {
        "file": (TEST_FILE.split('/')[-1], file_content, "text/markdown")
    }, "上传资源文件"),
    
    # 5. 资源上传测试 - /resources  
    ("POST", "/resources", None, {
        "file": (TEST_FILE.split('/')[-1], file_content, "text/markdown")
    }, "多资源上传"),
    
    # 6. 获取知识库信息
    ("POST", "/get/knowledgebase-info", {
        "knowledgebase_id": KB_ID
    }, None, "获取知识库信息"),
    
    # 7. 获取资源列表
    ("POST", "/get/resource-list", {
        "resource_type": "FILE"
    }, None, "获取资源列表"),
]

for test in tests:
    result = test_endpoint(*test)
    if "error" in result:
        print(f"❌ {test[3]}: {result['error']}")
    else:
        status_icon = "✅" if result["status"] == 200 else "⚠️"
        print(f"{status_icon} {test[3]}")
        print(f"   Path: {result['path']} ({result['method']})")
        print(f"   Status: {result['status']}")
        print(f"   Response: {result['response'][:150]}")
        print()

print("\n=== 测试完成 ===")
