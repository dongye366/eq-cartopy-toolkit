# eq_cartopy_toolkit 地震图件生成工具

## 概述

基于 Cartopy 的地震图件生成工具包，支持动态震中参数和地震数据库 API 集成。

## 核心改造（2026-06-19）

### 1. API 接口集成
- **新增文件**: `api_client.py`
- **API 地址**: http://10.41.9.131:8000
- **认证方式**: Bearer Token
- **核心功能**:
  - 按区域查询地震目录
  - 按震中经纬度 + 半径查询周边地震
  - 河南省精确查询（双重过滤）
  - 数据格式转换（适配绘图）

### 2. 动态震中参数
- **base_map.py**: 支持 `epicenter_lon`, `epicenter_lat`, `radius_km` 参数
- **自动计算**: 根据震中和半径动态调整地图显示范围
- **所有绘图函数**: 均支持动态参数传递

### 3. 参数结构改造

#### 原参数（固定）:
```python
LON_CENTER = 114.8
LAT_CENTER = 34.3
LON_MIN, LON_MAX = 112.5, 117.0
LAT_MIN, LAT_MAX = 32.0, 36.5
```

#### 新参数（动态）:
```python
def create_base_figure(epicenter_lon=None, epicenter_lat=None, radius_km=None):
    # 自动计算地图范围
    lon_min, lon_max, lat_min, lat_max = calculate_map_extent(
        epicenter_lon, epicenter_lat, radius_km
    )
```

## 文件说明

### 核心模块
- `api_client.py` - 地震数据库 API 客户端
- `base_map.py` - 基础地图绘制（支持动态震中）
- `plot_modern_eq.py` - 现代地震分布图
- `plot_history_eq.py` - 历史地震分布图
- `plot_fm.py` - 震源机制解分布图
- `plot_sequence.py` - 地震序列分布图
- `run_all.py` - 统一入口（支持 API 调用）
- `test_toolkit.py` - 完整测试套件

### 数据文件
- `/home/yr/database/` - 地理基础数据（边界、水系、城市等）

## 使用示例

### 1. 从 API 获取数据并绘图
```bash
cd /home/yr/workagent/skills/eq_cartopy_toolkit
python3 run_all.py --lon 114.8 --lat 34.3 --radius 100 --days 30 --min-mag 2.0 --use-api
```

### 2. 使用模拟数据绘图
```bash
python3 run_all.py --lon 113.5 --lat 35.0 --radius 120 --output output_test
```

### 3. Python 代码调用
```python
from run_all import run_eq_maps_from_api

# 以 (114.8, 34.3) 为中心，半径 100km，查询最近 30 天 M≥2.0 地震
run_eq_maps_from_api(
    epicenter_lon=114.8,
    epicenter_lat=34.3,
    radius_km=100.0,
    days=30,
    min_mag=2.0,
    output_dir="output"
)
```

### 4. API 客户端独立使用
```python
from api_client import get_api_client, query_eq_by_epicenter

# 便捷查询
eqs = query_eq_by_epicenter(114.8, 34.3, radius_km=100.0, days=30, min_mag=2.0)

# 或使用客户端类
client = get_api_client()
eqs = client.query_henan_earthquakes(
    start_date="2026-05-20",
    end_date="2026-06-19",
    min_magnitude=2.0
)
```

## 测试

### 运行完整测试
```bash
python3 test_toolkit.py
```

### 测试覆盖场景
1. **API 连接测试**: 认证、请求头、参数构建
2. **查询功能测试**: 河南省查询、震中周边查询
3. **动态参数测试**: 地图范围计算、不同震中位置
4. **多场景测试**: 河南东/西/南/北/中 5 个区域
5. **数据格式化测试**: 绘图数据转换

## 输出文件

所有图件统一输出到 `output/` 目录：
- `现代地震分布图.png` - 分震级现代地震
- `历史地震分布图.png` - 历史强震（M≥5.0）
- `震源机制解分布图.png` - 沙滩球图
- `地震序列分布图.png` - 主余/孤立/震群型

## 依赖安装

```bash
pip install cartopy matplotlib numpy obspy requests shapely geopandas
```

## 技术要点

### 1. 河南省精确查询
```python
# 精确边界（排除邻省）
HENAN_BOUNDARY = {
    "min_lat": 31.25, "max_lat": 36.55,
    "min_lon": 110.2, "max_lon": 116.4
}
# 双重过滤：范围 + location_name="河南"
```

### 2. 震中半径计算
```python
# 1 度纬度 ≈ 111km, 1 度经度 ≈ 111km * cos(lat)
lat_range = radius_km / 111.0
lon_range = radius_km / (111.0 * cos(radians(epicenter_lat)))
```

### 3. 数据筛选
- `etype="eq"` - 只统计天然地震
- 排除 `ss/se/ep` 等非天然类型

## OpenClaw 集成

```python
# OpenClaw 直接调用
from run_all import run_all_eq_maps

run_all_eq_maps(
    modern_eq=modern_eq_data,
    seq_data=seq_data,
    fm_data=fm_data,
    hist_eq=hist_eq_data,
    output_dir="/home/yr/work/huishang/现代",
    epicenter_lon=114.8,
    epicenter_lat=34.3,
    radius_km=100.0
)
```

## 版本历史

- **v2.0 (2026-06-19)**: API 集成、动态震中参数、完整测试套件
- **v1.0**: 基础绘图功能

## 注意事项

1. 确保 cartopy、matplotlib、numpy、obspy、shapely、geopandas 已安装
2. API 请求需要网络连接（内网 10.41.9.131）
3. 中文显示需要 SimHei 字体
4. 输出目录会自动创建
