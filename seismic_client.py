#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震数据API客户端增强模块 - 包含数据验证、多格式输入支持
"""
import sys
import math
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from enum import Enum

sys.path.insert(0, '/home/yr/workagent/skills/eq_cartopy_toolkit')
from api_client import SeismicAPIClient

class MagnitudeType(Enum):
    ML = "ML"
    Mw = "Mw"
    Ms = "Ms"

@dataclass
class EarthquakeParams:
    """地震参数数据类"""
    magnitude: float
    magnitude_type: MagnitudeType = MagnitudeType.ML
    depth: Optional[float] = None
    lon: float = 0.0
    lat: float = 0.0
    origin_time: Optional[datetime] = None
    name: Optional[str] = None
    precision: float = 0.1
    
    def validate(self) -> List[str]:
        """验证参数有效性"""
        errors = []
        
        if not (-90 <= self.lat <= 90):
            errors.append(f"纬度必须在-90到90之间，当前值: {self.lat}")
        if not (-180 <= self.lon <= 180):
            errors.append(f"经度必须在-180到180之间，当前值: {self.lon}")
        if not (0 <= self.magnitude <= 10):
            errors.append(f"震级必须在0到10之间，当前值: {self.magnitude}")
        if self.depth is not None and self.depth < 0:
            errors.append(f"深度不能为负数，当前值: {self.depth}")
        if self.precision < 0 or self.precision > 1:
            errors.append(f"震级精度必须在0到1之间，当前值: {self.precision}")
        
        return errors

@dataclass
class HistoricalEarthquake:
    """历史地震数据"""
    date: str
    time: str
    mag: float
    lon: float
    lat: float
    depth: Optional[float] = None
    ename: Optional[str] = None
    distance: float = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date,
            'time': self.time,
            'mag': self.mag,
            'lon': self.lon,
            'lat': self.lat,
            'depth': self.depth,
            'ename': self.ename,
            'distance': round(self.distance, 2) if self.distance else None
        }

@dataclass
class FocalMechanism:
    """震源机制解"""
    lon: float
    lat: float
    strike1: float
    dip1: float
    rake1: float
    strike2: float
    dip2: float
    rake2: float
    type: str = ''
    distance: float = None

@dataclass
class SequenceTypeStats:
    """序列类型统计"""
    mainshock_aftershock: int = 0
    swarm: int = 0
    isolated: int = 0
    
    @property
    def total(self) -> int:
        return self.mainshock_aftershock + self.swarm + self.isolated
    
    def get_percentages(self) -> Dict[str, float]:
        if self.total == 0:
            return {'主余型': 0, '震群型': 0, '孤立型': 0}
        return {
            '主余型': round(self.mainshock_aftershock / self.total * 100, 1),
            '震群型': round(self.swarm / self.total * 100, 1),
            '孤立型': round(self.isolated / self.total * 100, 1)
        }

class EnhancedSeismicClient:
    """增强版地震数据API客户端"""
    
    def __init__(self, database: str = 'huabei'):
        self.client = SeismicAPIClient()
        self.database = database
    
    def parse_input_params(self, input_data: Dict[str, Any]) -> EarthquakeParams:
        """解析多种格式的输入参数"""
        params = EarthquakeParams(magnitude=0.0)
        
        # 震级
        if 'magnitude' in input_data:
            params.magnitude = float(input_data['magnitude'])
        elif 'mag' in input_data:
            params.magnitude = float(input_data['mag'])
        elif 'ml' in input_data:
            params.magnitude = float(input_data['ml'])
        elif 'Mw' in input_data:
            params.magnitude = float(input_data['Mw'])
            params.magnitude_type = MagnitudeType.Mw
        
        # 震级类型
        if 'mag_type' in input_data:
            params.magnitude_type = MagnitudeType(input_data['mag_type'])
        elif 'magnitude_type' in input_data:
            params.magnitude_type = MagnitudeType(input_data['magnitude_type'])
        
        # 深度
        if 'depth' in input_data:
            params.depth = float(input_data['depth'])
        elif 'depth_km' in input_data:
            params.depth = float(input_data['depth_km'])
        
        # 纬度
        if 'lat' in input_data:
            params.lat = self._parse_coordinate(input_data['lat'])
        elif 'latitude' in input_data:
            params.lat = self._parse_coordinate(input_data['latitude'])
        elif 'lat_deg' in input_data:
            params.lat = self._parse_degminsec(
                input_data['lat_deg'],
                input_data.get('lat_min', 0),
                input_data.get('lat_sec', 0)
            )
        
        # 经度
        if 'lon' in input_data:
            params.lon = self._parse_coordinate(input_data['lon'])
        elif 'longitude' in input_data:
            params.lon = self._parse_coordinate(input_data['longitude'])
        elif 'lon_deg' in input_data:
            params.lon = self._parse_degminsec(
                input_data['lon_deg'],
                input_data.get('lon_min', 0),
                input_data.get('lon_sec', 0)
            )
        
        # 时间
        if 'origin_time' in input_data:
            params.origin_time = datetime.fromisoformat(input_data['origin_time'])
        elif 'time' in input_data:
            params.origin_time = datetime.fromisoformat(input_data['time'])
        elif 'date' in input_data:
            date_str = input_data['date']
            time_str = input_data.get('time', '00:00:00')
            params.origin_time = datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M:%S")
        
        # 名称
        if 'name' in input_data:
            params.name = input_data['name']
        elif 'location_name' in input_data:
            params.name = input_data['location_name']
        
        return params
    
    def _parse_coordinate(self, value: Any) -> float:
        """解析坐标(支持字符串和数字)"""
        if isinstance(value, str):
            value = value.replace('°', '').replace('\'', '').replace('"', '')
        return float(value)
    
    def _parse_degminsec(self, deg: float, min_val: float = 0, sec: float = 0) -> float:
        """解析度分秒坐标"""
        return deg + min_val / 60 + sec / 3600
    
    def haversine_distance(self, lon1: float, lat1: float, lon2: float, lat2: float) -> float:
        """计算两点间球面距离(km)"""
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        return 2 * R * math.asin(math.sqrt(a))
    
    def query_historical_earthquakes(self, lon: float, lat: float, 
                                     radius_km: float = 20.0, min_magnitude: float = 2.0,
                                     start_year: int = 1970, end_year: int = 2026) -> List[HistoricalEarthquake]:
        """查询历史地震"""
        dlat = radius_km / 111.0
        dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
        
        start_date = f"{start_year}-01-01"
        end_date = f"{end_year}-12-31"
        
        eqs = self.client.query_earthquakes_by_range(
            database=self.database,
            start_date=start_date,
            end_date=end_date,
            min_lat=lat - dlat,
            max_lat=lat + dlat,
            min_lon=lon - dlon,
            max_lon=lon + dlon,
            min_magnitude=min_magnitude
        )
        
        result = []
        for eq in eqs:
            dist = self.haversine_distance(lon, lat, eq['lon'], eq['lat'])
            result.append(HistoricalEarthquake(
                date=eq['date'],
                time=eq['time'],
                mag=eq['mag'],
                lon=eq['lon'],
                lat=eq['lat'],
                depth=eq.get('depth'),
                ename=eq.get('ename'),
                distance=dist
            ))
        
        return sorted(result, key=lambda x: x.distance)
    
    def query_focal_mechanisms(self, lon: float, lat: float, radius_km: float = 50.0) -> List[FocalMechanism]:
        """查询震源机制解"""
        dlat = radius_km / 111.0
        dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
        
        fms = self.client.query_focal_mechanism_by_range(
            database=self.database,
            start_date="1970-01-01",
            end_date="2026-12-31",
            min_lat=lat - dlat,
            max_lat=lat + dlat,
            min_lon=lon - dlon,
            max_lon=lon + dlon
        )
        
        result = []
        for fm in fms:
            dist = self.haversine_distance(lon, lat, fm[0], fm[1])
            result.append(FocalMechanism(
                lon=fm[0],
                lat=fm[1],
                strike1=fm[2],
                dip1=fm[3],
                rake1=fm[4],
                strike2=None,
                dip2=None,
                rake2=None,
                type=fm[5],
                distance=dist
            ))
        
        return sorted(result, key=lambda x: x.distance)
    
    def query_sequence_types(self, lon: float, lat: float, radius_km: float = 20.0) -> SequenceTypeStats:
        """查询序列类型统计"""
        dlat = radius_km / 111.0
        dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
        
        seqs = self.client.query_earthquake_sequence_by_range(
            database=self.database,
            start_date="1970-01-01",
            end_date="2026-12-31",
            min_lat=lat - dlat,
            max_lat=lat + dlat,
            min_lon=lon - dlon,
            max_lon=lon + dlon
        )
        
        stats = SequenceTypeStats()
        for s in seqs:
            seq_type = s[2]
            if seq_type in ['主余型', 'mainshock']:
                stats.mainshock_aftershock += 1
            elif seq_type in ['震群型', 'swarm']:
                stats.swarm += 1
            elif seq_type in ['孤立型', 'isolated']:
                stats.isolated += 1
        
        return stats
    
    def query_recent_earthquakes(self, lon: float, lat: float, days: int = 30, 
                                 radius_km: float = 30.0) -> List[HistoricalEarthquake]:
        """查询近期地震"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        dlat = radius_km / 111.0
        dlon = radius_km / (111.0 * math.cos(math.radians(lat)))
        
        eqs = self.client.query_earthquakes_by_range(
            database=self.database,
            start_date=start_date.strftime("%Y-%m-%d"),
            end_date=end_date.strftime("%Y-%m-%d"),
            min_lat=lat - dlat,
            max_lat=lat + dlat,
            min_lon=lon - dlon,
            max_lon=lon + dlon,
            min_magnitude=0.0
        )
        
        result = []
        for eq in eqs:
            dist = self.haversine_distance(lon, lat, eq['lon'], eq['lat'])
            result.append(HistoricalEarthquake(
                date=eq['date'],
                time=eq['time'],
                mag=eq['mag'],
                lon=eq['lon'],
                lat=eq['lat'],
                depth=eq.get('depth'),
                ename=eq.get('ename'),
                distance=dist
            ))
        
        return sorted(result, key=lambda x: x.date + x.time)
    
    def get_seismic_activity_summary(self, lon: float, lat: float) -> Dict[str, Any]:
        """获取地震活动综合摘要"""
        summary = {}
        
        # 20km范围 2级以上
        eqs_20km = self.query_historical_earthquakes(lon, lat, radius_km=20, min_magnitude=2.0)
        summary['eqs_20km_m2'] = {
            'count': len(eqs_20km),
            'm2_3': sum(1 for e in eqs_20km if 2.0 <= e.mag < 3.0),
            'm3_4': sum(1 for e in eqs_20km if 3.0 <= e.mag < 4.0),
            'm4_5': sum(1 for e in eqs_20km if 4.0 <= e.mag < 5.0),
            'm5_plus': sum(1 for e in eqs_20km if e.mag >= 5.0),
            'earthquakes': [e.to_dict() for e in eqs_20km]
        }
        
        if eqs_20km:
            summary['eqs_20km_m2']['max_mag'] = max(eqs_20km, key=lambda x: x.mag).to_dict()
            summary['eqs_20km_m2']['recent'] = max(eqs_20km, key=lambda x: x.date + x.time).to_dict()
            summary['eqs_20km_m2']['nearest'] = min(eqs_20km, key=lambda x: x.distance).to_dict()
        
        # 100km范围 4级以上
        eqs_100km = self.query_historical_earthquakes(lon, lat, radius_km=100, min_magnitude=4.0)
        summary['eqs_100km_m4'] = {
            'count': len(eqs_100km),
            'earthquakes': [e.to_dict() for e in eqs_100km]
        }
        
        if eqs_100km:
            summary['eqs_100km_m4']['max_mag'] = max(eqs_100km, key=lambda x: x.mag).to_dict()
        
        # 序列类型统计
        seq_stats = self.query_sequence_types(lon, lat, radius_km=20)
        summary['sequence_types'] = {
            'mainshock_aftershock': seq_stats.mainshock_aftershock,
            'swarm': seq_stats.swarm,
            'isolated': seq_stats.isolated,
            'total': seq_stats.total,
            'percentages': seq_stats.get_percentages()
        }
        
        # 震源机制解
        fms = self.query_focal_mechanisms(lon, lat, radius_km=50)
        summary['focal_mechanisms'] = []
        for fm in fms[:5]:
            fm_dict = {
                'lon': fm.lon,
                'lat': fm.lat,
                'distance': round(fm.distance, 2),
                'strike1': fm.strike1,
                'dip1': fm.dip1,
                'rake1': fm.rake1,
                'type': fm.type
            }
            if fm.strike2 is not None:
                fm_dict['strike2'] = fm.strike2
            if fm.dip2 is not None:
                fm_dict['dip2'] = fm.dip2
            if fm.rake2 is not None:
                fm_dict['rake2'] = fm.rake2
            summary['focal_mechanisms'].append(fm_dict)
        
        # 近期地震
        recent = self.query_recent_earthquakes(lon, lat, days=15, radius_km=30)
        summary['recent_earthquakes'] = [e.to_dict() for e in recent]
        
        return summary

if __name__ == '__main__':
    client = EnhancedSeismicClient()
    
    # 测试解析输入
    input_data = {
        'magnitude': 2.6,
        'lat': 36.01,
        'lon': 113.95,
        'depth': 10.0,
        'origin_time': '2026-04-29T16:10:00'
    }
    
    params = client.parse_input_params(input_data)
    print(f"解析参数: {params}")
    print(f"验证结果: {params.validate()}")
    
    # 测试查询
    summary = client.get_seismic_activity_summary(113.95, 36.01)
    print(f"\n20km范围2级以上地震数: {summary['eqs_20km_m2']['count']}")
    print(f"100km范围4级以上地震数: {summary['eqs_100km_m4']['count']}")
    print(f"序列类型统计: {summary['sequence_types']}")
