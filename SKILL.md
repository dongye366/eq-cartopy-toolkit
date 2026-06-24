# 地震震后跟踪图件生成技能

## 技能描述
生成地震震后跟踪分析图件，包括现代地震分布、历史地震分布、震源机制解分布和地震序列分布四类图件。

## 功能特点
- ✅ **真实数据**：从数据库实时查询
- ✅ **精确距离**：Haversine 公式计算球面距离
- ✅ **100km 过滤**：只显示 100km 范围内的数据
- ✅ **等比例显示**：cos(lat) 校正，无压缩失真
- ✅ **全中文标注**：无乱码
- ✅ **300 DPI**：科研论文级质量

## 支持的图件类型
1. **现代地震分布图**：1970 年至今，M1.0+
2. **历史地震分布图**：1900 年至今，M5.0+
3. **震源机制解分布图**：1900 年至今
4. **地震序列分布图**：1900 年至今

## 使用示例

### 基本用法
```bash
# 进入技能目录
cd ~/.openclaw/workspace/skills/eq_cartopy_toolkit

# 运行生成脚本
python3 generate_100km_maps.py
```

### 自定义参数
编辑 `generate_100km_maps.py` 文件，修改以下参数：

```python
# 震中位置
epicenter_lon, epicenter_lat = 114.40, 34.62

# 查询半径（km）
radius_km = 150.0

# 输出目录
output_dir = '/tmp/xiangfu_100km_final'
```

## 输出文件
生成 4 张 PNG 图片：
- 现代地震分布图.png
- 历史地震分布图.png
- 震源机制解分布图.png
- 地震序列分布图.png

## 依赖库
- matplotlib
- cartopy
- obspy
- requests

## 注意事项
1. 确保已安装所有依赖库
2. 数据库 API 地址和 Token 已配置在 `api_client.py` 中
3. 所有图件只显示 100km 范围内的数据
4. 距离计算使用 Haversine 公式，精确到米
