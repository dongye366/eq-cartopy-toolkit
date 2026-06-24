"""
OpenClaw 技能调用入口
集成地震数据库 API，支持动态震中参数，批量生成 4 张标准地震图件
"""

import os
import sys
from datetime import datetime, timedelta
from typing import List, Optional
import math

# 导入绘图模块
from plot_modern_eq import plot_modern_earthquake
from plot_sequence import plot_earthquake_sequence
from plot_fm import plot_focal_mechanism
from plot_history_eq import plot_history_earthquake
from api_client import SeismicAPIClient


def run_all_eq_maps(modern_eq: List[List], 
                    seq_data: List[List], 
                    fm_data: List[List], 
                    hist_eq: List[List],
                    output_dir: str = "output",
                    epicenter_lon: Optional[float] = None,
                    epicenter_lat: Optional[float] = None,
                    radius_km: Optional[float] = None):
    """
    统一绘图接口，OpenClaw 直接调用此函数
    
    Args:
        modern_eq: 现代地震目录 [[lon,lat,mag], ...]
        seq_data: 地震序列 [[lon,lat,seq_type], ...]
        fm_data: 震源机制 [[lon,lat,strk,dip,rake,fm_type], ...]
        hist_eq: 历史地震 [[lon,lat,mag], ...]
        output_dir: 输出目录
        epicenter_lon: 震中经度（可选，动态调整）
        epicenter_lat: 震中纬度（可选，动态调整）
        radius_km: 显示半径（可选，动态调整）
    """
    os.makedirs(output_dir, exist_ok=True)
    
    print("===== 开始批量绘制 4 类地震图件 =====")
    if epicenter_lon is not None and epicenter_lat is not None:
        print(f"动态参数：(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N), 半径：{radius_km}km" if radius_km else f"动态参数：(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N)")
    
    plot_modern_earthquake(
        modern_eq, 
        save_path=f"{output_dir}/现代地震分布图.png",
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km
    )
    plot_earthquake_sequence(
        seq_data, 
        save_path=f"{output_dir}/地震序列分布图.png",
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km
    )
    plot_focal_mechanism(
        fm_data, 
        save_path=f"{output_dir}/震源机制解分布图.png",
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km
    )
    plot_history_earthquake(
        hist_eq, 
        save_path=f"{output_dir}/历史地震分布图.png",
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km
    )
    print(f"===== 全部图件绘制完成，输出目录：./{output_dir} =====")


def run_eq_maps_from_api(epicenter_lon: float,
                         epicenter_lat: float,
                         radius_km: float = 100.0,
                         days: int = 30,
                         min_mag: float = 2.0,
                         output_dir: str = "output",
                         database: str = "huabei"):
    """
    从 API 获取地震数据并生成图件
    
    Args:
        epicenter_lon: 震中经度
        epicenter_lat: 震中纬度
        radius_km: 查询半径（公里）
        days: 查询天数
        min_mag: 最小震级
        output_dir: 输出目录
        database: 数据库名称 (huabei/china/global)
    """
    print(f"===== 从 API 获取地震数据并生成图件 =====")
    print(f"震中位置：({epicenter_lon}, {epicenter_lat})")
    print(f"查询半径：{radius_km}km, 时间范围：最近{days}天，最小震级：M{min_mag}")
    
    # 计算经纬度范围
    lat_range = radius_km / 111.0
    lon_range = radius_km / (111.0 * math.cos(math.radians(epicenter_lat)))
    min_lon = epicenter_lon - lon_range
    max_lon = epicenter_lon + lon_range
    min_lat = epicenter_lat - lat_range
    max_lat = epicenter_lat + lat_range
    
    print(f"以 ({epicenter_lon}, {epicenter_lat}) 为中心，半径{radius_km}km 范围查询")
    print(f"纬度范围：{min_lat:.2f}° - {max_lat:.2f}°")
    print(f"经度范围：{min_lon:.2f}° - {max_lon:.2f}°")
    
    # 初始化 API 客户端
    client = SeismicAPIClient()
    
    # 查询时间范围
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    start_date_str = start_date.strftime("%Y-%m-%d")
    end_date_str = end_date.strftime("%Y-%m-%d")
    
    # 1. 查询现代地震（1970 年以来）
    print(f"\n1️⃣ 查询现代地震 (1970 年至今)...")
    modern_start_date = "1970-01-01"
    modern_eq_raw = client.query_earthquakes_by_range(
        database=database,
        start_date=modern_start_date,
        end_date=end_date_str,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        magnitude_type="ml",  # 使用 ml 震级
        min_magnitude=min_mag,
        etype="天然"  # API 需要中文"天然"
    )
    # 后处理：只保留 etype='eq'的地震
    modern_eq_raw = [eq for eq in modern_eq_raw if eq.get('etype') == 'eq']
    print(f"   找到 {len(modern_eq_raw)} 次天然地震")
    
    # 转换为绘图格式 [[lon, lat, mag], ...]
    modern_eq = [[eq["lon"], eq["lat"], eq["mag"]] for eq in modern_eq_raw]
    
    # 2. 查询历史地震（有资料以来，M5.0+）
    print("2️⃣ 查询历史地震 (有资料以来 M5.0+)...")
    hist_start_date = "1900-01-01"  # 有仪器记录以来的地震
    hist_eq_raw = client.query_earthquakes_by_range(
        database=database,
        start_date=hist_start_date,
        end_date=end_date_str,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        magnitude_type="ml",  # 使用 ml 震级
        min_magnitude=5.0,
        etype="天然"  # API 需要中文"天然"
    )
    # 后处理：只保留 etype='eq'的地震
    hist_eq_raw = [eq for eq in hist_eq_raw if eq.get('etype') == 'eq']
    print(f"   找到 {len(hist_eq_raw)} 次天然地震")
    hist_eq = [[eq["lon"], eq["lat"], eq["mag"]] for eq in hist_eq_raw]
    
    # 3. 查询震源机制解（有资料以来）
    print("3️⃣ 查询震源机制解 (有资料以来)...")
    fm_data = client.query_focal_mechanism_by_range(
        database=database,
        start_date="1900-01-01",  # 有资料以来
        end_date=end_date_str,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        magnitude_type="ml"  # 必需参数
    )
    print(f"   找到 {len(fm_data)} 个机制解")
    
    # 4. 查询地震序列（有资料以来）
    print("4️⃣ 查询地震序列 (有资料以来)...")
    seq_data = client.query_earthquake_sequence_by_range(
        database=database,
        start_date="1900-01-01",  # 有资料以来
        end_date=end_date_str,
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        magnitude_type="ml"  # 必需参数
    )
    print(f"   找到 {len(seq_data)} 个序列")
    
    # 如果所有数据都为空，使用模拟数据
    if not modern_eq and not hist_eq and not fm_data and not seq_data:
        print("\n警告：未获取到地震数据，使用模拟数据演示")
        modern_eq = [
            [epicenter_lon + 0.1, epicenter_lat + 0.1, 3.5],
            [epicenter_lon - 0.1, epicenter_lat - 0.1, 4.2],
            [epicenter_lon + 0.2, epicenter_lat - 0.1, 2.8],
            [epicenter_lon, epicenter_lat + 0.15, 3.2]
        ]
        seq_data = [
            [epicenter_lon, epicenter_lat, "mainshock"],
            [epicenter_lon + 0.1, epicenter_lat + 0.1, "isolated"],
            [epicenter_lon - 0.1, epicenter_lat, "isolated"]
        ]
        fm_data = [
            [epicenter_lon, epicenter_lat, 270, 45, -10, "strike"],
            [epicenter_lon + 0.1, epicenter_lat + 0.1, 80, 30, 90, "reverse"]
        ]
        hist_eq = [
            [epicenter_lon - 0.2, epicenter_lat + 0.2, 5.5],
            [epicenter_lon + 0.3, epicenter_lat, 6.2]
        ]
    
    # 生成图件
    run_all_eq_maps(
        modern_eq=modern_eq,
        seq_data=seq_data,
        fm_data=fm_data,
        hist_eq=hist_eq,
        output_dir=output_dir,
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km
    )


# 主程序测试
if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="地震图件批量生成工具")
    parser.add_argument("--lon", type=float, required=True, help="震中经度")
    parser.add_argument("--lat", type=float, required=True, help="震中纬度")
    parser.add_argument("--radius", type=float, default=100.0, help="查询半径（公里）")
    parser.add_argument("--days", type=int, default=30, help="查询天数")
    parser.add_argument("--min-mag", type=float, default=2.0, help="最小震级")
    parser.add_argument("--output", type=str, default="output", help="输出目录")
    parser.add_argument("--use-api", action="store_true", help="使用 API 获取数据")
    parser.add_argument("--database", type=str, default="huabei", help="数据库名称 (huabei/china/global)")
    
    args = parser.parse_args()
    
    if args.use_api:
        run_eq_maps_from_api(
            epicenter_lon=args.lon,
            epicenter_lat=args.lat,
            radius_km=args.radius,
            days=args.days,
            min_mag=args.min_mag,
            output_dir=args.output,
            database=args.database
        )
    else:
        # 使用模拟数据
        test_modern = [
            [args.lon + 0.1, args.lat + 0.1, 5.3],
            [args.lon - 0.1, args.lat - 0.1, 4.2],
            [args.lon + 0.2, args.lat, 3.5],
            [args.lon, args.lat + 0.2, 4.7],
            [args.lon - 0.2, args.lat + 0.1, 3.2],
            [args.lon + 0.15, args.lat - 0.15, 3.8]
        ]
        test_seq = [
            [args.lon, args.lat, "mainshock"],
            [args.lon + 0.1, args.lat + 0.1, "mainshock"],
            [args.lon - 0.1, args.lat, "isolated"],
            [args.lon + 0.2, args.lat - 0.1, "isolated"],
            [args.lon, args.lat - 0.2, "swarm"]
        ]
        test_fm = [
            [args.lon + 0.1, args.lat + 0.1, 270, 45, -10, "strike"],
            [args.lon - 0.1, args.lat - 0.1, 80, 30, 90, "reverse"],
            [args.lon + 0.2, args.lat, 160, 60, -90, "normal"]
        ]
        test_hist = [
            [args.lon - 0.2, args.lat + 0.2, 6.2],
            [args.lon + 0.3, args.lat + 0.1, 7.3],
            [args.lon - 0.1, args.lat + 0.3, 5.5]
        ]
        
        run_all_eq_maps(
            test_modern, test_seq, test_fm, test_hist,
            output_dir=args.output,
            epicenter_lon=args.lon,
            epicenter_lat=args.lat,
            radius_km=args.radius
        )
