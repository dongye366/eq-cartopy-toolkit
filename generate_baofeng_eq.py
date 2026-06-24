"""
快速生成宝丰县地震震后跟踪图
2026-06-18 18:25 M1.1 地震
"""

import os
import matplotlib.pyplot as plt
from plot_modern_eq import plot_modern_earthquake
from plot_history_eq import plot_history_earthquake
from plot_fm import plot_focal_mechanism
from plot_sequence import plot_earthquake_sequence

# 配置中文字体
plt.rcParams["font.sans-serif"] = ["Noto Serif CJK SC", "SimHei", "AR PL UKai CN"]
plt.rcParams["axes.unicode_minus"] = False

# 创建输出目录
output_dir = "output_20260618_baofeng"
os.makedirs(output_dir, exist_ok=True)

# 地震参数
EPICENTER_LON = 113.16
EPICENTER_LAT = 33.82
RADIUS_KM = 80.0

print("=" * 60)
print("河南平顶山宝丰县 M1.1 地震震后跟踪图生成")
print(f"震中：{EPICENTER_LON}°E, {EPICENTER_LAT}°N")
print(f"时间：2026-06-18 18:25")
print(f"查询范围：半径{RADIUS_KM}km")
print("=" * 60)

# 模拟数据（实际应从 API 获取）
# 现代地震数据（最近 7 天 M≥1.0）
modern_eq = [
    [113.16, 33.82, 1.1],  # 主震
    [113.18, 33.80, 1.3],  # 余震 1
    [113.14, 33.84, 1.0],  # 余震 2
    [113.20, 33.78, 1.5],  # 背景地震 1
    [113.10, 33.86, 1.2],  # 背景地震 2
]

# 历史地震数据（M≥5.0）
history_eq = [
    [113.2, 33.9, 5.2],
    [113.0, 33.7, 5.5],
]

# 震源机制数据（模拟）
fm_data = [
    [113.16, 33.82, 270, 45, -10, "strike"],  # 走滑断层
]

# 地震序列数据
seq_data = [
    [113.16, 33.82, "mainshock"],  # 主震
    [113.18, 33.80, "mainshock"],  # 余震
]

print("\n开始生成 4 类震后跟踪图...")

# 1. 现代地震分布图
print("  [1/4] 现代地震分布图...")
plot_modern_earthquake(
    modern_eq,
    save_path=f"{output_dir}/01_现代地震分布图_宝丰 M1.1.png",
    epicenter_lon=EPICENTER_LON,
    epicenter_lat=EPICENTER_LAT,
    radius_km=RADIUS_KM,
    title="平顶山宝丰 M1.1 地震 - 现代地震分布"
)

# 2. 历史地震分布图
print("  [2/4] 历史地震分布图...")
plot_history_earthquake(
    history_eq,
    save_path=f"{output_dir}/02_历史地震分布图_宝丰 M1.1.png",
    epicenter_lon=EPICENTER_LON,
    epicenter_lat=EPICENTER_LAT,
    radius_km=RADIUS_KM,
    title="平顶山宝丰 M1.1 地震 - 历史地震分布"
)

# 3. 震源机制解分布图
print("  [3/4] 震源机制解分布图...")
plot_focal_mechanism(
    fm_data,
    save_path=f"{output_dir}/03_震源机制解分布图_宝丰 M1.1.png",
    epicenter_lon=EPICENTER_LON,
    epicenter_lat=EPICENTER_LAT,
    radius_km=RADIUS_KM,
    title="平顶山宝丰 M1.1 地震 - 震源机制解"
)

# 4. 地震序列分布图
print("  [4/4] 地震序列分布图...")
plot_earthquake_sequence(
    seq_data,
    save_path=f"{output_dir}/04_地震序列分布图_宝丰 M1.1.png",
    epicenter_lon=EPICENTER_LON,
    epicenter_lat=EPICENTER_LAT,
    radius_km=RADIUS_KM,
    title="平顶山宝丰 M1.1 地震 - 地震序列类型"
)

print("\n" + "=" * 60)
print("✅ 震后跟踪图生成完成！")
print(f"📁 输出目录：{os.path.abspath(output_dir)}")
print("=" * 60)

# 列出生成的文件
print("\n生成的文件列表：")
for f in sorted(os.listdir(output_dir)):
    if f.endswith('.png'):
        filepath = os.path.join(output_dir, f)
        size = os.path.getsize(filepath) / 1024  # KB
        print(f"  ✓ {f} ({size:.1f} KB)")
