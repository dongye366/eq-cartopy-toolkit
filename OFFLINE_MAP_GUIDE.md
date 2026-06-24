# 离线地图数据配置说明

## 当前方案

`eq_cartopy_toolkit` 使用 Cartopy 的 Natural Earth 数据，**自动缓存机制**：

1. **首次运行**：自动从网络下载所需地理数据到 `~/.local/share/cartopy/`
2. **后续运行**：直接使用本地缓存，无需网络

## 预缓存地图数据（可选）

如果需要**完全离线环境**，可手动触发数据预缓存：

```bash
cd /home/yr/workagent/skills/eq_cartopy_toolkit
python3 test_toolkit.py  # 运行测试，自动下载所需数据
```

或手动执行一次绘图：

```bash
python3 run_all.py --lon 114.8 --lat 34.3 --radius 100 --days 30 --min-mag 2.0 --use-api
```

## 缓存位置

- **Natural Earth 数据**：`~/.local/share/cartopy/natural_earth/`
- **其他 Shapefile**：`~/.local/share/cartopy/shapefiles/`

## 检查缓存状态

```bash
# 查看已缓存的数据
ls -lh ~/.local/share/cartopy/natural_earth/physical/
ls -lh ~/.local/share/cartopy/natural_earth/cultural/

# 查看缓存总大小
du -sh ~/.local/share/cartopy/
```

## 需要的数据列表

根据 `base_map.py` 配置，需要以下 Natural Earth 数据：

| 类别 | 名称 | 分辨率 | 用途 |
|------|------|--------|------|
| physical | land | 50m | 陆地底色 |
| physical | coastline | 50m | 海岸线 |
| physical | rivers_lake_centerlines | 50m | 河流 |
| physical | lakes | 50m | 湖泊 |
| cultural | admin_0_boundary_lines_land | 50m | 国界 |
| cultural | admin_1_states_provinces_lines | 10m | 省界 |

## 完全离线部署步骤

1. **在有网络的环境中**：
   ```bash
   cd /home/yr/workagent/skills/eq_cartopy_toolkit
   python3 test_toolkit.py
   ```

2. **备份缓存目录**：
   ```bash
   tar czf cartopy_data_backup.tar.gz ~/.local/share/cartopy/
   ```

3. **在离线环境中恢复**：
   ```bash
   tar xzf cartopy_data_backup.tar.gz -C ~
   ```

## 注意事项

- 首次运行需要约 50-100MB 下载量
- 缓存数据约占用 200-500MB 磁盘空间
- Cartopy 会自动检查缓存更新时间，必要时重新下载
