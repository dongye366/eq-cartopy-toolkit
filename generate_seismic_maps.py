#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震震后跟踪图件生成主脚本

用法:
    python3 generate_seismic_maps.py --lon 114.40 --lat 34.62 --radius 150 --output /tmp/output_dir

示例:
    python3 generate_seismic_maps.py --lon 114.40 --lat 34.62 --radius 150
    python3 generate_seismic_maps.py --lon 113.50 --lat 34.50 --radius 200 --output /tmp/kuoqiang
"""

import argparse
import sys
import os

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api_client import SeismicAPIClient
from plot_modern_eq import plot_modern_earthquake
from plot_history_eq import plot_history_earthquake
from plot_sequence import plot_earthquake_sequence
from plot_fm import plot_focal_mechanism
import math

def haversine_distance(lon1, lat1, lon2, lat2):
    """使用 Haversine 公式计算两点间距离（km）"""
    lat1, lon1 = math.radians(lat1), math.radians(lon1)
    lat2, lon2 = math.radians(lat2), math.radians(lon2)
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c = 2 * math.asin(math.sqrt(a))
    return 6371.0 * c

def generate_maps(epicenter_lon, epicenter_lat, radius_km, output_dir):
    """生成所有图件"""
    
    client = SeismicAPIClient()
    
    # 计算查询范围
    lat_range = radius_km / 111.0
    lon_range = radius_km / (111.0 * math.cos(math.radians(epicenter_lat)))
    min_lon = epicenter_lon - lon_range
    max_lon = epicenter_lon + lon_range
    min_lat = epicenter_lat - lat_range
    max_lat = epicenter_lat + lat_range
    
    os.makedirs(output_dir, exist_ok=True)
    
    print(f'===== 生成地震震后跟踪图件 =====')
    print(f'震中：({epicenter_lon}, {epicenter_lat})')
    print(f'查询范围：经度 {min_lon:.4f}-{max_lon:.4f}, 纬度 {min_lat:.4f}-{max_lat:.4f}')
    print(f'查询半径：{radius_km}km')
    print(f'输出目录：{output_dir}')
    
    # 1. 现代地震
    print('\n1. 查询并绘制现代地震 (1970-2026)...')
    modern_eq_raw = client.query_earthquakes_by_range(
        database='huabei', start_date='1970-01-01', end_date='2026-06-21',
        min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon,
        magnitude_type='ml', min_magnitude=1.0, etype='天然'
    )
    modern_eq_raw = [eq for eq in modern_eq_raw if eq.get('etype') == 'eq']
    print(f'   原始数据：{len(modern_eq_raw)} 次')
    
    # 筛选 100km 内
    modern_eq_100km = []
    for eq in modern_eq_raw:
        dist = haversine_distance(epicenter_lon, epicenter_lat, eq['lon'], eq['lat'])
        if dist <= 100:
            modern_eq_100km.append([eq['lon'], eq['lat'], eq['mag']])
    
    print(f'   100km 内：{len(modern_eq_100km)} 次')
    plot_modern_earthquake(
        modern_eq_100km,
        save_path=f'{output_dir}/现代地震分布图.png',
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=100
    )
    
    # 2. 历史地震
    print('\n2. 查询并绘制历史地震 (1900-2026, M5.0+)...')
    hist_eq_raw = client.query_earthquakes_by_range(
        database='huabei', start_date='1900-01-01', end_date='2026-06-21',
        min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon,
        magnitude_type='ml', min_magnitude=5.0, etype='天然'
    )
    hist_eq_raw = [eq for eq in hist_eq_raw if eq.get('etype') == 'eq']
    print(f'   原始数据：{len(hist_eq_raw)} 次')
    
    # 筛选 100km 内
    hist_eq_100km = []
    for eq in hist_eq_raw:
        dist = haversine_distance(epicenter_lon, epicenter_lat, eq['lon'], eq['lat'])
        if dist <= 100:
            hist_eq_100km.append([eq['lon'], eq['lat'], eq['mag']])
    
    print(f'   100km 内：{len(hist_eq_100km)} 次')
    plot_history_earthquake(
        hist_eq_100km,
        save_path=f'{output_dir}/历史地震分布图.png',
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=100
    )
    
    # 3. 震源机制解
    print('\n3. 查询并绘制震源机制解 (1900-2026)...')
    fm_data_raw = client.query_focal_mechanism_by_range(
        database='huabei', start_date='1900-01-01', end_date='2026-06-21',
        min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon,
        magnitude_type='ml'
    )
    print(f'   原始数据：{len(fm_data_raw)} 个')
    
    # 筛选 100km 内
    fm_100km = []
    for fm in fm_data_raw:
        dist = haversine_distance(epicenter_lon, epicenter_lat, fm[0], fm[1])
        if dist <= 100:
            fm_100km.append(fm)
    
    print(f'   100km 内：{len(fm_100km)} 个')
    plot_focal_mechanism(
        fm_100km,
        save_path=f'{output_dir}/震源机制解分布图.png',
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=100
    )
    
    # 4. 地震序列
    print('\n4. 查询并绘制地震序列 (1900-2026)...')
    seq_data_raw = client.query_earthquake_sequence_by_range(
        database='huabei', start_date='1900-01-01', end_date='2026-06-21',
        min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon,
        magnitude_type='ml'
    )
    print(f'   原始数据：{len(seq_data_raw)} 个')
    
    # 筛选 100km 内
    seq_100km = []
    for seq in seq_data_raw:
        dist = haversine_distance(epicenter_lon, epicenter_lat, seq[0], seq[1])
        if dist <= 100:
            seq_100km.append(seq)
    
    print(f'   100km 内：{len(seq_100km)} 个')
    plot_earthquake_sequence(
        seq_100km,
        save_path=f'{output_dir}/地震序列分布图.png',
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=100
    )
    
    print('\n===== 全部图件生成完成 =====')
    print(f'输出目录：{output_dir}')
    print('\n真实数据统计:')
    print(f'  现代地震 (100km 内): {len(modern_eq_100km)} 次')
    print(f'  历史地震 (100km 内): {len(hist_eq_100km)} 次')
    print(f'  震源机制解 (100km 内): {len(fm_100km)} 个')
    print(f'  地震序列 (100km 内): {len(seq_100km)} 个')

def main():
    parser = argparse.ArgumentParser(description='生成地震震后跟踪图件')
    parser.add_argument('--lon', type=float, required=True, help='震中经度')
    parser.add_argument('--lat', type=float, required=True, help='震中纬度')
    parser.add_argument('--radius', type=float, default=150, help='查询半径 (km)，默认 150')
    parser.add_argument('--output', type=str, default=None, help='输出目录，默认/tmp/seismic_maps_{lon}_{lat}')
    
    args = parser.parse_args()
    
    # 设置输出目录
    if args.output is None:
        args.output = f'/tmp/seismic_maps_{args.lon}_{args.lat}'
    
    # 生成图件
    generate_maps(args.lon, args.lat, args.radius, args.output)

if __name__ == '__main__':
    main()
