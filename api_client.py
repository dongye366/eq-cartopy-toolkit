#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震数据 API 客户端
对接华北地震科学实验场数据中心 API
"""

import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
import math

class SeismicAPIClient:
    """地震数据 API 客户端"""
    
    def __init__(self, base_url: str = "http://10.41.9.131:8000", 
                 token: str = "5qN8NCcjea3dJOSDwHnEU5j3bHvVLwBjrFZCt0sbLWdSYkZU"):
        self.base_url = base_url
        self.token = token
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
    
    def query_earthquakes_by_range(self, 
                                   database: str,
                                   start_date: str,
                                   end_date: str,
                                   min_lat: float,
                                   max_lat: float,
                                   min_lon: float,
                                   max_lon: float,
                                   magnitude_type: str = "m",  # 默认小写 m
                                   min_magnitude: Optional[float] = None,
                                   max_magnitude: Optional[float] = None,
                                   location_name: Optional[str] = None,
                                   etype: Optional[str] = None) -> List[Dict]:
        """
        按矩形范围查询地震目录
        
        Args:
            database: 数据库名称 (huabei/china/global)
            magnitude_type: 震级类型 (M/ML/Ms)
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            min_lat/max_lat: 纬度范围
            min_lon/max_lon: 经度范围
            min_magnitude: 最小震级
            max_magnitude: 最大震级
            location_name: 地点名称（如"河南"）
            etype: 地震类型 ("天然"/"非天然")
            
        Returns:
            地震数据列表
        """
        url = f"{self.base_url}/api/catalog/range"
        params = {
            "database": database,
            "magnitude_type": magnitude_type,
            "start_date": start_date,
            "end_date": end_date,
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lon": min_lon,
            "max_lon": max_lon
        }
        
        if min_magnitude is not None:
            params["min_magnitude"] = min_magnitude
        if max_magnitude is not None:
            params["max_magnitude"] = max_magnitude
        if location_name is not None:
            params["location_name"] = location_name
        if etype is not None:
            params["etype"] = etype
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            
            results = data.get("results", [])
            eq_list = []
            for eq in results:
                ml = eq.get("ml")
                m = eq.get("m")
                ms = eq.get("ms")
                
                mag = ml or m or ms
                if mag is not None:
                    eq_list.append({
                        "lon": eq["lon"],
                        "lat": eq["lat"],
                        "mag": mag,
                        "ml": ml,
                        "m": m,
                        "ms": ms,
                        "date": eq.get("date", ""),
                        "time": eq.get("time", ""),
                        "depth": eq.get("depth"),
                        "etype": eq.get("etype"),
                        "ename": eq.get("ename") or eq.get("ename3"),
                        "ename3": eq.get("ename3") or eq.get("ename")
                    })
            return eq_list
            
        except Exception as e:
            print(f"查询地震目录失败：{e}")
            return []
    
    def query_earthquakes_by_radius(self,
                                    database: str,
                                    start_date: str,
                                    end_date: str,
                                    epicenter_lon: float,
                                    epicenter_lat: float,
                                    radius_km: float,
                                    magnitude_type: str = "m",  # 默认小写 m
                                    min_magnitude: Optional[float] = None,
                                    max_magnitude: Optional[float] = None,
                                    etype: Optional[str] = None) -> List[Dict]:
        """
        按震中半径查询地震目录
        
        Args:
            database: 数据库名称
            magnitude_type: 震级类型
            start_date/end_date: 时间范围
            epicenter_lon/epicenter_lat: 震中经纬度
            radius_km: 查询半径（公里）
            min_magnitude/max_magnitude: 震级范围
            etype: 地震类型
            
        Returns:
            地震数据列表
        """
        url = f"{self.base_url}/api/catalog/radius"
        params = {
            "database": database,
            "magnitude_type": magnitude_type,
            "start_date": start_date,
            "end_date": end_date,
            "epicenter_lon": epicenter_lon,
            "epicenter_lat": epicenter_lat,
            "radius_km": radius_km
        }
        
        if min_magnitude is not None:
            params["min_magnitude"] = min_magnitude
        if max_magnitude is not None:
            params["max_magnitude"] = max_magnitude
        if etype is not None:
            params["etype"] = etype
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            
            results = data.get("results", [])
            eq_list = []
            for eq in results:
                ml = eq.get("ml")
                m = eq.get("m")
                ms = eq.get("ms")
                
                mag = ml or m or ms
                if mag is not None:
                    eq_list.append({
                        "lon": eq["lon"],
                        "lat": eq["lat"],
                        "mag": mag,
                        "ml": ml,
                        "m": m,
                        "ms": ms,
                        "date": eq.get("date", ""),
                        "time": eq.get("time", ""),
                        "depth": eq.get("depth"),
                        "etype": eq.get("etype"),
                        "ename": eq.get("ename") or eq.get("ename3"),
                        "ename3": eq.get("ename3") or eq.get("ename")
                    })
            return eq_list
            
        except Exception as e:
            print(f"按半径查询地震目录失败：{e}")
            return []
    
    def query_focal_mechanism_by_range(self,
                                       database: str,
                                       start_date: str,
                                       end_date: str,
                                       min_lat: float,
                                       max_lat: float,
                                       min_lon: float,
                                       max_lon: float,
                                       magnitude_type: str = "ml") -> List[Dict]:
        """
        按矩形范围查询震源机制解
        
        Returns:
            震源机制解列表：[lon, lat, strike, dip, rake, fm_type]
        """
        url = f"{self.base_url}/api/mechanism/range"
        params = {
            "database": database,
            "magnitude_type": magnitude_type,  # 必需参数
            "start_date": start_date,
            "end_date": end_date,
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lon": min_lon,
            "max_lon": max_lon
        }
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            
            results = data.get("results", [])
            fm_list = []
            for fm in results:
                # 使用第一组节平面参数 (strike1, dip1, rake1)
                strike = fm.get("strike1", 0)
                dip = fm.get("dip1", 45)
                rake = fm.get("rake1", 0)
                
                # 根据 rake 值判断断层类型
                if -45 <= rake <= 45:
                    fm_type = "strike"  # 走滑
                elif rake > 45:
                    fm_type = "reverse"  # 逆冲
                else:
                    fm_type = "normal"  # 正断
                
                fm_list.append([
                    fm["lon"],
                    fm["lat"],
                    strike,
                    dip,
                    rake,
                    fm_type
                ])
            return fm_list
            
        except Exception as e:
            print(f"查询震源机制解失败：{e}")
            return []
    
    def query_earthquake_sequence_by_range(self,
                                           database: str,
                                           start_date: str,
                                           end_date: str,
                                           min_lat: float,
                                           max_lat: float,
                                           min_lon: float,
                                           max_lon: float,
                                           magnitude_type: str = "ml") -> List[Dict]:
        """
        按矩形范围查询地震序列类型
        
        Returns:
            地震序列列表：[lon, lat, seq_type]
            seq_type: mainshock/isolated/swarm
        """
        url = f"{self.base_url}/api/sequence/range"
        params = {
            "database": database,
            "magnitude_type": magnitude_type,  # 必需参数
            "start_date": start_date,
            "end_date": end_date,
            "min_lat": min_lat,
            "max_lat": max_lat,
            "min_lon": min_lon,
            "max_lon": max_lon
        }
        
        try:
            resp = requests.get(url, headers=self.headers, params=params, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            
            results = data.get("results", [])
            seq_list = []
            for seq in results:
                # 转换序列类型（中文转英文）
                seq_type_raw = seq.get("seq_type", "孤立型")
                if "主余" in seq_type_raw:
                    seq_type = "mainshock"
                elif "震群" in seq_type_raw:
                    seq_type = "swarm"
                else:
                    seq_type = "isolated"
                
                seq_list.append([
                    seq["lon"],
                    seq["lat"],
                    seq_type
                ])
            return seq_list
            
        except Exception as e:
            print(f"查询地震序列失败：{e}")
            return []
    
    def calculate_extent_from_radius(self, 
                                     epicenter_lon: float, 
                                     epicenter_lat: float, 
                                     radius_km: float) -> tuple:
        """
        根据震中和半径计算经纬度范围
        
        Returns:
            (min_lon, max_lon, min_lat, max_lat)
        """
        lat_range = radius_km / 111.0
        lon_range = radius_km / (111.0 * math.cos(math.radians(epicenter_lat)))
        
        min_lon = epicenter_lon - lon_range
        max_lon = epicenter_lon + lon_range
        min_lat = epicenter_lat - lat_range
        max_lat = epicenter_lat + lat_range
        
        return min_lon, max_lon, min_lat, max_lat


# 便捷函数
def get_api_client() -> SeismicAPIClient:
    """获取 API 客户端实例"""
    return SeismicAPIClient()


def query_eq_by_epicenter(epicenter_lon: float, 
                          epicenter_lat: float, 
                          radius_km: float = 150.0,
                          days: int = 30,
                          min_mag: float = 1.0,
                          database: str = "huabei",
                          magnitude_type: str = "M",
                          etype: str = "天然") -> List[Dict]:
    """
    便捷函数：按震中查询地震
    
    Args:
        epicenter_lon/epicenter_lat: 震中经纬度
        radius_km: 查询半径
        days: 查询最近多少天
        min_mag: 最小震级
        database: 数据库名称
        magnitude_type: 震级类型
        etype: 地震类型
        
    Returns:
        地震数据列表
    """
    client = get_api_client()
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    return client.query_earthquakes_by_radius(
        database=database,
        magnitude_type=magnitude_type,
        start_date=start_date.strftime("%Y-%m-%d"),
        end_date=end_date.strftime("%Y-%m-%d"),
        epicenter_lon=epicenter_lon,
        epicenter_lat=epicenter_lat,
        radius_km=radius_km,
        min_magnitude=min_mag,
        etype=etype
    )


if __name__ == "__main__":
    # 测试
    client = get_api_client()
    
    # 测试按震中查询
    eqs = query_eq_by_epicenter(114.40, 34.62, radius_km=150.0, days=30, min_mag=1.0)
    print(f"查询到 {len(eqs)} 次地震")
    for eq in eqs[:5]:
        print(f"  {eq['date']} {eq['time']} M{eq['mag']:.1f} ({eq['lon']:.2f}, {eq['lat']:.2f})")
