#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震报告生成技能 - OpenClaw兼容接口
支持快速研判意见报告和首次会商意见报告生成
"""
import os
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional, Tuple, List

sys.path.insert(0, '/home/yr/workagent/skills/eq_cartopy_toolkit')

from geo_parser import GeoDataParser
from seismic_client import EnhancedSeismicClient, EarthquakeParams
from report_generator import QuickJudgmentReportGenerator, ConsultationReportGenerator

REPORT_DIR = '/home/yr/workagent/skills/eq_cartopy_toolkit/aftereqreport'

class EarthquakeReportSkill:
    """地震报告生成技能主类"""
    
    def __init__(self):
        self.geo_parser = GeoDataParser()
        self.seismic_client = EnhancedSeismicClient()
        self.quick_generator = QuickJudgmentReportGenerator(REPORT_DIR)
        self.consult_generator = ConsultationReportGenerator(REPORT_DIR)
        self._geo_parsed = False
    
    def _get_lunar_date(self, dt: Optional[datetime]) -> str:
        """获取农历日期（简化实现）"""
        if dt is None:
            return ''
        # 简单的农历月份映射（实际需要更复杂的计算）
        # 这里返回空字符串，实际使用时可以填充
        return ''
    
    def _ensure_geo_data(self):
        """确保地理数据已解析"""
        if not self._geo_parsed:
            self.geo_parser.parse_all()
            self._geo_parsed = True
    
    def validate_input(self, input_data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """验证输入参数"""
        errors = []
        
        # 必填项检查
        required_fields = ['magnitude', 'lon', 'lat']
        for field in required_fields:
            if field not in input_data:
                errors.append(f"缺少必填参数: {field}")
        
        if 'magnitude' in input_data:
            try:
                mag = float(input_data['magnitude'])
                if not (0 <= mag <= 10):
                    errors.append(f"震级必须在0到10之间，当前值: {mag}")
            except ValueError:
                errors.append(f"震级格式错误: {input_data['magnitude']}")
        
        if 'lat' in input_data:
            try:
                lat = float(input_data['lat'])
                if not (-90 <= lat <= 90):
                    errors.append(f"纬度必须在-90到90之间，当前值: {lat}")
            except ValueError:
                errors.append(f"纬度格式错误: {input_data['lat']}")
        
        if 'lon' in input_data:
            try:
                lon = float(input_data['lon'])
                if not (-180 <= lon <= 180):
                    errors.append(f"经度必须在-180到180之间，当前值: {lon}")
            except ValueError:
                errors.append(f"经度格式错误: {input_data['lon']}")
        
        if 'depth' in input_data:
            try:
                depth = float(input_data['depth'])
                if depth < 0:
                    errors.append(f"深度不能为负数，当前值: {depth}")
            except ValueError:
                errors.append(f"深度格式错误: {input_data['depth']}")
        
        return len(errors) == 0, errors
    
    def generate_quick_report(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """生成快速研判意见报告"""
        # 验证输入
        valid, errors = self.validate_input(input_data)
        if not valid:
            return {'success': False, 'errors': errors}
        
        try:
            # 解析参数
            params = self.seismic_client.parse_input_params(input_data)
            
            # 确保地理数据已解析
            self._ensure_geo_data()
            
            # 获取地理信息
            fault_info = self.geo_parser.get_fault_info(params.lon, params.lat)
            city_info = self.geo_parser.get_city_info(params.lon, params.lat)
            water_info = self.geo_parser.get_water_info(params.lon, params.lat)
            
            # 获取地震活动数据
            seismic_activity = self.seismic_client.get_seismic_activity_summary(params.lon, params.lat)
            
            # 获取50km范围3级以上地震
            eqs_50km_m3 = self.seismic_client.query_historical_earthquakes(
                params.lon, params.lat, radius_km=50, min_magnitude=3.0
            )
            seismic_activity['eqs_50km_m3'] = {
                'count': len(eqs_50km_m3),
                'earthquakes': [e.to_dict() for e in eqs_50km_m3]
            }
            
            # 获取余震信息
            aftershocks = []
            if params.origin_time:
                aftershocks = self.seismic_client.query_recent_earthquakes(
                    params.lon, params.lat, days=2, radius_km=30
                )
                # 过滤出震后的
                origin_dt = params.origin_time
                aftershocks = [e for e in aftershocks if datetime.strptime(e.date + ' ' + e.time, "%Y-%m-%d %H:%M:%S") >= origin_dt]
            
            # 构建报告数据
            report_data = {
                'issue_no': input_data.get('issue_no', '6'),
                'org_name': input_data.get('org_name', '河南省地震局'),
                'report_time': input_data.get('report_time', datetime.now().strftime('%Y年%m月%d日%H时%M分')),
                'title_line1': f"{params.origin_time.strftime('%m月%d日') if params.origin_time else '4月29日'}{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震",
                'title_line2': '快速研判意见',
                'location_name': input_data.get('location_name', '河南安阳市林州市'),
                'magnitude': params.magnitude,
                'earthquake_info': {
                    'month': params.origin_time.strftime('%m') if params.origin_time else '04',
                    'day': params.origin_time.strftime('%d') if params.origin_time else '29',
                    'hour': params.origin_time.strftime('%H') if params.origin_time else '16',
                    'minute': params.origin_time.strftime('%M') if params.origin_time else '10',
                    'lon': params.lon,
                    'lat': params.lat,
                    'depth': params.depth
                },
                'geographic_location': '太行山东麓丘陵与华北平原过渡带',
                'tectonic_location': '太行山山前断裂带与华北平原沉降带过渡区域',
                'administrative_region': input_data.get('location_name', '河南省安阳市林州市').replace('河南', '河南省'),
                'lunar_date': self._get_lunar_date(params.origin_time),
                'fault_info': fault_info,
                'city_info': city_info,
                'water_info': water_info,
                'seismic_activity': seismic_activity,
                'aftershocks': [e.to_dict() for e in aftershocks],
                'conclusion': f"{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震原震区近几日发生5级以上地震的可能性不大。",
                'report_to': '河南省人民政府，中国地震局',
                'send_to': '局办公室、监测司、震防司、',
                'editor': input_data.get('editor', '杨龙翔'),
                'reviewer': input_data.get('reviewer', '徐丹'),
                'signer': input_data.get('signer', '刘晨'),
                'filename': f"{datetime.now().strftime('%Y年%m月%d日')}{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震快速研判意见.docx"
            }
            
            # 生成报告
            filepath = self.quick_generator.generate(report_data)
            
            return {
                'success': True,
                'report_path': filepath,
                'report_type': 'quick_judgment',
                'data_summary': {
                    'fault_count': len(fault_info['nearby_faults']),
                    'city_count': len(city_info['nearby_cities']),
                    'eqs_20km_m2': seismic_activity['eqs_20km_m2']['count'],
                    'eqs_100km_m4': seismic_activity['eqs_100km_m4']['count'],
                    'sequence_types': seismic_activity['sequence_types']['percentages']
                }
            }
        
        except Exception as e:
            return {'success': False, 'errors': [str(e)]}
    
    def generate_consultation_report(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """生成首次会商意见报告"""
        # 验证输入
        valid, errors = self.validate_input(input_data)
        if not valid:
            return {'success': False, 'errors': errors}
        
        try:
            # 解析参数
            params = self.seismic_client.parse_input_params(input_data)
            
            # 确保地理数据已解析
            self._ensure_geo_data()
            
            # 获取地理信息
            fault_info = self.geo_parser.get_fault_info(params.lon, params.lat)
            city_info = self.geo_parser.get_city_info(params.lon, params.lat)
            
            # 获取地震活动数据
            seismic_activity = self.seismic_client.get_seismic_activity_summary(params.lon, params.lat)
            
            # 获取50km范围3级以上地震
            eqs_50km_m3 = self.seismic_client.query_historical_earthquakes(
                params.lon, params.lat, radius_km=50, min_magnitude=3.0
            )
            seismic_activity['eqs_50km_m3'] = {
                'count': len(eqs_50km_m3),
                'earthquakes': [e.to_dict() for e in eqs_50km_m3]
            }
            
            # 获取余震信息
            aftershocks = []
            if params.origin_time:
                aftershocks = self.seismic_client.query_recent_earthquakes(
                    params.lon, params.lat, days=2, radius_km=30
                )
                origin_dt = params.origin_time
                aftershocks = [e for e in aftershocks if datetime.strptime(e.date + ' ' + e.time, "%Y-%m-%d %H:%M:%S") >= origin_dt]
            
            # 构建报告数据
            report_data = {
                'issue_no': input_data.get('issue_no', '7'),
                'org_name': input_data.get('org_name', '河南省地震局'),
                'report_time': input_data.get('report_time', datetime.now().strftime('%Y年%m月%d日%H时%M分')),
                'title_text': f"{params.origin_time.strftime('%m月%d日') if params.origin_time else '4月29日'}{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震\n震后首次趋势研判意见",
                'location_name': input_data.get('location_name', '河南安阳市林州市'),
                'magnitude': params.magnitude,
                'earthquake_info': {
                    'month': params.origin_time.strftime('%m') if params.origin_time else '04',
                    'day': params.origin_time.strftime('%d') if params.origin_time else '29',
                    'hour': params.origin_time.strftime('%H') if params.origin_time else '16',
                    'minute': params.origin_time.strftime('%M') if params.origin_time else '10',
                    'lon': params.lon,
                    'lat': params.lat,
                    'depth': params.depth
                },
                'geographic_location': '太行山东麓山前地带',
                'tectonic_location': '晋冀鲁豫交界地区',
                'fault_info': fault_info,
                'city_info': city_info,
                'seismic_activity': seismic_activity,
                'aftershocks': [e.to_dict() for e in aftershocks],
                'seismic_anomaly_count': 1,
                'geophysical_anomaly_count': 1,
                'mining_info': '根据已有资料，震中周边5km范围内无大型矿区，5-15km范围内分布有零星小型采石场和历史遗留小煤窑，本次地震未触发非天然地震事件，初步排除矿山塌陷、爆破等非天然地震因素。',
                'conclusion': f"{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震，原震区近几日发生5级以上地震的可能性不大，密切关注震情发展。",
                'final_conclusion': f"综合分析认为，原震区近几日发生5级以上地震的可能性不大，密切关注震情发展。重点关注{fault_info['nearest_fault']['name']}的后续活动，加强与省地震局及相关市、县级地震部门的信息共享，做好震情跟踪、舆情应对和应急准备工作。",
                'send_to': '秘书组',
                'editor': input_data.get('editor', '杨龙翔'),
                'reviewer': input_data.get('reviewer', '徐丹'),
                'filename': f"{datetime.now().strftime('%Y年%m月%d日')}{input_data.get('location_name', '河南安阳市林州市')}{params.magnitude}级地震首次会商意见.docx"
            }
            
            # 生成报告
            filepath = self.consult_generator.generate(report_data)
            
            return {
                'success': True,
                'report_path': filepath,
                'report_type': 'consultation',
                'data_summary': {
                    'fault_count': len(fault_info['nearby_faults']),
                    'city_count': len(city_info['nearby_cities']),
                    'eqs_20km_m3': len([e for e in seismic_activity['eqs_20km_m2']['earthquakes'] if e['mag'] >= 3.0]),
                    'eqs_50km_m3': seismic_activity['eqs_50km_m3']['count'],
                    'aftershock_count': len(aftershocks),
                    'sequence_types': seismic_activity['sequence_types']['percentages']
                }
            }
        
        except Exception as e:
            import traceback
            return {'success': False, 'errors': [str(e), traceback.format_exc()]}

def main():
    """命令行主入口"""
    if len(sys.argv) < 2:
        print("用法: python eq_report_skill.py <report_type> [params_json]")
        print("report_type: quick | consultation")
        sys.exit(1)
    
    report_type = sys.argv[1]
    
    # 默认参数
    default_params = {
        'magnitude': 2.6,
        'lon': 113.95,
        'lat': 36.01,
        'depth': 10.0,
        'origin_time': '2026-04-29T16:10:00',
        'location_name': '河南安阳市林州市'
    }
    
    # 从命令行读取参数
    if len(sys.argv) >= 3:
        try:
            input_data = json.loads(sys.argv[2])
            default_params.update(input_data)
        except json.JSONDecodeError:
            print(f"JSON解析错误: {sys.argv[2]}")
            sys.exit(1)
    
    input_data = default_params
    
    # 创建技能实例并生成报告
    skill = EarthquakeReportSkill()
    
    if report_type == 'quick':
        result = skill.generate_quick_report(input_data)
    elif report_type == 'consultation':
        result = skill.generate_consultation_report(input_data)
    else:
        print(f"未知报告类型: {report_type}")
        sys.exit(1)
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    if result['success']:
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == '__main__':
    main()
