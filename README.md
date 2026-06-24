# 地震震后跟踪图件生成技能 - 使用指南

## 📦 技能安装

技能已安装在：`~/.openclaw/workspace/skills/eq_cartopy_toolkit/`

## 🚀 快速开始

### 方法 1: 命令行使用（推荐）

```bash
# 进入技能目录
cd ~/.openclaw/workspace/skills/eq_cartopy_toolkit

# 生成祥符 M2.1 地震图件
python3 generate_seismic_maps.py --lon 114.40 --lat 34.62 --radius 150

# 生成其他地震图件（例如：阔县地震）
python3 generate_seismic_maps.py --lon 113.50 --lat 34.50 --radius 200 --output /tmp/kuoqiang_maps
```

### 方法 2: 直接运行脚本

```bash
cd ~/.openclaw/workspace/skills/eq_cartopy_toolkit
python3 generate_100km_maps.py
```

### 方法 3: 通过 OpenClaw 调用

在 OpenClaw 会话中直接说：
- "帮我生成祥符地震的震后跟踪图件"
- "绘制经度 114.40、纬度 34.62 的地震分析图"

## 📝 参数说明

| 参数 | 说明 | 默认值 | 示例 |
|------|------|--------|------|
| `--lon` | 震中经度（必需） | - | 114.40 |
| `--lat` | 震中纬度（必需） | - | 34.62 |
| `--radius` | 查询半径 (km) | 150 | 200 |
| `--output` | 输出目录 | `/tmp/seismic_maps_{lon}_{lat}` | `/tmp/my_maps` |

## 📊 输出图件

生成 4 张 PNG 图片（300 DPI，科研论文级）：

1. **现代地震分布图.png**
   - 时间范围：1970-2026
   - 震级阈值：M1.0+
   - 显示范围：100km 内
   - 统计：20/50/100km 分类

2. **历史地震分布图.png**
   - 时间范围：1900-2026
   - 震级阈值：M5.0+
   - 显示范围：100km 内

3. **震源机制解分布图.png**
   - 时间范围：1900-2026
   - 显示范围：100km 内
   - 类型：走滑/逆冲/正断

4. **地震序列分布图.png**
   - 时间范围：1900-2026
   - 显示范围：100km 内
   - 类型：主余型/孤立型/震群型

## 🔧 自定义配置

### 修改数据库连接
编辑 `api_client.py`：
```python
BASE_URL = "http://10.41.9.131:8000"
TOKEN = "5qN8NCcjea3dJOSDwHnEU5j3bHvVLwBjrFZCt0sbLWdSYkZU"
```

### 修改图件样式
编辑对应的 `plot_*.py` 文件：
- `plot_modern_eq.py` - 现代地震
- `plot_history_eq.py` - 历史地震
- `plot_fm.py` - 震源机制解
- `plot_sequence.py` - 地震序列

### 修改图幅比例
在所有 `plot_*.py` 文件中找到：
```python
extent_ratio = extent_ratio * 0.6  # 修改 0.6 调整长轴比例
```

## 📚 技术特点

- ✅ **Haversine 公式**：精确计算球面距离
- ✅ **PlateCarree 投影**：支持 beachball 正常显示
- ✅ **等比例图幅**：cos(lat) 校正，无压缩失真
- ✅ **100km 过滤**：只显示 100km 范围内的数据
- ✅ **全中文标注**：SimHei 字体，无乱码
- ✅ **300 DPI**：科研论文级质量

## ⚠️ 注意事项

1. 确保已安装依赖库：
   ```bash
   pip install matplotlib cartopy obspy requests
   ```

2. 数据库 API 必须可用

3. 所有图件默认只显示 100km 范围内的数据

4. 震源机制解需要 obspy 库支持

## 🐛 常见问题

**Q: 图件显示压缩失真？**
A: 修改 `extent_ratio` 的乘数（默认 0.6），尝试 0.5 或 0.7。

**Q: 中文显示乱码？**
A: 确保系统安装了 SimHei 或 WenQuanYi Micro Hei 字体。

**Q: 震源球不显示？**
A: 确保使用 PlateCarree 投影，并检查 obspy 是否正确安装。

**Q: 距离计算不准确？**
A: 已使用 Haversine 公式，精度达到米级。

## 📞 技术支持

如有问题，请联系或提交 Issue。
