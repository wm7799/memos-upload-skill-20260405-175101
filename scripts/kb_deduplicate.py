#!/usr/bin/env python3
"""
知识库全面去重：基于文件名删除重复文件，保留最新版本
"""

import requests
import json
from collections import defaultdict

API_KEY = "mpg-l3zJE4Q6uSCTufYZO8bmj2Yxl/s6zgfYVtW3dXDP"
BASE_URL = "https://memos.memtensor.cn/api/openmem/v1"
KB_ID = "base9342b8af-ccae-4f61-9e8d-8e680bdf5ee2"

headers = {"Authorization": f"Token {API_KEY}"}

print("🔍 开始获取知识库文件列表...")

# 尝试获取知识库文件列表
# 方法1: 使用 list 端点
try:
    resp = requests.post(
        f"{BASE_URL}/list/knowledgebase-file",
        headers={**headers, "Content-Type": "application/json"},
        json={"knowledgebase_id": KB_ID},
        timeout=30
    )
    print(f"list/knowledgebase-file: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        print(f"响应: {json.dumps(data, ensure_ascii=False)[:500]}")
except Exception as e:
    print(f"list 端点失败: {e}")

# 方法2: 使用不同的端点格式
try:
    resp = requests.post(
        f"{BASE_URL}/knowledgebase/file/list",
        headers={**headers, "Content-Type": "application/json"},
        json={"knowledgebase_id": KB_ID},
        timeout=30
    )
    print(f"\nknowledgebase/file/list: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        print(f"响应: {json.dumps(data, ensure_ascii=False)[:500]}")
except Exception as e:
    print(f"knowledgebase/file/list 失败: {e}")

# 方法3: 尝试 GET
try:
    resp = requests.get(
        f"{BASE_URL}/knowledgebase/files",
        headers=headers,
        params={"knowledgebase_id": KB_ID},
        timeout=30
    )
    print(f"\nGET /knowledgebase/files: {resp.status_code}")
    if resp.status_code == 200:
        data = resp.json()
        print(f"响应: {json.dumps(data, ensure_ascii=False)[:500]}")
except Exception as e:
    print(f"GET 失败: {e}")

print("\n⚠️  所有标准API端点都返回错误。需要尝试其他方法。")
print("   可能 MemOS API 需要不同的认证方式或端点格式。")
