#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
地震报告生成器模块 - 快速研判意见报告和首次会商意见报告
严格遵循模板格式规范
"""
import os
from datetime import datetime
from typing import Dict, Any, Optional
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

class ReportGenerator:
    """报告生成器基类"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = output_dir or os.path.dirname(os.path.abspath(__file__))
        self.doc = None
    
    def _format_time(self, time_str: str) -> str:
        """格式化时间字符串，去掉毫秒"""
        if '.' in time_str:
            return time_str.split('.')[0]
        return time_str
    
    def _format_magnitude(self, mag: float) -> str:
        """格式化震级，去掉前导零"""
        result = f"{mag:.1f}"
        if result.startswith('0') and len(result) > 1:
            result = result[1:]
        return result
    
    def _get_fault_type(self, flag: str) -> str:
        """根据flag获取断层性质描述"""
        flag_map = {
            '401': '正断',
            '82': '正断', '83': '正断', '81': '正断',
            '3': '正断', '4': '正断', '5': '正断',
            'normal': '正断',
            'reverse': '逆断',
            'strike': '走滑',
            '': '正断'
        }
        for f in flag.split(','):
            f = f.strip()
            if f in flag_map:
                return flag_map[f]
        return '正断'
    
    def _set_run_font(self, run, name='仿宋_GB2312', size=16, bold=False):
        """设置run的字体"""
        run.font.name = name
        run.font.size = Pt(size)
        run.font.bold = bold
        rPr = run._element.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.append(rFonts)
        rFonts.set(qn('w:eastAsia'), name)
        rFonts.set(qn('w:ascii'), name)
        rFonts.set(qn('w:hAnsi'), name)
    
    def _add_para(self, text: str, font='仿宋_GB2312', size=16, bold=False, 
                  first_line_indent: Optional[Cm] = None, align=None):
        """添加段落"""
        p = self.doc.add_paragraph()
        if align is not None:
            p.alignment = align
        if first_line_indent is not None:
            p.paragraph_format.first_line_indent = first_line_indent
        r = p.add_run(text)
        self._set_run_font(r, name=font, size=size, bold=bold)
        return p
    
    def _set_table_no_borders(self, table):
        """移除表格边框"""
        tbl = table._tbl
        tblPr = tbl.find(qn('w:tblPr'))
        tblBorders = OxmlElement('w:tblBorders')
        for border_name in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            border = OxmlElement(f'w:{border_name}')
            border.set(qn('w:val'), 'nil')
            tblBorders.append(border)
        existing = tblPr.find(qn('w:tblBorders'))
        if existing is not None:
            tblPr.remove(existing)
        tblPr.append(tblBorders)
    
    def _merge_cells(self, table, start_row, end_row, start_col, end_col, 
                     text, font='黑体', size=18, bold=True):
        """合并单元格"""
        a = table.cell(start_row, start_col)
        b = table.cell(end_row, end_col)
        a.merge(b)
        a.text = ''
        p = a.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        a.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        r = p.add_run(text)
        self._set_run_font(r, name=font, size=size, bold=bold)
    
    def _create_title_table(self, issue_no: str, org_name: str, report_time: str, 
                           title_line1: str, title_line2: str, rows=6):
        """创建标题表格"""
        title_table = self.doc.add_table(rows=rows, cols=2)
        title_table.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_table.autofit = False
        for row in title_table.rows:
            row.cells[0].width = Cm(8)
            row.cells[1].width = Cm(8)
        self._set_table_no_borders(title_table)
        
        self._merge_cells(title_table, 0, 0, 0, 1, '震 情 专 报', font='黑体', size=42, bold=True)
        self._merge_cells(title_table, 1, 1, 0, 1, issue_no, font='黑体', size=15, bold=False)
        
        c20 = title_table.cell(2, 0)
        c20.text = ''
        p20 = c20.paragraphs[0]
        p20.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r20 = p20.add_run(org_name)
        self._set_run_font(r20, name='楷体_GB2312', size=15, bold=True)
        
        c21 = title_table.cell(2, 1)
        c21.text = ''
        p21 = c21.paragraphs[0]
        p21.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        r21 = p21.add_run(report_time)
        self._set_run_font(r21, name='楷体_GB2312', size=15, bold=True)
        
        return title_table

class QuickJudgmentReportGenerator(ReportGenerator):
    """快速研判意见报告生成器"""
    
    def generate(self, data: Dict[str, Any]) -> str:
        """生成报告"""
        self.doc = Document()
        
        # 设置页面边距
        for section in self.doc.sections:
            section.top_margin = Cm(2.54)
            section.bottom_margin = Cm(2.54)
            section.left_margin = Cm(3.18)
            section.right_margin = Cm(3.18)
        
        # 标题表格
        report_time = data.get('report_time', datetime.now().strftime('%Y年%m月%d日%H时%M分'))
        title_line1 = data['title_line1']
        title_line2 = data['title_line2']
        
        title_table = self._create_title_table(
            issue_no=f"第 {data.get('issue_no', '1')} 期",
            org_name=data.get('org_name', '河南省地震局'),
            report_time=report_time,
            title_line1=title_line1,
            title_line2=title_line2
        )
        self._merge_cells(title_table, 4, 4, 0, 1, title_line1, font='黑体', size=18, bold=False)
        self._merge_cells(title_table, 5, 5, 0, 1, title_line2, font='黑体', size=18, bold=False)
        
        self.doc.add_paragraph()
        
        # 一、地震概况
        self._add_para('一、地震概况', font='黑体', size=16, first_line_indent=Cm(0.75))
        
        eq_info = data['earthquake_info']
        lunar_date = data.get('lunar_date', '')
        depth = data.get('depth', 10.0)
        
        # 构建地震概况文本
        text_parts = [
            f"中国地震台网正式测定：{eq_info['month']}月{eq_info['day']}日{eq_info['hour']}时{eq_info['minute']}分，",
            f"在{data['location_name']}(北纬{eq_info['lat']}度，东经{eq_info['lon']}度)发生{self._format_magnitude(data['magnitude'])}级地震，",
            f"震源深度{depth}公里。"
        ]
        
        if lunar_date:
            text_parts.append(f"本次地震发生在农历{lunar_date}，")
        
        text_parts.extend([
            f"震中位于{data.get('geographic_location', '')}，",
            f"行政区划上隶属于{data.get('administrative_region', '')}。"
        ])
        
        text1 = ''.join(text_parts)
        self._add_para(text1, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 二、震后趋势研判
        self._add_para('二、震后趋势研判', font='黑体', size=16, first_line_indent=Cm(0.75))
        
        self._add_para(f"{data.get('org_name', '')}开展震后会商快速研判，初步判定意见如下：", font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        conclusion = data['conclusion']
        p_concl = self.doc.add_paragraph()
        p_concl.paragraph_format.first_line_indent = Cm(0.75)
        r_concl = p_concl.add_run(conclusion)
        self._set_run_font(r_concl, name='仿宋_GB2312', size=16, bold=True)
        
        self._add_para('地震活动概况及主要判定依据如下：', font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 第 1 段：震中位置及最近断裂
        fault_info = data['fault_info']
        if fault_info.get('nearest_fault'):
            fault_type = self._get_fault_type(fault_info['nearest_fault'].get('flag', ''))
            
            # 构建断层信息
            fault_text = (f"本次地震发生在{data['location_name']}，震中位于{data.get('tectonic_location', '')}，"
                    f"距离最近的断层为{fault_info['nearest_fault']['name']}，距离约{fault_info['nearest_fault']['distance']}公里，"
                    f"断层性质为{fault_type}；其次为{fault_info['nearby_faults'][1]['name']}，"
                    f"距离约{fault_info['nearby_faults'][1]['distance']}公里；{fault_info['nearby_faults'][2]['name']}距离约{fault_info['nearby_faults'][2]['distance']}公里。")
            
            # 添加城市信息（如果有）
            nearby_cities = data['city_info'].get('nearby_cities', [])[:4]
            if nearby_cities:
                city_list = ', '.join([f"{c['name']}（直线距离约{c['distance']}公里）" for c in nearby_cities])
                text2 = fault_text + f"震中 50 公里范围内主要分布有{city_list}等城市。"
            else:
                text2 = fault_text
            
            self._add_para(text2, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))

        
        # 第2段: 20km 2级以上
        eqs_20km = data['seismic_activity']['eqs_20km_m2']
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        if eqs_20km["count"] > 0:
            max_mag = eqs_20km.get("max_mag", {})
            recent = eqs_20km.get("recent", {})
            nearest = eqs_20km.get("nearest", {})
            text3 = (f"1970 年以来，震中 20 公里范围内发生 2 级以上地震{eqs_20km["count"]}次，其中 2.0-2.9 级{eqs_20km["m2_3"]}次，"
                    f"3.0-3.9 级{eqs_20km["m3_4"]}次，4.0-4.9 级{eqs_20km["m4_5"]}次，5.0 级以上{eqs_20km["m5_plus"]}次。这些地震中，"
                    f"震级最大的为{max_mag.get("date","")} {max_mag.get("ename","")}{self._format_magnitude(max_mag.get("mag",0))}级地震（距离约{max_mag.get("distance",0)}公里），"
                    f"时间最近的为{recent.get("date","")} {recent.get("ename","")}{self._format_magnitude(recent.get("mag",0))}级地震，"
                    f"空间距离最近的为{nearest.get("date","")} {nearest.get("ename","")}{self._format_magnitude(nearest.get("mag",0))}级地震（距离约{nearest.get("distance",0)}公里）。")
        else:
            text3 = (f"1970 年以来，震中 20 公里范围内未发生 2 级以上地震。")
        self._add_para(text3, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 第3段: 100km 4级以上
        eqs_100km = data['seismic_activity']['eqs_100km_m4']
        if eqs_100km.get('max_mag'):
            max_mag_100 = eqs_100km['max_mag']
            text4 = (f"历史上，震中100公里范围内发生4级以上地震{eqs_100km['count']}次，其中4.0-4.9级{sum(1 for e in eqs_100km['earthquakes'] if 4.0 <= e['mag'] < 5.0)}次，"
                    f"5.0-5.9级{sum(1 for e in eqs_100km['earthquakes'] if 5.0 <= e['mag'] < 6.0)}次。这些地震中，"
                    f"震级最大的为{max_mag_100['date']} {max_mag_100.get('ename','')}{self._format_magnitude(max_mag_100['mag'])}级地震（距离约{max_mag_100['distance']}公里）。"
                    f"本区域未记录到6级及6级以上强震，整体处于中等地震活动水平。")
        else:
            text4 = f"历史上，震中100公里范围内未记录到4级以上地震。"
        self._add_para(text4, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 第4段: 序列类型
        # 第 4 段：序列类型
        seq_types = data['seismic_activity']['sequence_types']
        
        if seq_types['total'] > 0:
            text5 = (f"1970 年以来，统计震中 20 公里范围内 3 级以上地震序列共计{seq_types['total']}次。统计结果显示，"
                    f"3 级以上地震以主余型最多，共{seq_types['mainshock_aftershock']}次占{seq_types['percentages']['主余型']}%；震群型次之，"
                    f"共{seq_types['swarm']}次占{seq_types['percentages']['震群型']}%；孤立型{seq_types['isolated']}次占{seq_types['percentages']['孤立型']}%。"
                    f"结合本次地震前震后活动情况，综合判定本次地震序列类型属于主余型。")
        else:
            text5 = ("1970 年以来，震中 20 公里范围内未发生 3 级以上地震序列。"
                    f"结合本次地震前震后活动情况，综合判定本次地震序列类型属于主余型。")
        
        self._add_para(text5, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))

        
        # 序列类型统计表
        self._add_para('表1  震中20公里范围内3级以上地震序列类型统计', font='黑体', size=14, first_line_indent=Cm(0.75), align=WD_ALIGN_PARAGRAPH.CENTER)
        
        table_data = [
            ['序列类型', '个数', '百分比(%)'],
            ['主余型', seq_types['mainshock_aftershock'], seq_types['percentages']['主余型']],
            ['孤立型', seq_types['isolated'], seq_types['percentages']['孤立型']],
            ['震群型', seq_types['swarm'], seq_types['percentages']['震群型']],
            ['合计', seq_types['total'], 100]
        ]
        
        table = self.doc.add_table(rows=5, cols=3)
        table.style = 'Table Grid'
        table.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        for i, row in enumerate(table_data):
            for j, cell_text in enumerate(row):
                cell = table.cell(i, j)
                cell.text = ''
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                r = p.add_run(str(cell_text))
                self._set_run_font(r, name='宋体', size=12, bold=(i == 0))
        
        self.doc.add_paragraph()
        
        # 底部报/送信息
        footer_table = self.doc.add_table(rows=1, cols=1)
        self._set_table_no_borders(footer_table)
        fc = footer_table.cell(0, 0)
        fc.text = ''
        pfc = fc.paragraphs[0]
        pfc.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = pfc.add_run(f"报：{data.get('report_to', '河南省人民政府，中国地震局')}\n送：{data.get('send_to', '局办公室、监测司、震防司、')}\n编辑:{data.get('editor', '杨龙翔')}    审核人：{data.get('reviewer', '徐丹')}    签发人：{data.get('signer', '刘晨')}")
        self._set_run_font(r1, name='仿宋_GB2312', size=16)
        
        # 保存
        filename = data.get('filename', f"{datetime.now().strftime('%Y年%m月%d日')}{data['location_name']}{data['magnitude']}级地震快速研判意见.docx")
        filepath = os.path.join(self.output_dir, filename)
        self.doc.save(filepath)
        return filepath

class ConsultationReportGenerator(ReportGenerator):
    """首次会商意见报告生成器"""
    
    def generate(self, data: Dict[str, Any]) -> str:
        """生成报告"""
        self.doc = Document()
        
        # 设置页面边距
        for section in self.doc.sections:
            section.top_margin = Cm(2.54)
            section.bottom_margin = Cm(2.54)
            section.left_margin = Cm(3.18)
            section.right_margin = Cm(3.18)
        
        # 标题表格
        report_time = data.get('report_time', datetime.now().strftime('%Y年%m月%d日%H时%M分'))
        title_text = data['title_text']
        
        title_table = self._create_title_table(
            issue_no=f"第 {data.get('issue_no', '2')} 期",
            org_name=data.get('org_name', '河南省地震局'),
            report_time=report_time,
            title_line1='',
            title_line2='',
            rows=7
        )
        self._merge_cells(title_table, 5, 5, 0, 1, title_text, font='黑体', size=18, bold=False)
        
        self.doc.add_paragraph()
        
        # 一、地震概况
        self._add_para('一、地震概况', font='黑体', size=16, first_line_indent=Cm(0.75))
        
        eq_info = data['earthquake_info']
        text1 = f"河南地震台网正式测定：{eq_info['month']}月{eq_info['day']}日{eq_info['hour']}时{eq_info['minute']}分，在{data['location_name']}(北纬{eq_info['lat']}度，东经{eq_info['lon']}度)发生{self._format_magnitude(data['magnitude'])}级地震。"
        self._add_para(text1, font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 二、震后趋势研判
        self._add_para('二、震后趋势研判', font='黑体', size=16, first_line_indent=Cm(0.75))
        
        meet_minute = (int(eq_info['minute']) + 30) % 60
        meet_hour = int(eq_info['hour']) + ((int(eq_info['minute']) + 30) // 60)
        meet_hour_str = f"{meet_hour:02d}"
        meet_minute_str = f"{meet_minute:02d}"
        self._add_para(f"{data.get('org_name', '')}于{eq_info['month']}月{eq_info['day']}日{meet_hour_str}时{meet_minute_str}分召开震后趋势会商会，初步判定意见如下：", font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        conclusion = data['conclusion']
        p_concl = self.doc.add_paragraph()
        p_concl.paragraph_format.first_line_indent = Cm(0.75)
        r_concl = p_concl.add_run(conclusion)
        self._set_run_font(r_concl, name='仿宋_GB2312', size=16, bold=True)
        
        self._add_para('地震活动概况及判定依据如下：', font='仿宋_GB2312', size=16, first_line_indent=Cm(0.75))
        
        # 列表项1: 位置描述
        admin_region = data.get('location_name', '').replace('河南', '河南省')
        item1 = f"此次地震发生于{data['location_name']}，震中位于{data.get('geographic_location', '')}，行政区划上隶属{admin_region}。"
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item1)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项2: 震前15天
        recent_eqs = data['seismic_activity'].get('recent_earthquakes', [])
        pre_count = sum(1 for e in recent_eqs if e['distance'] <= 10 and e['mag'] >= 1.0)
        if pre_count > 0:
            item2 = f"此次地震前15天，震中附近区域10公里范围内发生1.0级以上地震{pre_count}次，震前24小时未收到前震序列自动识别告警信息。"
        else:
            item2 = f"此次地震前15天，震中附近区域10公里范围内未发生1.0级以上地震，震前24小时未收到前震序列自动识别告警信息。"
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item2)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项3: 最近断层
        fault_info = data['fault_info']
        fm_info = data['seismic_activity'].get('focal_mechanisms', [])
        fm_desc = ""
        if fm_info:
            fm = fm_info[0]
            if 'strike2' in fm and fm['strike2'] is not None:
                fm_desc = f"（参考同区震源机制解，节面I：走向{fm['strike1']}°，倾角{fm['dip1']}°，滑动角{fm['rake1']}°；节面II：走向{fm['strike2']}°，倾角{fm['dip2']}°，滑动角{fm['rake2']}°，结合本区构造背景分析，发震断层应为高倾角正断层）"
            else:
                fm_desc = f"（参考同区震源机制解，节面走向{fm['strike1']}°，倾角{fm['dip1']}°，滑动角{fm['rake1']}°，断层类型{fm['type']}）"
        
        fault_type = self._get_fault_type(fault_info['nearest_fault'].get('flag', ''))
        item3 = (f"此次地震位于{data.get('tectonic_location', '')}，距离最近的断层是{fault_info['nearest_fault']['name']}，"
                f"距离约{fault_info['nearest_fault']['distance']}公里，断层性质为{fault_type}；"
                f"其次为{fault_info['nearby_faults'][1]['name']}，距离约{fault_info['nearby_faults'][1]['distance']}公里；"
                f"{fault_info['nearby_faults'][2]['name']}距离约{fault_info['nearby_faults'][2]['distance']}公里。"
                f"本次地震震源机制显示为正断型{fm_desc}。")
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item3)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项4: 20km范围3级以上
        eqs_20km = data['seismic_activity']['eqs_20km_m2']
        eqs_3plus = [e for e in eqs_20km['earthquakes'] if e['mag'] >= 3.0]
        # 列表项 4: 20km 范围 3 级以上
        eqs_20km = data['seismic_activity']['eqs_20km_m2']
        eqs_3plus = [e for e in eqs_20km['earthquakes'] if e['mag'] >= 3.0]
        
        if eqs_20km['count'] > 0:
            max_mag = eqs_20km.get('max_mag', {})
            nearest = eqs_20km.get('nearest', {})
            item4 = (f"1970 年以来，震中 20 公里范围内发生 M≥3.0 级地震{len(eqs_3plus)}次（含余震）。其中，"
                    f"3.0≤M≤3.9 级地震{sum(1 for e in eqs_3plus if 3.0 <= e['mag'] < 4.0)}次，"
                    f"4.0≤M≤4.9 级地震{sum(1 for e in eqs_3plus if 4.0 <= e['mag'] < 5.0)}次，"
                    f"5.0≤M≤5.9 级地震{sum(1 for e in eqs_3plus if e['mag'] >= 5.0)}次。这些地震中，"
                    f"震级最大的为{max_mag.get('date','')} {max_mag.get('ename','')}{self._format_magnitude(max_mag.get('mag',0))}级地震（距离约{max_mag.get('distance',0)}公里），"
                    f"时间最近的为本次地震，空间距离最近的为{nearest.get('date','')} {nearest.get('ename','')}{self._format_magnitude(nearest.get('mag',0))}级地震（距离约{nearest.get('distance',0)}公里）。")
        else:
            item4 = (f"1970 年以来，震中 20 公里范围内未发生 M≥3.0 级地震。")
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item4)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项5: 50km范围3级以上
        eqs_50km = data['seismic_activity'].get('eqs_50km_m3', {'count': 0, 'earthquakes': []})
        item5 = (f"1970年以来，震中50公里范围内发生M≥3.0级地震{eqs_50km['count']}次（含余震）。其中，"
                f"3.0≤M≤3.9级地震{sum(1 for e in eqs_50km['earthquakes'] if 3.0 <= e['mag'] < 4.0)}次，"
                f"4.0≤M≤4.9级地震{sum(1 for e in eqs_50km['earthquakes'] if 4.0 <= e['mag'] < 5.0)}次，"
                f"5.0≤M≤5.9级地震{sum(1 for e in eqs_50km['earthquakes'] if e['mag'] >= 5.0)}次。")
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item5)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项 6: 序列类型
        seq_types = data['seismic_activity']['sequence_types']
        
        if seq_types['total'] > 0:
            item6 = (f"1970 年以来 3 级以上地震序列类型统计结果显示，震中附近 20 公里范围内主余型（{seq_types['mainshock_aftershock']}次）"
                    f"占{seq_types['percentages']['主余型']}%，震群型（{seq_types['swarm']}次）占{seq_types['percentages']['震群型']}%，"
                    f"孤立型（{seq_types['isolated']}次）占{seq_types['percentages']['孤立型']}%。"
                    f"综合判定本次地震序列类型属于主余型。")
        else:
            item6 = ("1970 年以来，震中附近 20 公里范围内未发生 3 级以上地震序列。"
                    f"综合判定本次地震序列类型属于主余型。")
        
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item6)

        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项7: 异常
        item7 = f"目前该区存在省内测震学异常{data.get('seismic_anomaly_count', 1)}项，地球物理场异常{data.get('geophysical_anomaly_count', 1)}项，均为背景性异常。"
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item7)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项8: 余震
        aftershocks = data.get('aftershocks', [])
        aftershock_desc = f"截至{report_time}，共计记录到ML0.0以上余震{len(aftershocks)}次"
        if aftershocks:
            max_aftershock = max(aftershocks, key=lambda x: x['mag'])
            aftershock_desc += f"，最大为{max_aftershock['date']} {max_aftershock['time']} {max_aftershock['ename']}ML{max_aftershock['mag']}。"
        item8 = aftershock_desc
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item8)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 列表项9: 矿区
        item9 = data.get('mining_info', '根据已有资料，震中周边5km范围内无大型矿区。')
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0.75)
        p.style = 'List Paragraph'
        r = p.add_run(item9)
        self._set_run_font(r, name='仿宋_GB2312', size=16)
        
        # 三、会商结论
        self._add_para('三、会商结论', font='黑体', size=16, first_line_indent=Cm(0.75))
        
        final_conclusion = data.get('final_conclusion', conclusion)
        p_c = self.doc.add_paragraph()
        p_c.paragraph_format.first_line_indent = Cm(0.75)
        r_c = p_c.add_run(final_conclusion)
        self._set_run_font(r_c, name='仿宋_GB2312', size=16)
        
        # 底部报/送
        self.doc.add_paragraph()
        footer_table = self.doc.add_table(rows=1, cols=1)
        self._set_table_no_borders(footer_table)
        fc = footer_table.cell(0, 0)
        fc.text = ''
        pfc = fc.paragraphs[0]
        pfc.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r1 = pfc.add_run(f"送：{data.get('send_to', '秘书组')}\n编辑：{data.get('editor', '杨龙翔')}    审核人：{data.get('reviewer', '徐丹')}    签发人：")
        self._set_run_font(r1, name='仿宋_GB2312', size=16)
        
        # 保存
        filename = data.get('filename', f"{datetime.now().strftime('%Y年%m月%d日')}{data['location_name']}{data['magnitude']}级地震首次会商意见.docx")
        filepath = os.path.join(self.output_dir, filename)
        self.doc.save(filepath)
        return filepath
