#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
现代地震分布图（简化版，确保正常显示）
"""

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from geographic_features import add_geographic_features
import cartopy.crs as ccrs
import matplotlib.ticker as mticker
from typing import List, Optional
import numpy as np
import math

# 全局中文设置（确保中文正常显示）
plt.rcParams["font.sans-serif"] = ["SimHei", "WenQuanYi Micro Hei", "AR PL UKai CN", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 震级配色
mag_color_map = {
    "2-2.9": "#ffdd00",
    "3-3.9": "#33bb33", 
    "4-4.9": "#1122bb",
    "5-5.9": "#dd2222",
    "6+": "#9922bb"
}

def get_mag_color(mag):
    """根据震级返回颜色"""
    if mag < 3.0:
        return mag_color_map["2-2.9"]
    elif mag < 4.0:
        return mag_color_map["3-3.9"]
    elif mag < 5.0:
        return mag_color_map["4-4.9"]
    elif mag < 6.0:
        return mag_color_map["5-5.9"]
    else:
        return mag_color_map["6+"]

def get_mag_key(mag):
    """根据震级返回键名"""
    if mag < 3.0:
        return "2-2.9"
    elif mag < 4.0:
        return "3-3.9"
    elif mag < 5.0:
        return "4-4.9"
    elif mag < 6.0:
        return "5-5.9"
    else:
        return "6+"

def plot_modern_earthquake(eq_data: List[List], 
                           save_path: str = "modern_eq_map.png",
                           epicenter_lon: Optional[float] = None,
                           epicenter_lat: Optional[float] = None,
                           radius_km: Optional[float] = None):
    """
    现代地震分布图
    
    Args:
        eq_data: list, 每条 [lon, lat, mag]
        save_path: 输出路径
        epicenter_lon/lat: 震中位置
        radius_km: 显示半径
    """
    # 计算地图范围（扩大范围，确保 100km 圆圈有合理边距）
    if epicenter_lon is not None and epicenter_lat is not None and radius_km is not None:
        # 使用 120km 作为显示范围，给 100km 圆圈留出 20km 边距
        display_radius = max(radius_km + 20, 120)
        lat_range = display_radius / 111.0
        lon_range = display_radius / (111.0 * math.cos(math.radians(epicenter_lat)))
        lon_min = epicenter_lon - lon_range
        lon_max = epicenter_lon + lon_range
        lat_min = epicenter_lat - lat_range
        lat_max = epicenter_lat + lat_range
    else:
        lon_min, lon_max, lat_min, lat_max = 112, 117, 32, 37
    
    # 计算等比例图幅（根据经度/纬度跨度调整，确保 1:1 显示比例）
    # 在 PlateCarree 投影中，经度 1° ≈ 纬度 1°在赤道，但在中纬度需要调整
    # 使用 cos(lat) 来校正经度方向的压缩
    cos_lat = math.cos(math.radians((lat_min + lat_max) / 2))
    extent_ratio = (lon_max - lon_min) / ((lat_max - lat_min) * cos_lat)
    
    # 优化：限制比例范围，避免过度拉伸/压缩
    extent_ratio = np.clip(extent_ratio, 0.8, 2.0)
    
    # 优化：动态基础高度
    base_height = 8
    fig_height = base_height
    fig_width = fig_height * extent_ratio
    
    # 创建 figure（使用 PlateCarree 投影，等比例图幅避免压缩失真）
    fig, ax = plt.subplots(figsize=(fig_width, fig_height), dpi=300, subplot_kw={'projection': ccrs.PlateCarree()})
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
    
    # 添加坐标标注
    ax.set_xticks(np.arange(lon_min, lon_max, 0.5), crs=ccrs.PlateCarree())
    ax.set_yticks(np.arange(lat_min, lat_max, 0.5), crs=ccrs.PlateCarree())
    ax.tick_params(labelsize=8)
    
    # 添加地理要素
    print("添加地理要素...")
    add_geographic_features(
        ax, 
        lon_range=(lon_min, lon_max), 
        lat_range=(lat_min, lat_max),
        show_cities=True,
        show_faults=True,
        show_province=True,
        show_city_boundary=False,
        show_rivers=True
    )
    
    # 白色背景
    ax.set_facecolor('white')
    fig.patch.set_facecolor('white')
    
    # 网格（不显示网格线，只显示标签）
    lon_step = max(0.5, int((lon_max - lon_min) / 5))
    lat_step = max(0.5, int((lat_max - lat_min) / 5))
    # 绘制震中
    if epicenter_lon is not None and epicenter_lat is not None:
        ax.plot(epicenter_lon, epicenter_lat, 'r*', markersize=15, 
                transform=ccrs.PlateCarree(), zorder=100)
        
        # 添加等距圈（20, 50, 100 km，不显示 200km）
        dist_circles = [20, 50, 100]
        for r_km in dist_circles:
            ax.tissot(rad_km=r_km, lons=epicenter_lon, lats=epicenter_lat, 
                     n_samples=300, facecolor="none", edgecolor="#4477dd", 
                     linestyle="--", linewidth=1.2, zorder=3)
            # 标注距离
            offset_lon = epicenter_lon - r_km / 111
            ax.text(offset_lon, epicenter_lat, f"{r_km}km", fontsize=9, 
                   color="#2255bb", transform=ccrs.PlateCarree(), 
                   va="center", fontweight='bold')
    
    # 统计各震级数量（按距离分类）
    mag_counts_20 = {k: 0 for k in mag_color_map.keys()}
    mag_counts_50 = {k: 0 for k in mag_color_map.keys()}
    mag_counts_100 = {k: 0 for k in mag_color_map.keys()}
    mag_counts_all = {k: 0 for k in mag_color_map.keys()}
    
    # 绘制地震点（只显示 100km 范围内的）
    print(f"开始绘制 {len(eq_data)} 个地震点...")
    plotted_count = 0
    for i, (lon, lat, mag) in enumerate(eq_data):
        # 跳过没有震级数据的地震
        if mag is None:
            continue
        
        # 计算距离（使用 Haversine 公式，更准确）
        if epicenter_lon is not None and epicenter_lat is not None:
            # 将经纬度转换为弧度
            lat1, lon1 = math.radians(epicenter_lat), math.radians(epicenter_lon)
            lat2, lon2 = math.radians(lat), math.radians(lon)
            
            # Haversine 公式
            dlat = lat2 - lat1
            dlon = lon2 - lon1
            a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
            c = 2 * math.asin(math.sqrt(a))
            dist = 6371.0 * c  # 地球半径 6371km
        else:
            dist = float('inf')
        
        # 只绘制 100km 范围内的地震
        if dist > 100:
            continue
        
        plotted_count += 1
        
        # 统计（按距离分类）
        key = get_mag_key(mag)
        if dist <= 20:
            mag_counts_20[key] += 1
        if dist <= 50:
            mag_counts_50[key] += 1
        if dist <= 100:
            mag_counts_100[key] += 1
        mag_counts_all[key] += 1
        
        # 绘制地震点
        color = get_mag_color(mag)
        size = 20 + mag * 5  # 震级越大点越大
        ax.scatter(lon, lat, c=color, s=size, edgecolors='white', 
                  linewidths=0.5, transform=ccrs.PlateCarree(), zorder=50, alpha=0.8)
        
        # 标注较大地震（M3.0+）
        if mag >= 3.0:
            ax.text(lon + 0.02, lat + 0.02, f"M{mag:.1f}", fontsize=7, 
                   color='black', transform=ccrs.PlateCarree(), zorder=60,
                   fontweight='bold', bbox=dict(boxstyle='round,pad=0.2', 
                                               facecolor='white', alpha=0.7))
        
        if plotted_count % 100 == 0:
            print(f"  已绘制 {plotted_count} 个 (100km 内)")
    
    print(f"完成绘制 {plotted_count} 个地震点 (100km 内)")
    
    # 打印统计信息（只显示 100km 内）
    print("\n=== 地震统计（100km 内，按距离）===")
    print(f"20km 内：{sum(mag_counts_20.values())}次")
    print(f"  M2.0-2.9: {mag_counts_20['2-2.9']}次")
    print(f"  M3.0-3.9: {mag_counts_20['3-3.9']}次")
    print(f"  M4.0+: {mag_counts_20['4-4.9'] + mag_counts_20['5-5.9'] + mag_counts_20['6+']}次")
    print(f"50km 内：{sum(mag_counts_50.values())}次")
    print(f"  M2.0-2.9: {mag_counts_50['2-2.9']}次")
    print(f"  M3.0-3.9: {mag_counts_50['3-3.9']}次")
    print(f"  M4.0+: {mag_counts_50['4-4.9'] + mag_counts_50['5-5.9'] + mag_counts_50['6+']}次")
    print(f"100km 内：{sum(mag_counts_100.values())}次")
    print(f"  M2.0-2.9: {mag_counts_100['2-2.9']}次")
    print(f"  M3.0-3.9: {mag_counts_100['3-3.9']}次")
    print(f"  M4.0+: {mag_counts_100['4-4.9'] + mag_counts_100['5-5.9'] + mag_counts_100['6+']}次")
    
    # 图例（使用中文）
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='o', color='w', markerfacecolor=mag_color_map["2-2.9"], 
              markersize=8, label='M2.0-2.9'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor=mag_color_map["3-3.9"], 
              markersize=10, label='M3.0-3.9'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor=mag_color_map["4-4.9"], 
              markersize=12, label='M4.0-4.9'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor=mag_color_map["5-5.9"], 
              markersize=14, label='M5.0-5.9'),
        Line2D([0], [0], marker='o', color='w', markerfacecolor=mag_color_map["6+"], 
              markersize=16, label='M6.0 以上')
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=10,
             frameon=True, framealpha=0.9, edgecolor='gray')
    
    # 标题（使用中文）
    if epicenter_lon is not None and epicenter_lat is not None:
        ax.set_title(f"现代地震分布图\n(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N)", 
                    fontsize=14, fontweight='bold', pad=10)
    else:
        ax.set_title("现代地震分布图", fontsize=14, fontweight='bold', pad=10)
    
    # 统计信息（使用中文，只显示 100km 内）
    total_20 = sum(mag_counts_20.values())
    total_50 = sum(mag_counts_50.values())
    total_100 = sum(mag_counts_100.values())
    
    stats_text = (
        f"📊 地震统计 (100km 内)\n"
        f"━━━━━━━━━━━━\n"
        f"• 20km 内：{total_20}次\n"
        f"  - M2.0-2.9: {mag_counts_20['2-2.9']}次\n"
        f"  - M3.0-3.9: {mag_counts_20['3-3.9']}次\n"
        f"  - M4.0+: {mag_counts_20['4-4.9'] + mag_counts_20['5-5.9'] + mag_counts_20['6+']}次\n"
        f"━━━━━━━━━━━━\n"
        f"• 50km 内：{total_50}次\n"
        f"  - M2.0-2.9: {mag_counts_50['2-2.9']}次\n"
        f"  - M3.0-3.9: {mag_counts_50['3-3.9']}次\n"
        f"  - M4.0+: {mag_counts_50['4-4.9'] + mag_counts_50['5-5.9'] + mag_counts_50['6+']}次\n"
        f"━━━━━━━━━━━━\n"
        f"• 100km 内：{total_100}次\n"
        f"  - M2.0-2.9: {mag_counts_100['2-2.9']}次\n"
        f"  - M3.0-3.9: {mag_counts_100['3-3.9']}次\n"
        f"  - M4.0+: {mag_counts_100['4-4.9'] + mag_counts_100['5-5.9'] + mag_counts_100['6+']}次"
    )
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=8,
           verticalalignment='top', fontfamily='sans-serif',
           bbox=dict(boxstyle='round,pad=0.4', facecolor='white', 
                    alpha=0.9, edgecolor='gray'))
    
    plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor='white')
    plt.close(fig)
    print(f"✅ 现代地震图已保存至 {save_path}")


if __name__ == "__main__":
    # 测试数据
    test_eq = [
        [114.4, 34.62, 2.1],
        [114.5, 34.7, 3.5],
        [114.3, 34.5, 4.2],
        [114.6, 34.8, 5.1]
    ]
    
    plot_modern_earthquake(
        test_eq,
        save_path='/tmp/test_modern.png',
        epicenter_lon=114.4,
        epicenter_lat=34.62,
        radius_km=150
    )