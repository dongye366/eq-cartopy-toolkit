#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地理数据解析模块 - 解析huishang目录下的各类地理要素数据
支持: 水系、城市、省级边界、活动断裂带、市级边界
"""
import os
import math
import re
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional, Any

DATA_DIR = '/home/yr/database/huishang'

@dataclass
class Fault:
    """断裂带数据"""
    name: str
    coords: List[Tuple[float, float]]
    flag: str = ''
    closest_distance: float = None
    closest_point: Tuple[float, float] = None

@dataclass
class City:
    """城市数据"""
    name: str
    lon: float
    lat: float
    level: str = ''
    distance: float = None

@dataclass
class WaterSystem:
    """水系数据"""
    name: str
    coords: List[Tuple[float, float]]
    closest_distance: float = None

@dataclass
class Boundary:
    """行政区划边界"""
    coords: List[Tuple[float, float]]
    closest_distance: float = None

class GeoDataParser:
    """地理数据解析器"""
    
    def __init__(self, data_dir: str = DATA_DIR):
        self.data_dir = data_dir
        self.faults: List[Fault] = []
        self.cities: List[City] = []
        self.water_systems: List[WaterSystem] = []
        self.province_boundaries: List[Boundary] = []
        self.city_boundaries: List[Boundary] = []
        self._parsed = False
    
    def parse_all(self):
        """解析所有地理数据"""
        self.parse_faults()
        self.parse_cities()
        self.parse_water_systems()
        self.parse_province_boundaries()
        self.parse_city_boundaries()
        self._parsed = True
    
    def parse_faults(self):
        """解析活动断裂带"""
        filepath = os.path.join(self.data_dir, 'hafault_all.txt')
        if not os.path.exists(filepath):
            return
        
        with open(filepath, 'rb') as f:
            raw = f.read()
        text = raw.decode('gbk', errors='ignore')
        lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
        
        faults = []
        current_name = None
        current_coords = []
        current_flag = ''
        
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s == '>':
                if current_name and current_coords:
                    faults.append((current_name, current_coords, current_flag))
                current_name = None
                current_coords = []
                current_flag = ''
                continue
            
            parts = s.split()
            if len(parts) >= 3:
                try:
                    lon = float(parts[0])
                    lat = float(parts[1])
                    name = parts[2]
                    flag = parts[3] if len(parts) >= 4 else ''
                    
                    if not current_name:
                        current_name = name
                    current_coords.append((lon, lat))
                    if flag and not current_flag:
                        current_flag = flag
                except ValueError:
                    pass
        
        if current_name and current_coords:
            faults.append((current_name, current_coords, current_flag))
        
        from collections import defaultdict
        merged = defaultdict(lambda: {'coords': [], 'flags': set()})
        for name, coords, flag in faults:
            merged[name]['coords'].extend(coords)
            if flag:
                merged[name]['flags'].add(flag)
        
        for name, data in merged.items():
            self.faults.append(Fault(
                name=name,
                coords=data['coords'],
                flag=','.join(data['flags']) if data['flags'] else ''
            ))
    
    def parse_cities(self):
        """解析城市数据"""
        # 解析地级市ha.txt
        filepath = os.path.join(self.data_dir, '地级市ha.txt')
        if os.path.exists(filepath):
            with open(filepath, 'rb') as f:
                raw = f.read()
            text = raw.decode('gbk', errors='ignore')
            lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            
            for line in lines:
                s = line.strip()
                if not s:
                    continue
                parts = s.split()
                if len(parts) >= 4:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        typ = parts[2]
                        name = ' '.join(parts[3:])
                        self.cities.append(City(name=name, lon=lon, lat=lat, level='地级市'))
                    except ValueError:
                        pass
        
        # 解析 huabei-city.txt (补充县级城市)
        filepath = os.path.join(self.data_dir, 'huabei-city.txt')
        if os.path.exists(filepath):
            with open(filepath, 'rb') as f:
                raw = f.read()
            text = raw.decode('gbk', errors='ignore')
            lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            
            for line in lines:
                s = line.strip()
                if not s:
                    continue
                parts = s.split()
                if len(parts) >= 4:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        typ = parts[2]
                        name = ' '.join(parts[3:])
                        self.cities.append(City(name=name, lon=lon, lat=lat, level='县级'))
                    except ValueError:
                        pass
    
    def parse_water_systems(self):
        """解析水系数据"""
        filepath = os.path.join(self.data_dir, 'shijie.txt')
        if not os.path.exists(filepath):
            return
        
        with open(filepath, 'rb') as f:
            raw = f.read()
        text = raw.decode('gbk', errors='ignore')
        lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
        
        sections = []
        current_coords = []
        
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s == '>':
                if current_coords:
                    sections.append(current_coords)
                current_coords = []
            else:
                parts = s.split()
                if len(parts) >= 2:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        current_coords.append((lon, lat))
                    except ValueError:
                        pass
        
        if current_coords:
            sections.append(current_coords)
        
        for i, coords in enumerate(sections):
            self.water_systems.append(WaterSystem(
                name=f'水系{i+1}',
                coords=coords
            ))
    
    def parse_province_boundaries(self):
        """解析省级行政区划边界"""
        filepath = os.path.join(self.data_dir, 'shengjie.dat')
        if not os.path.exists(filepath):
            return
        
        with open(filepath, 'rb') as f:
            raw = f.read()
        text = raw.decode('gbk', errors='ignore')
        lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
        
        sections = []
        current_coords = []
        
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s == '>':
                if current_coords:
                    sections.append(current_coords)
                current_coords = []
            else:
                parts = s.split()
                if len(parts) >= 2:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        current_coords.append((lon, lat))
                    except ValueError:
                        pass
        
        if current_coords:
            sections.append(current_coords)
        
        for coords in sections:
            self.province_boundaries.append(Boundary(coords=coords))
    
    def parse_city_boundaries(self):
        """解析市级行政区划边界"""
        filepath = os.path.join(self.data_dir, 'shiduanxian.dat')
        if not os.path.exists(filepath):
            return
        
        with open(filepath, 'rb') as f:
            raw = f.read()
        text = raw.decode('gbk', errors='ignore')
        lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
        
        sections = []
        current_coords = []
        
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s == '>':
                if current_coords:
                    sections.append(current_coords)
                current_coords = []
            else:
                parts = s.split()
                if len(parts) >= 2:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        current_coords.append((lon, lat))
                    except ValueError:
                        pass
        
        if current_coords:
            sections.append(current_coords)
        
        for coords in sections:
            self.city_boundaries.append(Boundary(coords=coords))
    
    def haversine_distance(self, lon1: float, lat1: float, lon2: float, lat2: float) -> float:
        """计算两点间球面距离(km)"""
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return 2 * R * math.asin(math.sqrt(a))
    
    def find_nearby_faults(self, lon: float, lat: float, max_distance: float = 50.0) -> List[Fault]:
        """查找震中附近断裂带"""
        nearby = []
        for fault in self.faults:
            min_d = float('inf')
            closest = None
            for flon, flat in fault.coords:
                d = self.haversine_distance(lon, lat, flon, flat)
                if d < min_d:
                    min_d = d
                    closest = (flon, flat)
            if min_d <= max_distance:
                fault.closest_distance = min_d
                fault.closest_point = closest
                nearby.append(fault)
        
        nearby.sort(key=lambda x: x.closest_distance)
        return nearby
    
    def find_nearby_cities(self, lon: float, lat: float, max_distance: float = 100.0, limit: int = 10) -> List[City]:
        """查找震中附近城市"""
        nearby = []
        for city in self.cities:
            d = self.haversine_distance(lon, lat, city.lon, city.lat)
            if d <= max_distance:
                city.distance = d
                nearby.append(city)
        
        nearby.sort(key=lambda x: x.distance)
        return nearby[:limit]
    
    def find_nearby_water(self, lon: float, lat: float, max_distance: float = 30.0) -> List[WaterSystem]:
        """查找震中附近水系"""
        nearby = []
        for ws in self.water_systems:
            min_d = float('inf')
            for wlon, wlat in ws.coords:
                d = self.haversine_distance(lon, lat, wlon, wlat)
                if d < min_d:
                    min_d = d
            if min_d <= max_distance:
                ws.closest_distance = min_d
                nearby.append(ws)
        
        nearby.sort(key=lambda x: x.closest_distance)
        return nearby
    
    def get_fault_info(self, lon: float, lat: float) -> Dict[str, Any]:
        """获取断裂带信息"""
        nearby = self.find_nearby_faults(lon, lat, 30)
        result = {
            'nearest_fault': None,
            'nearby_faults': [],
            'total_nearby': len(nearby)
        }
        
        for fault in nearby:
            fault_info = {
                'name': fault.name,
                'distance': round(fault.closest_distance, 2),
                'closest_point': fault.closest_point,
                'flag': fault.flag
            }
            if not result['nearest_fault'] or fault.closest_distance < result['nearest_fault']['distance']:
                result['nearest_fault'] = fault_info
            result['nearby_faults'].append(fault_info)
        
        return result
    
    def get_city_info(self, lon: float, lat: float) -> Dict[str, Any]:
        """获取城市信息"""
        nearby = self.find_nearby_cities(lon, lat, 100)
        result = {
            'nearby_cities': [],
            'total_nearby': len(nearby)
        }
        
        for city in nearby:
            result['nearby_cities'].append({
                'name': city.name,
                'lon': city.lon,
                'lat': city.lat,
                'level': city.level,
                'distance': round(city.distance, 1)
            })
        
        return result
    
    def get_water_info(self, lon: float, lat: float) -> Dict[str, Any]:
        """获取水系信息"""
        nearby = self.find_nearby_water(lon, lat, 30)
        return {
            'nearby_water': [{'name': w.name, 'distance': round(w.closest_distance, 2)} for w in nearby],
            'total_nearby': len(nearby)
        }

if __name__ == '__main__':
    parser = GeoDataParser()
    parser.parse_all()
    print(f"解析完成: {len(parser.faults)}条断裂带, {len(parser.cities)}个城市, {len(parser.water_systems)}条水系")
    
    # 测试查找功能
    lon, lat = 113.95, 36.01
    fault_info = parser.get_fault_info(lon, lat)
    print(f"\n震中({lon},{lat})附近断裂带:")
    for f in fault_info['nearby_faults'][:5]:
        print(f"  {f['name']} 距离{f['distance']}km")
    
    city_info = parser.get_city_info(lon, lat)
    print(f"\n震中附近城市:")
    for c in city_info['nearby_cities'][:5]:
        print(f"  {c['name']} ({c['level']}) 距离{c['distance']}km")
