#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地理要素加载模块
为 Cartopy 地震图添加水系、城市、省界、断裂、市界等地理要素
"""

import os
import numpy as np
from typing import List, Tuple, Optional
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import matplotlib.lines as mlines
import matplotlib.patches as mpatches

# 地理数据路径
GEO_DATA_DIR = "/home/yr/database/huishang"
WATER_DATA_DIR = "/home/yr/database/水系"

def load_city_names(filepath: str) -> List[Tuple[float, float, str]]:
    """
    加载城市名称数据
    格式：经度 纬度 代码 城市名
    返回：[(lon, lat, name), ...]
    """
    cities = []
    try:
        with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                parts = line.strip().split()
                if len(parts) >= 4:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        name = parts[3]
                        cities.append((lon, lat, name))
                    except:
                        continue
    except Exception as e:
        print(f"⚠️ 加载城市数据失败：{e}")
    return cities

def load_fault_lines(filepath: str) -> List[List[Tuple[float, float]]]:
    """
    加载断裂线数据（GMT 格式）
    格式：
    > 断裂名
    经度 纬度
    经度 纬度
    返回：[[(lon, lat), ...], ...] 每个断裂线是一个点列表
    """
    faults = []
    current_fault = []
    try:
        with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line.startswith('>'):
                    if current_fault:
                        faults.append(current_fault)
                    current_fault = []
                else:
                    parts = line.split()
                    if len(parts) >= 2:
                        try:
                            lon = float(parts[0])
                            lat = float(parts[1])
                            current_fault.append((lon, lat))
                        except:
                            continue
            if current_fault:
                faults.append(current_fault)
    except Exception as e:
        print(f"⚠️ 加载断裂数据失败：{e}")
    return faults

def load_province_boundaries(filepath: str) -> List[List[Tuple[float, float]]]:
    """
    加载省界数据（GMT 格式）
    返回：[[(lon, lat), ...], ...]
    """
    boundaries = []
    current_boundary = []
    try:
        with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line.startswith('>'):
                    if current_boundary:
                        boundaries.append(current_boundary)
                    current_boundary = []
                else:
                    parts = line.split()
                    if len(parts) >= 2:
                        try:
                            lon = float(parts[0])
                            lat = float(parts[1])
                            current_boundary.append((lon, lat))
                        except:
                            continue
            if current_boundary:
                boundaries.append(current_boundary)
    except Exception as e:
        print(f"⚠️ 加载省界数据失败：{e}")
    return boundaries

def load_city_boundaries(filepath: str) -> List[List[Tuple[float, float]]]:
    """
    加载市界数据（GMT 格式）
    返回：[[(lon, lat), ...], ...]
    """
    boundaries = []
    current_boundary = []
    try:
        with open(filepath, 'r', encoding='gbk', errors='ignore') as f:
            for line in f:
                line = line.strip()
                if line.startswith('>'):
                    if current_boundary:
                        boundaries.append(current_boundary)
                    current_boundary = []
                else:
                    parts = line.split()
                    if len(parts) >= 2:
                        try:
                            lon = float(parts[0])
                            lat = float(parts[1])
                            current_boundary.append((lon, lat))
                        except:
                            continue
            if current_boundary:
                boundaries.append(current_boundary)
    except Exception as e:
        print(f"⚠️ 加载市界数据失败：{e}")
    return boundaries

def load_local_waterways():
    """
    加载本地水系 Shapefile 数据
    返回：(river_feature, lake_feature) 元组
    """
    import cartopy.feature as cfeature
    from cartopy.io.shapereader import Reader
    
    river_feature = None
    lake_feature = None
    
    try:
        # 加载河流线数据
        river_shp = f"{WATER_DATA_DIR}/waterway_line.shp"
        if os.path.exists(river_shp):
            river_geometries = list(Reader(river_shp).geometries())
            river_feature = cfeature.ShapelyFeature(
                river_geometries, 
                ccrs.PlateCarree(),
                edgecolor='steelblue',  # 标准水系颜色：钢蓝色
                facecolor='none',
                linewidth=0.8,
                alpha=0.7
            )
            print(f"✅ 已加载本地河流数据：{len(river_geometries)} 条")
        else:
            print(f"⚠️ 未找到河流数据：{river_shp}")
    except Exception as e:
        print(f"⚠️ 加载河流数据失败：{e}")
    
    try:
        # 加载湖泊面数据
        lake_shp = f"{WATER_DATA_DIR}/waterway_polygon.shp"
        if os.path.exists(lake_shp):
            lake_geometries = list(Reader(lake_shp).geometries())
            lake_feature = cfeature.ShapelyFeature(
                lake_geometries,
                ccrs.PlateCarree(),
                edgecolor='steelblue',
                facecolor='lightblue',  # 浅蓝色填充
                linewidth=0.5,
                alpha=0.6
            )
            print(f"✅ 已加载本地湖泊数据：{len(lake_geometries)} 个")
        else:
            print(f"⚠️ 未找到湖泊数据：{lake_shp}")
    except Exception as e:
        print(f"⚠️ 加载湖泊数据失败：{e}")
    
    return river_feature, lake_feature

def add_geographic_features(ax, lon_range: Tuple[float, float], lat_range: Tuple[float, float], 
                           show_cities: bool = True, show_faults: bool = True,
                           show_province: bool = True, show_city_boundary: bool = False,
                           show_rivers: bool = True):
    """
    在地图轴上添加地理要素
    
    参数：
        ax: Cartopy 坐标轴
        lon_range: (min_lon, max_lon)
        lat_range: (min_lat, max_lat)
        show_cities: 是否显示城市名
        show_faults: 是否显示断裂线
        show_province: 是否显示省界
        show_city_boundary: 是否显示市界
        show_rivers: 是否显示水系
    """
    
    # 1. 添加水系（使用本地 Shapefile 数据）
    if show_rivers:
        print("加载本地水系数据...")
        river_feature, lake_feature = load_local_waterways()
        
        if river_feature:
            ax.add_feature(river_feature, zorder=2)
        if lake_feature:
            ax.add_feature(lake_feature, zorder=2)
    
    # 2. 加载并绘制城市名称
    if show_cities:
        cities = load_city_names(f"{GEO_DATA_DIR}/huabei-city.txt")
        for lon, lat, name in cities:
            # 只绘制在范围内的城市
            if lon_range[0] <= lon <= lon_range[1] and lat_range[0] <= lat <= lat_range[1]:
                # 标准城市标注：黑色粗体，白色半透明背景
                ax.text(lon, lat, name, transform=ccrs.PlateCarree(),
                       fontsize=9, fontweight='bold', color='black',
                       ha='center', va='center', zorder=10,
                       bbox=dict(boxstyle='round,pad=0.25', 
                               facecolor='white', alpha=0.85, 
                               edgecolor='gray', linewidth=0.5))
    
    # 3. 加载并绘制断裂线
    if show_faults:
        faults = load_fault_lines(f"{GEO_DATA_DIR}/hafault_all.txt")
        for fault in faults:
            if len(fault) < 2:
                continue
            lons = [p[0] for p in fault]
            lats = [p[1] for p in fault]
            # 检查是否与显示范围有交集
            if (max(lons) >= lon_range[0] and min(lons) <= lon_range[1] and
                max(lats) >= lat_range[0] and min(lats) <= lat_range[1]):
                # 标准断裂线颜色：深红色实线
                ax.plot(lons, lats, transform=ccrs.PlateCarree(),
                       color='#8B0000',  # 深红色 (DarkRed)
                       linewidth=1.5, linestyle='-', alpha=0.8, zorder=5,
                       label='_nolegend_')
    
    # 4. 加载并绘制省界
    if show_province:
        provinces = load_province_boundaries(f"{GEO_DATA_DIR}/shengjie.dat")
        for boundary in provinces:
            if len(boundary) < 2:
                continue
            lons = [p[0] for p in boundary]
            lats = [p[1] for p in boundary]
            # 检查是否与显示范围有交集
            if (max(lons) >= lon_range[0] and min(lons) <= lon_range[1] and
                max(lats) >= lat_range[0] and min(lats) <= lat_range[1]):
                # 标准省界颜色：深绿色虚线
                ax.plot(lons, lats, transform=ccrs.PlateCarree(),
                       color='#006400',  # 深绿色 (DarkGreen)
                       linewidth=2.0, linestyle='--', alpha=0.7, zorder=4,
                       label='_nolegend_')
    
    # 5. 加载并绘制市界
    if show_city_boundary:
        cities_boundary = load_city_boundaries(f"{GEO_DATA_DIR}/shijie.txt")
        for boundary in cities_boundary:
            if len(boundary) < 2:
                continue
            lons = [p[0] for p in boundary]
            lats = [p[1] for p in boundary]
            # 检查是否与显示范围有交集
            if (max(lons) >= lon_range[0] and min(lons) <= lon_range[1] and
                max(lats) >= lat_range[0] and min(lats) <= lat_range[1]):
                # 标准市界颜色：蓝色点线
                ax.plot(lons, lats, transform=ccrs.PlateCarree(),
                       color='#0000FF',  # 蓝色
                       linewidth=1.0, linestyle=':', alpha=0.5, zorder=3,
                       label='_nolegend_')

def add_geographic_legend(ax):
    """
    添加地理要素图例（简单版本）
    """
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    
    # 简单图例
    handles = [
        Line2D([0], [0], color='steelblue', lw=1, label='河流'),
        Patch(facecolor='lightblue', edgecolor='steelblue', label='湖泊'),
        Line2D([0], [0], color='black', lw=0, marker='o', markersize=5, 
               markerfacecolor='white', markeredgecolor='gray', label='城市'),
        Line2D([0], [0], color='#8B0000', lw=2, label='断裂'),
        Line2D([0], [0], color='#006400', lw=2, ls='--', label='省界')
    ]
    
    ax.legend(handles=handles, loc='upper right', fontsize=8,
             frameon=True, facecolor='white', edgecolor='gray',
             framealpha=0.9)
