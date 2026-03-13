import os
import hashlib
import json
from typing import Any, Dict, Optional

# 定义缓存目录的根路径
CACHE_DIR = ".cache"

def calculate_file_hash(filepath: str) -> str:
    """
    计算文件的SHA256哈希值，作为其唯一ID。

    Args:
        filepath (str): 文件的本地路径。

    Returns:
        str: 64个字符的十六进制哈希字符串。
    """
    sha256_hash = hashlib.sha256()
    try:
        with open(filepath, "rb") as f:
            # 逐块读取以处理大文件，避免内存溢出
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    except IOError as e:
        print(f"读取文件时出错: {e}")
        raise

def save_to_cache(video_hash: str, node_name: str, data: Dict[str, Any]):
    """
    将节点的输出数据保存到本地JSON缓存文件中。

    Args:
        video_hash (str): 视频文件的唯一哈希ID。
        node_name (str): 产生缓存的节点名称 (例如, 'audio_processing')。
        data (Dict[str, Any]): 要缓存的数据 (必须可被JSON序列化)。
    """
    try:
        video_cache_dir = os.path.join(CACHE_DIR, video_hash)
        os.makedirs(video_cache_dir, exist_ok=True)
        
        cache_file_path = os.path.join(video_cache_dir, f"{node_name}_cache.json")
        
        with open(cache_file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        
        print(f"   [缓存写入] 节点 '{node_name}' 的结果已保存。")
    except (IOError, TypeError) as e:
        print(f"   [缓存写入失败] 无法为节点 '{node_name}' 保存缓存: {e}")

def load_from_cache(video_hash: str, node_name: str) -> Optional[Dict[str, Any]]:
    """
    从本地JSON缓存文件中加载节点的输出数据。

    Args:
        video_hash (str): 视频文件的唯一哈希ID。
        node_name (str): 需要加载缓存的节点名称。

    Returns:
        Optional[Dict[str, Any]]: 如果缓存命中且有效，则返回数据字典；否则返回None。
    """
    cache_file_path = os.path.join(CACHE_DIR, video_hash, f"{node_name}_cache.json")
    
    if os.path.exists(cache_file_path):
        try:
            with open(cache_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"   [缓存命中] 成功从缓存加载节点 '{node_name}' 的结果。")
            return data
        except (IOError, json.JSONDecodeError) as e:
            print(f"   [缓存读取失败] 缓存文件 '{cache_file_path}' 已损坏或不可读: {e}。将重新计算。")
            return None # 文件损坏，视为缓存未命中
    
    return None # 缓存未命中