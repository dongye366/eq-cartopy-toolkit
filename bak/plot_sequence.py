#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震序列分布图（简化版）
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

# 序列类型配色和标记（使用中文标签）
seq_marker_map = {
    "mainshock": {"marker": "v", "color": "#1122bb", "label": "主余型"},    # 主余型 - 蓝色倒三角
    "isolated": {"marker": "o", "color": "#ffdd00", "label": "孤立型"},       # 孤立型 - 黄色圆
    "swarm": {"marker": "s", "color": "#dd2222", "label": "震群型"}              # 震群型 - 红色方块
}

def plot_earthquake_sequence(seq_data: List[List], 
                             save_path: str = "sequence_map.png",
                             epicenter_lon: Optional[float] = None,
                             epicenter_lat: Optional[float] = None,
                             radius_km: Optional[float] = None):
    """
    地震序列分布图
    
    Args:
        seq_data: list, 每条 [lon, lat, seq_type]
                  seq_type: mainshock/isolated/swarm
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
    
    # 统计各类型数量
    type_counts = {k: 0 for k in seq_marker_map.keys()}
    
    # 绘制地震序列点
    print(f"开始绘制 {len(seq_data)} 个地震序列...")
    for i, (lon, lat, seq_type) in enumerate(seq_data):
        # 统计
        type_counts[seq_type] = type_counts.get(seq_type, 0) + 1
        
        # 获取标记样式
        style = seq_marker_map.get(seq_type, seq_marker_map["isolated"])
        
        # 绘制序列点
        ax.scatter(lon, lat, c=style["color"], s=100, marker=style["marker"], 
                  edgecolors='white', linewidths=1, transform=ccrs.PlateCarree(), 
                  zorder=50, alpha=0.8)
    
    print(f"完成绘制 {len(seq_data)} 个地震序列")
    
    # 图例（使用中文）
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], marker=seq_marker_map["mainshock"]["marker"], color='w', 
              markerfacecolor=seq_marker_map["mainshock"]["color"], markersize=12, 
              label=seq_marker_map["mainshock"]["label"]),
        Line2D([0], [0], marker=seq_marker_map["isolated"]["marker"], color='w', 
              markerfacecolor=seq_marker_map["isolated"]["color"], markersize=12, 
              label=seq_marker_map["isolated"]["label"]),
        Line2D([0], [0], marker=seq_marker_map["swarm"]["marker"], color='w', 
              markerfacecolor=seq_marker_map["swarm"]["color"], markersize=12, 
              label=seq_marker_map["swarm"]["label"])
    ]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=10,
             frameon=True, framealpha=0.9, edgecolor='gray')
    
    # 标题（使用中文）
    if epicenter_lon is not None and epicenter_lat is not None:
        ax.set_title(f"地震序列分布图\n(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N)", 
                    fontsize=14, fontweight='bold', pad=10)
    else:
        ax.set_title("地震序列分布图", fontsize=14, fontweight='bold', pad=10)
    
    # 统计信息（使用中文）
    total_seq = sum(type_counts.values())
    stats_text = (
        f"📊 地震序列统计\n"
        f"━━━━━━━━━━━━\n"
        f"• 总数：{total_seq}个\n"
        f"• 主余型：{type_counts.get('mainshock', 0)}个\n"
        f"• 孤立型：{type_counts.get('isolated', 0)}个\n"
        f"• 震群型：{type_counts.get('swarm', 0)}个"
    )
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=9,
           verticalalignment='top', fontfamily='sans-serif',
           bbox=dict(boxstyle='round,pad=0.4', facecolor='white', 
                    alpha=0.9, edgecolor='gray'))
    
    plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor='white')
    plt.close(fig)
    print(f"✅ 地震序列图已保存至 {save_path}")


if __name__ == "__main__":
    # 测试数据
    test_seq = [
        [114.4, 34.62, "mainshock"],
        [114.5, 34.7, "isolated"],
        [114.3, 34.5, "swarm"]
    ]
    
    plot_earthquake_sequence(
        test_seq,
        save_path='/tmp/test_sequence.png',
        epicenter_lon=114.4,
        epicenter_lat=34.62,
        radius_km=150
    )