#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Cartopy 离线地图数据下载脚本
为 eq_cartopy_toolkit 预下载 Natural Earth 地理数据
"""

import os
import urllib.request
import zipfile
import shutil
from pathlib import Path

# Natural Earth 数据源（使用 cartopy 官方镜像）
NE_BASE_URL = "https://github.com/nvkelso/natural-earth-vector/raw/master"
NE_VERSION = ""  # 不使用版本目录

# 本地缓存目录
CARTOPY_DATA_DIR = os.path.expanduser("~/.local/share/cartopy")
NE_LOCAL_DIR = os.path.join(CARTOPY_DATA_DIR, "natural_earth")

# 需要下载的数据包（根据 base_map.py 使用的需求）
# 格式：category/resolution/name.zip
NE_PACKAGES = [
    ("physical", "50m", "land"),
    ("physical", "50m", "coastline"),
    ("physical", "50m", "rivers_lake_centerlines"),
    ("physical", "50m", "lakes"),
    ("cultural", "50m", "admin_0_boundary_lines_land"),
    ("cultural", "10m", "admin_1_states_provinces_lines"),
]

def download_file(url, dest):
    """下载文件"""
    print(f"下载：{url.split('/')[-1]}")
    try:
        urllib.request.urlretrieve(url, dest)
        print(f"  ✓ 完成")
        return True
    except Exception as e:
        print(f"  ✗ 失败：{e}")
        return False

def extract_zip(zip_path, extract_to):
    """解压 ZIP 文件"""
    print(f"解压：{os.path.basename(zip_path)}")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(extract_to)
        os.remove(zip_path)  # 删除 ZIP 文件
        print(f"  ✓ 完成")
        return True
    except Exception as e:
        print(f"  ✗ 失败：{e}")
        return False

def download_natural_earth():
    """下载 Natural Earth 数据"""
    print("=" * 60)
    print("Cartopy 离线地图数据下载")
    print("=" * 60)
    print(f"目标目录：{NE_LOCAL_DIR}\n")
    
    # 创建目录
    os.makedirs(NE_LOCAL_DIR, exist_ok=True)
    
    # 下载各个数据包
    for category, resolution, feature in NE_PACKAGES:
        category_dir = os.path.join(NE_LOCAL_DIR, category)
        os.makedirs(category_dir, exist_ok=True)
        
        # Natural Earth 文件名格式：resolution_name.zip
        filename = f"{resolution}_{feature}.zip"
        if NE_VERSION:
            url = f"{NE_BASE_URL}/{NE_VERSION}/{category}/{filename}"
        else:
            url = f"{NE_BASE_URL}/{category}/{filename}"
        zip_path = os.path.join(category_dir, filename)
        
        # 检查是否已存在
        extracted_dir = os.path.join(category_dir, f"{resolution}_{feature}")
        if os.path.exists(extracted_dir) and os.listdir(extracted_dir):
            print(f"跳过：{feature} ({resolution}) - 已存在")
            continue
        
        print(f"\n[{category}] {feature} ({resolution})")
        print(f"URL: {url}")
        
        # 下载
        if not download_file(url, zip_path):
            continue
        
        # 解压
        if not extract_zip(zip_path, category_dir):
            continue
    
    print("\n" + "=" * 60)
    print("下载完成！")
    print("=" * 60)
    print(f"\n数据已保存至：{NE_LOCAL_DIR}")
    print("\n配置 cartopy 使用本地数据：")
    print("  在 Python 脚本中添加：")
    print("  import cartopy.io")
    print(f"  cartopy.config['data_dir'] = '{CARTOPY_DATA_DIR}'")

def verify_download():
    """验证下载完整性"""
    print("\n验证下载数据...")
    total_files = 0
    missing = []
    
    for category, resolution, feature in NE_PACKAGES:
        expected_dir = os.path.join(NE_LOCAL_DIR, category, f"{resolution}_{feature}")
        
        if os.path.exists(expected_dir) and os.listdir(expected_dir):
            files = len(os.listdir(expected_dir))
            total_files += files
            print(f"  ✓ {feature} ({resolution}): {files} 个文件")
        else:
            missing.append(feature)
            print(f"  ✗ {feature} ({resolution}): 缺失")
    
    if missing:
        print(f"\n⚠ 以下数据缺失：{', '.join(missing)}")
        print("请重新运行下载脚本")
    else:
        print(f"\n✓ 所有数据完整（共 {total_files} 个文件）")

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='下载 Cartopy 离线地图数据')
    parser.add_argument('--verify', action='store_true', help='仅验证已下载数据')
    args = parser.parse_args()
    
    if args.verify:
        verify_download()
    else:
        download_natural_earth()
        verify_download()
