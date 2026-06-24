#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
预缓存 Cartopy 地图数据
运行一次即可，后续绘图无需网络
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

print("=" * 60)
print("Cartopy 地图数据预缓存")
print("=" * 60)

# 创建一个测试图，触发所有需要的数据下载
fig, ax = plt.subplots(figsize=(10, 10), subplot_kw={'projection': ccrs.Mercator()})
ax.set_extent([110, 118, 31, 37], crs=ccrs.PlateCarree())

features = [
    ('physical', 'land', '50m'),
    ('physical', 'coastline', '50m'),
    ('physical', 'rivers_lake_centerlines', '50m'),
    ('physical', 'lakes', '50m'),
    ('cultural', 'admin_0_boundary_lines_land', '50m'),
    ('cultural', 'admin_1_states_provinces_lines', '10m'),
]

print("\n正在下载/缓存地图数据...")
for i, (category, name, resolution) in enumerate(features, 1):
    print(f"[{i}/{len(features)}] {category}/{name} ({resolution})")
    try:
        feature = cfeature.NaturalEarthFeature(category, name, resolution)
        ax.add_feature(feature)
        print(f"  ✓ 完成")
    except Exception as e:
        print(f"  ✗ 失败：{e}")

plt.savefig('/tmp/cartopy_cache_test.png', dpi=100)
plt.close()

print("\n" + "=" * 60)
print("✓ 预缓存完成！")
print("=" * 60)
print("\n后续绘图将使用本地缓存，无需网络连接。")
print(f"缓存位置：~/.local/share/cartopy/")
