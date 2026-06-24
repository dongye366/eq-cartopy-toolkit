import numpy as np
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.ticker as mticker
from cartopy.io.shapereader import Reader as ShapeReader
from typing import Optional, Tuple
import os

# 配置 cartopy 使用本地数据
CARTOPY_DATA_DIR = os.path.expanduser("~/.local/share/cartopy")
if os.path.exists(CARTOPY_DATA_DIR):
    import cartopy
    cartopy.config['data_dir'] = CARTOPY_DATA_DIR

# 全局中文设置（优先使用 SimHei，备用 WenQuanYi）
plt.rcParams["font.sans-serif"] = ["SimHei", "WenQuanYi Micro Hei", "AR PL UKai CN"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.monospace"] = ["SimHei", "WenQuanYi Micro Hei"]  # 等宽字体也支持中文

# 本地地理数据路径
LOCAL_DATA_DIR = "/home/yr/database"
HENAN_BOUNDARY_FILE = os.path.join(LOCAL_DATA_DIR, "boundary", "11-henan.txt")

# Cartopy 缓存路径（使用用户提供的缓存位置）
# Natural Earth 数据已缓存到 Cartopy 默认位置
NE_LOCAL_DIR = os.path.expanduser("~/.local/share/cartopy/shapefiles/natural_earth")

# 验证目录是否存在
if not os.path.exists(NE_LOCAL_DIR):
    print(f"警告：未找到 Natural Earth 数据目录：{NE_LOCAL_DIR}")
    print("将尝试在线下载数据（可能需要较长时间）")
else:
    print(f"✅ 使用本地 Natural Earth 数据：{NE_LOCAL_DIR}")

# 默认中心震中与范围（可动态调整）
DEFAULT_LON_CENTER = 114.8
DEFAULT_LAT_CENTER = 34.3
DEFAULT_LON_MIN, DEFAULT_LON_MAX = 112.5, 117.0
DEFAULT_LAT_MIN, DEFAULT_LAT_MAX = 32.0, 36.5
DEFAULT_DIST_CIRCLES = [20, 50, 100, 200]  # 等距圈半径 km


def calculate_map_extent(epicenter_lon: float, 
                         epicenter_lat: float,
                         radius_km: float = 150.0) -> Tuple[float, float, float, float]:
    """
    根据震中位置和半径计算地图显示范围
    
    Args:
        epicenter_lon: 震中经度
        epicenter_lat: 震中纬度
        radius_km: 显示半径（公里）
        
    Returns:
        (lon_min, lon_max, lat_min, lat_max)
    """
    # 1 度纬度 ≈ 111km, 1 度经度 ≈ 111km * cos(lat)
    import math
    lat_range = radius_km / 111.0
    lon_range = radius_km / (111.0 * math.cos(math.radians(epicenter_lat)))
    
    lon_min = epicenter_lon - lon_range
    lon_max = epicenter_lon + lon_range
    lat_min = epicenter_lat - lat_range
    lat_max = epicenter_lat + lat_range
    
    return lon_min, lon_max, lat_min, lat_max


def create_base_figure(figsize: Tuple[int, int] = (10, 10), 
                       dpi: int = 150,
                       epicenter_lon: Optional[float] = None,
                       epicenter_lat: Optional[float] = None,
                       radius_km: Optional[float] = None) -> Tuple[plt.Figure, ccrs.Mercator]:
    """
    创建基础画布 + 墨卡托投影轴
    
    Args:
        figsize: 图像大小
        dpi: 分辨率
        epicenter_lon: 震中经度（可选，动态调整）
        epicenter_lat: 震中纬度（可选，动态调整）
        radius_km: 显示半径（可选，动态调整范围）
        
    Returns:
        (fig, ax) 图像和坐标轴对象
    """
    # 确定中心点和范围
    lon_center = epicenter_lon if epicenter_lon is not None else DEFAULT_LON_CENTER
    lat_center = epicenter_lat if epicenter_lat is not None else DEFAULT_LAT_CENTER
    
    if radius_km is not None:
        # 动态计算范围
        lon_min, lon_max, lat_min, lat_max = calculate_map_extent(
            lon_center, lat_center, radius_km
        )
    else:
        # 使用默认范围
        lon_min, lon_max = DEFAULT_LON_MIN, DEFAULT_LON_MAX
        lat_min, lat_max = DEFAULT_LAT_MIN, DEFAULT_LAT_MAX
    
    fig = plt.figure(figsize=figsize, dpi=dpi)
    ax = fig.add_subplot(111, projection=ccrs.Mercator())
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())
    
    # 保存中心点信息到 ax 属性，供后续函数使用
    ax.epicenter_lon = lon_center
    ax.epicenter_lat = lat_center
    
    return fig, ax


def draw_base_layer(ax: ccrs.Mercator,
                    dist_circles: Optional[list] = None):
    """
    绘制基础地理图层：省界、海岸线、网格、地级市标注
    
    Args:
        ax: 坐标轴对象
        dist_circles: 等距圈半径列表（可选）
    """
    # 获取中心点
    lon_center = getattr(ax, 'epicenter_lon', DEFAULT_LON_CENTER)
    lat_center = getattr(ax, 'epicenter_lat', DEFAULT_LAT_CENTER)
    
    def get_local_feature(category, name, resolution):
        """优先使用本地 Natural Earth 数据，无数据则返回 None"""
        # Cartopy 文件命名：ne_{resolution}_{name}.shp
        shapefile_pattern = f"ne_{resolution}_{name}.shp"
        local_shape_dir = os.path.join(NE_LOCAL_DIR, category)
        
        if os.path.exists(local_shape_dir):
            shapefile = os.path.join(local_shape_dir, shapefile_pattern)
            if os.path.exists(shapefile):
                try:
                    # 读取几何数据并过滤无效项
                    reader = ShapeReader(shapefile)
                    geometries = [geom for geom in reader.geometries() if geom is not None]
                    
                    if not geometries:
                        print(f"警告：{shapefile} 无有效几何数据，跳过")
                        return None
                    
                    feature = cfeature.ShapelyFeature(geometries, ccrs.PlateCarree())
                    return feature
                except Exception as e:
                    print(f"警告：加载 {shapefile} 失败：{e}，跳过")
                    return None
        
        # 无本地数据，返回 None（不下载在线数据）
        return None
    
    # 陆地底色（使用本地 50m 数据）- 改为白色（无底图效果）
    land_feature = get_local_feature('physical', 'land', '50m')
    if land_feature:
        ax.add_feature(land_feature, facecolor="#ffffff", zorder=0)
    
    # 海洋底色 - 改为白色（无底图效果）
    ocean_feature = get_local_feature('physical', 'ocean', '50m')
    if ocean_feature:
        ax.add_feature(ocean_feature, facecolor="#ffffff", zorder=0)
    
    # 国界（使用本地 50m 数据）
    boundary_feature = get_local_feature('cultural', 'admin_0_boundary_lines_land', '50m')
    if boundary_feature:
        ax.add_feature(boundary_feature, edgecolor="black", linewidth=1.0, zorder=2)
    
    # 省界（优先 10m，缺失则用 50m，仍缺失则跳过）
    province_feature = get_local_feature('cultural', 'admin_1_states_provinces_lines', '10m')
    if not province_feature:
        province_feature = get_local_feature('cultural', 'admin_1_states_provinces_lines', '50m')
    if province_feature:
        ax.add_feature(province_feature, edgecolor="gray", linewidth=0.6, zorder=2)
    
    # 海岸线（使用本地 50m 数据）
    coast_feature = get_local_feature('physical', 'coastline', '50m')
    if coast_feature:
        ax.add_feature(coast_feature, edgecolor='black', linewidth=0.8, zorder=2)
    
    # 水系（河流、湖泊）- 使用本地 50m 数据
    river_feature = get_local_feature('physical', 'rivers_lake_centerlines', '50m')
    if river_feature:
        ax.add_feature(river_feature, edgecolor="#4da6ff", linewidth=0.5, zorder=1)
    
    lake_feature = get_local_feature('physical', 'lakes', '50m')
    if lake_feature:
        ax.add_feature(lake_feature, facecolor="#a8d8ff", edgecolor="#4da6ff", linewidth=0.3, zorder=1)
    
    # 经纬度网格（根据范围动态调整）- 优化样式
    lon_min, lon_max = int(ax.get_extent()[0]), int(ax.get_extent()[1])
    lat_min, lat_max = int(ax.get_extent()[2]), int(ax.get_extent()[3])
    
    gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True, lw=0.8, alpha=0.6, 
                     color='gray', linestyle='-', zorder=3)
    gl.xlocator = mticker.FixedLocator(np.arange(lon_min, lon_max + 1, 1))
    gl.ylocator = mticker.FixedLocator(np.arange(lat_min, lat_max + 1, 1))
    gl.top_labels = False
    gl.right_labels = False
    gl.xlabels = True
    gl.ylabels = True
    gl.xlabel_style = {'size': 10, 'color': '#333333', 'fontfamily': 'sans-serif'}
    gl.ylabel_style = {'size': 10, 'color': '#333333', 'fontfamily': 'sans-serif'}
    
    # 绘制等震中距虚线圈
    circles = dist_circles if dist_circles is not None else DEFAULT_DIST_CIRCLES
    for r_km in circles:
        ax.tissot(rad_km=r_km, lons=lon_center, lats=lat_center, n_samples=300,
                  facecolor="none", edgecolor="#4477dd", linestyle="--", linewidth=1.2, zorder=3)
        # 标注距离文字
        offset_lon = lon_center - r_km / 111
        ax.text(offset_lon, lat_center, f"{r_km}km", fontsize=9, color="#2255bb",
                transform=ccrs.PlateCarree(), va="center", fontweight='bold')
    
    # 主震五角星（更醒目）
    ax.plot(lon_center, lat_center, "*", c="#ff4400", markersize=18, 
            markeredgecolor="red", markeredgewidth=1.5,
            transform=ccrs.PlateCarree(), zorder=10)
    # 标注震中
    ax.text(lon_center + 0.05, lat_center + 0.05, "震中", fontsize=10, color="red",
            transform=ccrs.PlateCarree(), fontweight='bold')


def draw_fault_lines(ax: ccrs.Mercator, fault_shp_path: Optional[str] = None):
    """
    绘制灰色断层线，无 shp 则模拟简易断层示意
    
    Args:
        ax: 坐标轴对象
        fault_shp_path: 断层 SHP 文件路径（可选）
    """
    # 尝试使用本地断层数据
    local_fault_path = os.path.join(LOCAL_DATA_DIR, "stafault")
    if os.path.exists(local_fault_path) and fault_shp_path is None:
        # 查找.shp 文件
        for f in os.listdir(local_fault_path):
            if f.endswith('.shp'):
                fault_shp_path = os.path.join(local_fault_path, f)
                break
    
    if fault_shp_path is not None and os.path.exists(fault_shp_path):
        reader = ShapeReader(fault_shp_path)
        ax.add_geometries(reader.geometries(), crs=ccrs.PlateCarree(),
                          edgecolor="#888888", facecolor="none", linewidth=0.8, zorder=1)
    else:
        # 模拟区域断层示意线（替代真实 shp）
        fault_lines = [
            [[112.6, 36.4], [116.8, 35.8]],  # 太行山前断裂带
            [[113.0, 35.2], [116.5, 34.8]],  # 郑州 - 开封断裂
            [[112.8, 34.0], [116.2, 33.2]],  # 许昌 - 漯河断裂
            [[114.0, 32.2], [115.5, 36.3]],  # 南北向断裂
            [[112.5, 33.5], [113.5, 34.2]],  # 平顶山附近断裂
        ]
        for line in fault_lines:
            lons = [p[0] for p in line]
            lats = [p[1] for p in line]
            ax.plot(lons, lats, c="#999999", lw=0.6, linestyle='-', 
                   transform=ccrs.PlateCarree(), zorder=1, alpha=0.7)


def draw_city_labels(ax: ccrs.Mercator):
    """绘制地级市空心圆圈 + 地名"""
    city_list = [
        ("长治", 113.1, 36.2), ("安阳", 114.4, 36.1), ("濮阳", 115.0, 35.7),
        ("菏泽", 115.5, 35.3), ("济宁", 116.6, 35.4), ("焦作", 113.2, 35.2),
        ("新乡", 113.9, 35.3), ("开封", 114.3, 34.8), ("商丘", 115.6, 34.4),
        ("许昌", 113.8, 34.0), ("周口", 114.7, 33.6), ("漯河", 114.0, 33.5),
        ("平顶山", 113.2, 33.7), ("驻马店", 114.0, 33.0), ("信阳", 114.1, 32.1),
        ("洛阳", 112.4, 34.6), ("晋城", 112.8, 35.5), ("南阳", 112.5, 33.0),
        ("亳州", 115.8, 33.8), ("阜阳", 115.8, 32.9), ("淮北", 116.8, 33.9),
        ("宿州", 116.9, 33.6), ("六安", 116.5, 31.7), ("随州", 113.4, 31.7),
        ("济源", 112.3, 35.1),
        # 县级市
        ("宝丰", 113.16, 33.82), ("鲁山", 112.6, 33.85), ("郏县", 113.3, 33.95),
        ("叶县", 113.5, 33.65), ("舞钢", 113.55, 33.75), ("临汝", 112.65, 34.05)
    ]
    
    # 获取地图范围
    extent = ax.get_extent()
    lon_min, lon_max, lat_min, lat_max = extent
    
    for name, lon, lat in city_list:
        # 只在地图范围内绘制城市
        if lon_min <= lon <= lon_max and lat_min <= lat <= lat_max:
            # 判断是否为震中附近城市（宝丰）
            is_epicenter_city = (name == "宝丰")
            
            if is_epicenter_city:
                # 震中所在城市用红色圆圈
                ax.plot(lon, lat, "o", mfc="#ffcccc", mec="red", markersize=6, 
                       transform=ccrs.PlateCarree(), zorder=5)
                ax.text(lon+0.03, lat, name, fontsize=10, transform=ccrs.PlateCarree(), 
                       va="center", color="red", fontweight='bold')
            else:
                # 其他城市用黑色圆圈
                ax.plot(lon, lat, "o", mfc="white", mec="black", markersize=3, 
                       transform=ccrs.PlateCarree(), zorder=5)
                ax.text(lon+0.06, lat, name, fontsize=8, transform=ccrs.PlateCarree(), 
                       va="center", color="black")
