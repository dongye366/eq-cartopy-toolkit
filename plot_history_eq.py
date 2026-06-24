#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
历史地震分布图（简化版）
"""

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from geographic_features import add_geographic_features
import cartopy.crs as ccrs
import matplotlib.ticker as mticker
from typing import List, Optional
import numpy as np

# 全局中文设置（确保中文正常显示）
plt.rcParams["font.sans-serif"] = ["SimHei", "WenQuanYi Micro Hei", "AR PL UKai CN", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 历史地震震级配色
hist_color_map = {
    "5-5.9": "#ffdd00",
    "6-6.9": "#33bb33",
    "7-7.9": "#1122bb",
    "8+": "#dd2222"
}

def get_hist_mag_color(mag):
    """根据震级返回颜色"""
    if mag < 6.0:
        return hist_color_map["5-5.9"]
    elif mag < 7.0:
        return hist_color_map["6-6.9"]
    elif mag < 8.0:
        return hist_color_map["7-7.9"]
    else:
        return hist_color_map["8+"]

def plot_history_earthquake(hist_eq_data: List[List], 
                            save_path: str = "history_eq_map.png",
                            epicenter_lon: Optional[float] = None,
                            epicenter_lat: Optional[float] = None,
                            radius_km: Optional[float] = None):
    """
    历史地震分布图（M5.0+）
    
    Args:
        hist_eq_data: list, 每条 [lon, lat, mag]
        save_path: 输出路径
        epicenter_lon/lat: 震中位置
        radius_km: 显示半径
    """
    # 计算地图范围
    if epicenter_lon is not None and epicenter_lat is not None and radius_km is not None:
        import math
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
    
    # 统计各震级数量
    mag_counts = {k: 0 for k in hist_color_map.keys()}
    
    # 绘制历史地震点
    print(f"开始绘制 {len(hist_eq_data)} 个历史地震点...")
    for i, (lon, lat, mag) in enumerate(hist_eq_data):
        # 跳过没有震级数据的地震
        if mag is None:
            continue
            
        # 统计
        if mag < 6.0:
            mag_counts["5-5.9"] += 1
        elif mag < 7.0:
            mag_counts["6-6.9"] += 1
        elif mag < 8.0:
            mag_counts["7-7.9"] += 1
        else:
            mag_counts["8+"] += 1
        
        # 绘制历史地震点（用正方形区分）
        color = get_hist_mag_color(mag)
        size = 100 + (mag - 5) * 50  # 震级越大点越大
        ax.scatter(lon, lat, c=color, s=size, marker='s', edgecolors='white', 
                  linewidths=1, transform=ccrs.PlateCarree(), zorder=50, alpha=0.8)
        
        # 标注历史地震（所有 M5.0+ 都标注）
        ax.text(lon + 0.03, lat + 0.03, f"M{mag:.1f}", fontsize=8, 
               color='black', transform=ccrs.PlateCarree(), zorder=60,
               fontweight='bold', bbox=dict(boxstyle='round,pad=0.2', 
                                           facecolor='white', alpha=0.8))
    
    print(f"完成绘制 {len(hist_eq_data)} 个历史地震点")
    
    # 图例（使用中文）
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker='s', color='w', markerfacecolor=hist_color_map["5-5.9"], 
              markersize=10, label='M5.0-5.9'),
        Line2D([0], [0], marker='s', color='w', markerfacecolor=hist_color_map["6-6.9"], 
              markersize=12, label='M6.0-6.9'),
        Line2D([0], [0], marker='s', color='w', markerfacecolor=hist_color_map["7-7.9"], 
              markersize=14, label='M7.0-7.9'),
        Line2D([0], [0], marker='s', color='w', markerfacecolor=hist_color_map["8+"], 
              markersize=16, label='M8.0 以上')
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=10,
             frameon=True, framealpha=0.9, edgecolor='gray')
    
    # 标题（使用中文）
    if epicenter_lon is not None and epicenter_lat is not None:
        ax.set_title(f"历史地震分布图 (M5.0 以上)\n(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N)", 
                    fontsize=14, fontweight='bold', pad=10)
    else:
        ax.set_title("历史地震分布图 (M5.0 以上)", fontsize=14, fontweight='bold', pad=10)
    
    # 统计信息（使用中文）
    total_eq = sum(mag_counts.values())
    stats_text = (
        f"📊 历史强震统计 (M5.0+)\n"
        f"━━━━━━━━━━━━\n"
        f"• 总数：{total_eq}次\n"
        f"• M5.0-5.9: {mag_counts['5-5.9']}次\n"
        f"• M6.0-6.9: {mag_counts['6-6.9']}次\n"
        f"• M7.0-7.9: {mag_counts['7-7.9']}次\n"
        f"• M8.0 以上：{mag_counts['8+']}次"
    )
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=9,
           verticalalignment='top', fontfamily='sans-serif',
           bbox=dict(boxstyle='round,pad=0.4', facecolor='white', 
                    alpha=0.9, edgecolor='gray'))
    
    plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor='white')
    plt.close(fig)
    print(f"✅ 历史地震图已保存至 {save_path}")


if __name__ == "__main__":
    # 测试数据
    test_hist = [
        [114.0, 34.5, 5.5],
        [114.8, 35.0, 6.2],
        [113.5, 34.0, 7.1]
    ]
    
    plot_history_earthquake(
        test_hist,
        save_path='/tmp/test_history.png',
        epicenter_lon=114.4,
        epicenter_lat=34.62,
        radius_km=150
    )