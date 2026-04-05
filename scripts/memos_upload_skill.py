#!/usr/bin/env python3
"""
Memos 知识库批量上传技能

提供批量上传 Markdown 文件到 MemOS 知识库的功能，
支持断点续传、自动编码检测、重复避免等特性。
"""

import os
import sys
import json
import time
import base64
import argparse
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Set, Dict, Optional

import requests

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Config:
    """配置管理"""
    
    def __init__(self, config_file: Optional[str] = None):
        self.config_file = config_file or os.path.expanduser('~/.memos/config.json')
        self.config = self._load_config()
        
    def _load_config(self) -> Dict:
        """加载配置文件"""
        default = {
            "api_key": os.getenv("MEMOS_API_KEY", ""),
            "base_url": "https://memos.memtensor.cn/api/openmem/v1",
            "default_kb_id": os.getenv("MEMOS_KB_ID", ""),
            "rate_limit": 0.2,
            "max_retries": 3,
            "log_dir": "/root/.openclaw/workspace/temp",
            "encodings": ["utf-8", "gbk", "gb2312", "latin-1"]
        }
        
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    user_config = json.load(f)
                    default.update(user_config)
            except Exception as e:
                logger.warning(f"加载配置文件失败: {e}")
        
        return default
    
    @property
    def api_key(self) -> str:
        return self.config["api_key"]
    
    @property
    def base_url(self) -> str:
        return self.config["base_url"]
    
    @property
    def rate_limit(self) -> float:
        return self.config["rate_limit"]
    
    @property
    def encodings(self) -> List[str]:
        return self.config["encodings"]


class Uploader:
    """上传核心逻辑"""
    
    def __init__(self, config: Config, kb_id: Optional[str] = None):
        self.config = config
        self.kb_id = kb_id or self.config.default_kb_id
        if not self.kb_id:
            raise ValueError("必须提供 knowledgebase_id")
        
        self.session = requests.Session()
        self.headers = {
            "Authorization": f"Token {self.config.api_key}",
            "Content-Type": "application/json"
        }
    
    def create_data_url(self, content: str) -> str:
        """将内容编码为 data: URL"""
        b64 = base64.b64encode(content.encode('utf-8')).decode('ascii')
        return f"data:text/markdown;base64,{b64}"
    
    def read_file(self, filepath: Path) -> str:
        """读取文件，自动检测编码"""
        for encoding in self.config.encodings:
            try:
                return filepath.read_text(encoding=encoding)
            except (UnicodeDecodeError, LookupError):
                continue
        
        # 最后尝试 latin-1（不会失败）
        return filepath.read_text(encoding='latin-1')
    
    def upload_file(self, filepath: Path) -> Dict:
        """上传单个文件"""
        try:
            content = self.read_file(filepath)
            data_url = self.create_data_url(content)
            
            payload = {
                "knowledgebase_id": self.kb_id,
                "file": [{
                    "content": data_url,
                    "name": filepath.name
                }]
            }
            
            resp = self.session.post(
                f"{self.config.base_url}/add/knowledgebase-file",
                headers=self.headers,
                json=payload,
                timeout=30
            )
            
            if resp.status_code == 200:
                data = resp.json()
                if data.get("code") == 0:
                    file_id = data.get("data", [{}])[0].get("id")
                    return {
                        "success": True,
                        "file_id": file_id,
                        "file": str(filepath)
                    }
            
            return {
                "success": False,
                "error": f"HTTP {resp.status_code}: {resp.text[:200]}",
                "file": str(filepath)
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "file": str(filepath)
            }
    
    def upload_dir(self, 
                   dir_path: Path, 
                   log_file: Path,
                   pattern: str = "*.md",
                   resume: bool = True) -> Dict:
        """上传目录下的所有匹配文件"""
        
        # 收集文件
        all_files = sorted(dir_path.rglob(pattern))
        total = len(all_files)
        
        # 加载已上传记录
        uploaded = set()
        if resume and log_file.exists():
            with open(log_file, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line)
                        if entry.get("success"):
                            uploaded.add(entry["file"])
                    except:
                        pass
        
        # 剩余文件
        remaining = [f for f in all_files if str(f) not in uploaded]
        already_uploaded = len(uploaded)
        
        logger.info(f"目录: {dir_path}")
        logger.info(f"总文件: {total}")
        logger.info(f"已上传: {already_uploaded}")
        logger.info(f"待上传: {len(remaining)}")
        logger.info(f"开始时间: {datetime.now().strftime('%H:%M:%S')}")
        print("=" * 60)
        
        success = 0
        fail = 0
        
        for idx, filepath in enumerate(remaining, 1):
            result = self.upload_file(filepath)
            
            if result["success"]:
                logger.info(f"[{idx:04d}/{len(remaining)}] ✅ {filepath.name}")
                success += 1
            else:
                logger.error(f"[{idx:04d}/{len(remaining)}] ❌ {filepath.name}: {result['error']}")
                fail += 1
            
            # 记录日志
            with open(log_file, 'a') as lf:
                json.dump({
                    "file": str(filepath),
                    "success": result["success"],
                    "file_id": result.get("file_id"),
                    "error": result.get("error"),
                    "timestamp": datetime.now().isoformat()
                }, lf, ensure_ascii=False)
                lf.write('\n')
            
            time.sleep(self.config.rate_limit)
        
        print("=" * 60)
        logger.info(f"上传完成！")
        logger.info(f"成功: {success}/{len(remaining)}")
        logger.info(f"失败: {fail}")
        logger.info(f"总计: {already_uploaded + success}/{total}")
        
        return {
            "total": total,
            "already_uploaded": already_uploaded,
            "success": success,
            "fail": fail,
            "log_file": str(log_file)
        }


class Deduplicator:
    """重复检测与清理"""
    
    def __init__(self, config: Config, kb_id: str):
        self.config = config
        self.kb_id = kb_id
        self.session = requests.Session()
        self.headers = {
            "Authorization": f"Token {self.config.api_key}",
            "Content-Type": "application/json"
        }
    
    def detect_duplicates(self, log_files: List[Path]) -> Dict:
        """检测重复文件"""
        file_to_ids = {}
        
        for log_file in log_files:
            if not log_file.exists():
                continue
            with open(log_file, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line)
                        if entry.get("success") and "file" in entry and "file_id" in entry:
                            if entry["file"] not in file_to_ids:
                                file_to_ids[entry["file"]] = []
                            file_to_ids[entry["file"]].append(entry["file_id"])
                    except:
                        pass
        
        duplicates = {f: ids for f, ids in file_to_ids.items() if len(ids) > 1}
        to_delete = []
        for ids in duplicates.values():
            to_delete.extend(ids[1:])  # 保留第一个，删除其余
        
        return {
            "total_entries": len(file_to_ids),
            "unique_files": len(file_to_ids) - len(duplicates),
            "duplicate_files": len(duplicates),
            "duplicate_entries": sum(len(ids) for ids in duplicates.values()),
            "to_delete": to_delete,
            "details": duplicates
        }
    
    def delete_file_ids(self, file_ids: List[str]) -> Dict:
        """删除指定的 file_id"""
        deleted = 0
        failed = []
        
        for idx, file_id in enumerate(file_ids, 1):
            try:
                resp = self.session.post(
                    f"{self.config.base_url}/delete/knowledgebase-file",
                    headers=self.headers,
                    json={"file_ids": [file_id]},
                    timeout=30
                )
                if resp.status_code == 200 and resp.json().get("code") == 0:
                    logger.info(f"[{idx:02d}/{len(file_ids)}] ✅ 删除: {file_id}")
                    deleted += 1
                else:
                    logger.error(f"[{idx:02d}/{len(file_ids)}] ❌ 删除失败 {file_id}: {resp.text[:200]}")
                    failed.append(file_id)
            except Exception as e:
                logger.error(f"[{idx:02d}/{len(file_ids)}] ❌ 异常 {file_id}: {e}")
                failed.append(file_id)
        
        return {
            "deleted": deleted,
            "failed": failed
        }


def main():
    parser = argparse.ArgumentParser(description="Memos 知识库批量上传工具")
    parser.add_argument("--dir", type=Path, help="要上传的目录")
    parser.add_argument("--file", type=Path, help="要上传的单个文件")
    parser.add_argument("--kb-id", type=str, help="知识库 ID")
    parser.add_argument("--log", type=Path, help="日志文件路径")
    parser.add_argument("--pattern", default="*.md", help="文件匹配模式")
    parser.add_argument("--no-resume", action="store_true", help="不续传，重新开始")
    parser.add_argument("--status", action="store_true", help="查看上传状态")
    parser.add_argument("--deduplicate", action="store_true", help="检测并清理重复")
    parser.add_argument("--dry-run", action="store_true", help="试运行，不实际上传/删除")
    
    args = parser.parse_args()
    
    # 加载配置
    config = Config()
    
    # 检查 API Key
    if not config.api_key:
        logger.error("未配置 MEMOS_API_KEY，请设置环境变量或配置文件")
        sys.exit(1)
    
    # 状态查询
    if args.status:
        if args.log:
            log_file = args.log
        elif args.dir:
            log_file = Path(config.config["log_dir"]) / f"kb-upload-{args.dir.name}.jsonl"
        else:
            logger.error("需要指定 --log 或 --dir")
            sys.exit(1)
        
        if not log_file.exists():
            logger.error(f"日志文件不存在: {log_file}")
            sys.exit(1)
        
        total = 0
        success = 0
        with open(log_file, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line)
                    total += 1
                    if entry.get("success"):
                        success += 1
                except:
                    pass
        
        logger.info(f"日志文件: {log_file}")
        logger.info(f"总记录: {total}")
        logger.info(f"成功: {success}")
        logger.info(f"失败: {total - success}")
        return
    
    # 重复检测
    if args.deduplicate:
        if not args.kb_id:
            logger.error("重复检测需要 --kb-id")
            sys.exit(1)
        
        # 收集日志文件
        log_dir = Path(config.config["log_dir"])
        log_files = list(log_dir.glob("kb-upload-*.jsonl"))
        if args.log:
            log_files.append(args.log)
        
        dedup = Deduplicator(config, args.kb_id)
        result = dedup.detect_duplicates(log_files)
        
        logger.info(f"总记录: {result['total_entries']}")
        logger.info(f"唯一文件: {result['unique_files']}")
        logger.info(f"重复文件: {result['duplicate_files']}")
        logger.info(f"多余条目: {result['duplicate_entries']}")
        logger.info(f"待删除 ID 数: {len(result['to_delete'])}")
        
        if args.dry_run:
            logger.info("试运行模式 - 不执行删除")
            if result['to_delete']:
                logger.info("将删除的 file_id:")
                for fid in result['to_delete'][:10]:
                    logger.info(f"  {fid}")
                if len(result['to_delete']) > 10:
                    logger.info(f"  ... 还有 {len(result['to_delete']) - 10} 个")
        else:
            if result['to_delete']:
                confirm = input(f"确认删除 {len(result['to_delete'])} 个重复文件？(yes/no): ")
                if confirm.lower() == 'yes':
                    del_result = dedup.delete_file_ids(result['to_delete'])
                    logger.info(f"删除完成: {del_result['deleted']} 成功, {len(del_result['failed'])} 失败")
                else:
                    logger.info("取消删除")
            else:
                logger.info("未发现重复文件")
        return
    
    # 上传文件
    if args.file:
        if not args.kb_id:
            logger.error("上传文件需要 --kb-id")
            sys.exit(1)
        
        uploader = Uploader(config, args.kb_id)
        result = uploader.upload_file(args.file)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    
    # 上传目录
    if args.dir:
        if not args.kb_id:
            logger.error("上传目录需要 --kb-id")
            sys.exit(1)
        
        # 确定日志文件
        if args.log:
            log_file = args.log
        else:
            log_dir = Path(config.config["log_dir"])
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / f"kb-upload-{args.dir.name}.jsonl"
        
        uploader = Uploader(config, args.kb_id)
        result = uploader.upload_dir(
            dir_path=args.dir,
            log_file=log_file,
            pattern=args.pattern,
            resume=not args.no_resume
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    
    parser.print_help()


if __name__ == "__main__":
    main()
