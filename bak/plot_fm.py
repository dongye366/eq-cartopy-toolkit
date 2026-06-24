#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
震源机制解绘图脚本（简化版，确保 beachball 正常显示）
"""

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from geographic_features import add_geographic_features
import cartopy.crs as ccrs
import matplotlib.ticker as mticker
from obspy.imaging.beachball import beach
from typing import List, Optional
import matplotlib.patches as mpatches
import numpy as np

# 全局中文设置（确保中文正常显示）
plt.rcParams["font.sans-serif"] = ["SimHei", "WenQuanYi Micro Hei", "AR PL UKai CN", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 断层类型配色
fm_color_map = {
    "strike": "#3498db",    # 走滑 - 蓝色
    "reverse": "#e74c3c",   # 逆冲 - 红色
    "normal": "#2ecc71"     # 正断 - 绿色
}

def plot_focal_mechanism(fm_data: List[List], 
                         save_path: str = "fm_map.png",
                         epicenter_lon: Optional[float] = None,
                         epicenter_lat: Optional[float] = None,
                         radius_km: Optional[float] = None,
                         title: Optional[str] = None):
    """
    震源机制解沙滩球绘图（简化版）
    
    Args:
        fm_data: list, 每条 [lon, lat, strike, dip, rake, fm_type]
        save_path: 输出图片路径
        epicenter_lon: 震中经度
        epicenter_lat: 震中纬度
        radius_km: 显示半径
        title: 自定义标题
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
    
    # 优化：限制比例范围，避免过度拉伸/压缩（核心修改）
    extent_ratio = np.clip(extent_ratio, 0.8, 2.0)  # 宽高比限制在 0.8~2.0
    
    # 优化：动态调整基础高度，避免固定值导致比例失调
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
    
    # 设置白色背景
    ax.set_facecolor('white')
    fig.patch.set_facecolor('white')
    
    # 网格（不显示网格线，只显示标签）
    lon_step = max(0.5, int((lon_max - lon_min) / 5))
    lat_step = max(0.5, int((lat_max - lat_min) / 5))
    # 绘制震中（红色五角星）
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
        print(f"已绘制震中：({epicenter_lon}, {epicenter_lat})")
    
    # 统计各类型数量
    type_counts = {k: 0 for k in fm_color_map.keys()}
    
    # 绘制沙滩球
    print(f"开始绘制 {len(fm_data)} 个震源机制解...")
    for i, (lon, lat, strk, dip, rake, ftype) in enumerate(fm_data):
        type_counts[ftype] = type_counts.get(ftype, 0) + 1
        
        # 创建 beachball（小尺寸，黑色边框）
        bb = beach([strk, dip, rake], xy=(lon, lat), width=0.15, linewidth=1, 
                   edgecolor='black')
        
        # 标准震源机制解配色：
        # - 压缩区（P 轴）：深色（对应断层类型）
        # - 伸展区（T 轴）：白色
        colors = bb.get_facecolors()
        if len(colors) >= 2:
            # 压缩区改为断层类型的深色
            rgba_color = plt.cm.colors.to_rgba(fm_color_map[ftype])
            # 降低亮度，使其看起来更深
            dark_color = [rgba_color[0] * 0.6, rgba_color[1] * 0.6, rgba_color[2] * 0.6, 1.0]
            colors[0] = dark_color
            # 伸展区保持白色
            colors[1] = [1.0, 1.0, 1.0, 1.0]  # 白色
            bb.set_facecolors(colors)
        
        bb.set_zorder(50)
        ax.add_collection(bb)
        
        if (i + 1) % 50 == 0:
            print(f"  已绘制 {i + 1}/{len(fm_data)} 个")
    
    print(f"完成绘制 {len(fm_data)} 个震源机制解")
    
    # 图例（使用中文）
    legend_patches = [
        mpatches.Circle((0, 0), radius=0.1, facecolor=fm_color_map["strike"], 
                       edgecolor='black', linewidth=1.5, label="走滑断层"),
        mpatches.Circle((0, 0), radius=0.1, facecolor=fm_color_map["reverse"], 
                       edgecolor='black', linewidth=1.5, label="逆冲断层"),
        mpatches.Circle((0, 0), radius=0.1, facecolor=fm_color_map["normal"], 
                       edgecolor='black', linewidth=1.5, label="正断层")
    ]
    ax.legend(handles=legend_patches, loc='lower right', fontsize=10,
             frameon=True, framealpha=0.9, edgecolor='gray')
    
    # 标题（使用中文）
    if title is None:
        if epicenter_lon is not None and epicenter_lat is not None:
            ax.set_title(f"震源机制解分布图\n(震中：{epicenter_lon:.2f}°E, {epicenter_lat:.2f}°N)", 
                        fontsize=14, fontweight='bold', pad=10)
        else:
            ax.set_title("震源机制解分布图", fontsize=14, fontweight='bold', pad=10)
    else:
        ax.set_title(title, fontsize=14, fontweight='bold', pad=10)
    
    # 统计信息（使用中文）
    total_fm = sum(type_counts.values())
    stats_text = (
        f"📊 震源机制解统计\n"
        f"━━━━━━━━━━━━\n"
        f"• 总数：{total_fm}个\n"
        f"• 走滑断层：{type_counts['strike']}个\n"
        f"• 逆冲断层：{type_counts['reverse']}个\n"
        f"• 正断层：{type_counts['normal']}个\n"
        f"• 主导类型：{max(type_counts, key=type_counts.get).replace('_', ' ')}"
    )
    ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, fontsize=9,
           verticalalignment='top', fontfamily='sans-serif',
           bbox=dict(boxstyle='round,pad=0.4', facecolor='white', 
                    alpha=0.9, edgecolor='gray'))
    
    # 保存
    plt.savefig(save_path, dpi=300, bbox_inches="tight", facecolor='white')
    plt.close(fig)
    print(f"✅ 震源机制图已保存至 {save_path}")


# 测试
if __name__ == "__main__":
    test_fm = [
        [113.69, 34.455, 309.0, 90.0, 80.0, 'reverse'],
        [112.876, 34.712, 100.0, 72.0, -64.0, 'normal'],
        [113.244, 33.825, 192.0, 32.0, 131.0, 'reverse'],
        [114.4, 34.62, 270, 45, 0, 'strike']
    ]
    
    plot_focal_mechanism(
        test_fm,
        save_path='/tmp/test_fm_simple.png',
        epicenter_lon=114.4,
        epicenter_lat=34.62,
        radius_km=150
    )
    print("测试完成")