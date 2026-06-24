"""
eq_cartopy_toolkit 完整测试套件
测试 API 接口、动态震中参数、图件生成功能
"""

import os
import sys
import unittest
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api_client import EarthquakeAPIClient, get_api_client, query_eq_by_epicenter
from base_map import create_base_figure, calculate_map_extent


class TestAPIConnection(unittest.TestCase):
    """测试 API 连接与认证"""
    
    def setUp(self):
        self.client = get_api_client()
    
    def test_client_initialization(self):
        """测试客户端初始化"""
        self.assertIsNotNone(self.client)
        self.assertEqual(self.client.base_url, "http://10.41.9.131:8000")
        self.assertIn("Authorization", self.client.headers)
    
    def test_headers_correct(self):
        """测试请求头正确性"""
        self.assertEqual(self.client.headers["Content-Type"], "application/json")
        self.assertTrue(self.client.headers["Authorization"].startswith("Bearer "))


class TestAPIQuery(unittest.TestCase):
    """测试 API 查询功能"""
    
    def setUp(self):
        self.client = get_api_client()
        self.end_date = datetime.now().strftime("%Y-%m-%d")
        self.start_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    
    def test_query_henan_earthquakes(self):
        """测试河南省地震查询"""
        eqs = self.client.query_henan_earthquakes(
            start_date=self.start_date,
            end_date=self.end_date,
            min_magnitude=2.0
        )
        # 至少应该返回一些数据或空列表（不报错）
        self.assertIsInstance(eqs, list)
    
    def test_query_by_epicenter(self):
        """测试根据震中查询"""
        eqs = self.client.query_earthquakes_by_epicenter(
            epicenter_lon=114.8,
            epicenter_lat=34.3,
            radius_km=100.0,
            start_date=self.start_date,
            end_date=self.end_date,
            min_magnitude=2.0
        )
        self.assertIsInstance(eqs, list)
    
    def test_query_params_building(self):
        """测试查询参数构建"""
        params = self.client._build_query_params(
            start_date=self.start_date,
            end_date=self.end_date,
            min_lat=31.25,
            max_lat=36.55,
            min_lon=110.2,
            max_lon=116.4,
            min_magnitude=2.0,
            location_name="河南"
        )
        
        self.assertEqual(params["type"], "range")
        self.assertEqual(params["database"], "huabei")
        self.assertEqual(params["etype"], "eq")
        self.assertEqual(params["location_name"], "河南")
        self.assertEqual(params["min_magnitude"], 2.0)


class TestEpicenterParameter(unittest.TestCase):
    """测试动态震中参数功能"""
    
    def test_calculate_map_extent(self):
        """测试地图范围计算"""
        # 测试案例 1：河南中部
        lon_min, lon_max, lat_min, lat_max = calculate_map_extent(114.8, 34.3, 100.0)
        # 验证范围包含震中
        self.assertLess(lon_min, 114.8)
        self.assertGreater(lon_max, 114.8)
        self.assertLess(lat_min, 34.3)
        self.assertGreater(lat_max, 34.3)
        # 验证范围大致正确（允许一定误差）
        self.assertAlmostEqual(lon_min, 113.71, places=1)
        self.assertAlmostEqual(lon_max, 115.89, places=1)
        self.assertAlmostEqual(lat_min, 33.40, places=1)
        self.assertAlmostEqual(lat_max, 35.20, places=1)
        
        # 测试案例 2：不同半径
        lon_min2, lon_max2, lat_min2, lat_max2 = calculate_map_extent(114.8, 34.3, 200.0)
        self.assertLess(lon_min2, lon_min)  # 半径越大，范围越大
        self.assertGreater(lon_max2, lon_max)
    
    def test_different_epicenter_locations(self):
        """测试不同震中位置"""
        test_cases = [
            (114.8, 34.3, 100.0),   # 河南中部
            (113.0, 35.0, 150.0),   # 河南西部
            (116.0, 33.5, 80.0),    # 河南东部
            (112.5, 33.0, 120.0),   # 河南南部
            (114.5, 36.0, 90.0),    # 河南北部
        ]
        
        for lon, lat, radius in test_cases:
            lon_min, lon_max, lat_min, lat_max = calculate_map_extent(lon, lat, radius)
            # 验证范围合理性
            self.assertLess(lon_min, lon)
            self.assertGreater(lon_max, lon)
            self.assertLess(lat_min, lat)
            self.assertGreater(lat_max, lat)
    
    def test_create_figure_with_epicenter(self):
        """测试带震中参数的图件创建"""
        # 测试默认参数
        fig, ax = create_base_figure()
        self.assertIsNotNone(fig)
        self.assertIsNotNone(ax)
        plt.close(fig)
        
        # 测试动态震中参数
        fig2, ax2 = create_base_figure(
            epicenter_lon=114.8,
            epicenter_lat=34.3,
            radius_km=100.0
        )
        self.assertIsNotNone(fig2)
        self.assertIsNotNone(ax2)
        self.assertEqual(ax2.epicenter_lon, 114.8)
        self.assertEqual(ax2.epicenter_lat, 34.3)
        plt.close(fig2)


class TestDataFormatting(unittest.TestCase):
    """测试数据格式化功能"""
    
    def setUp(self):
        self.client = get_api_client()
    
    def test_format_for_plotting(self):
        """测试绘图数据格式化"""
        test_data = [
            {"lon": 114.8, "lat": 34.3, "mag": 4.5, "time": "2024-01-01", "depth": 10},
            {"lon": 115.0, "lat": 34.5, "mag": 3.2, "time": "2024-01-02", "depth": 15},
        ]
        
        # 测试不包含深度
        plot_data = self.client.format_for_plotting(test_data, include_depth=False)
        self.assertEqual(len(plot_data), 2)
        self.assertEqual(len(plot_data[0]), 3)  # [lon, lat, mag]
        self.assertEqual(plot_data[0], [114.8, 34.3, 4.5])
        
        # 测试包含深度
        plot_data_depth = self.client.format_for_plotting(test_data, include_depth=True)
        self.assertEqual(len(plot_data_depth[0]), 4)  # [lon, lat, mag, depth]


class TestConvenientFunctions(unittest.TestCase):
    """测试便捷函数"""
    
    def test_query_eq_by_epicenter_function(self):
        """测试便捷查询函数"""
        eqs = query_eq_by_epicenter(
            epicenter_lon=114.8,
            epicenter_lat=34.3,
            radius_km=100.0,
            days=30,
            min_mag=2.0
        )
        self.assertIsInstance(eqs, list)


class TestMultipleEpicenterScenarios(unittest.TestCase):
    """测试多种震中组合场景"""
    
    def test_scenarion_1_henan_center(self):
        """场景 1：河南中部 (114.8, 34.3)"""
        fig, ax = create_base_figure(epicenter_lon=114.8, epicenter_lat=34.3, radius_km=100.0)
        # 验证中心点正确设置
        self.assertEqual(ax.epicenter_lon, 114.8)
        self.assertEqual(ax.epicenter_lat, 34.3)
        plt.close(fig)
    
    def test_scenario_2_henan_west(self):
        """场景 2：河南西部 (112.5, 34.0)"""
        fig, ax = create_base_figure(epicenter_lon=112.5, epicenter_lat=34.0, radius_km=120.0)
        self.assertEqual(ax.epicenter_lon, 112.5)
        self.assertEqual(ax.epicenter_lat, 34.0)
        plt.close(fig)
    
    def test_scenario_3_henan_east(self):
        """场景 3：河南东部 (116.0, 34.5)"""
        fig, ax = create_base_figure(epicenter_lon=116.0, epicenter_lat=34.5, radius_km=80.0)
        self.assertEqual(ax.epicenter_lon, 116.0)
        self.assertEqual(ax.epicenter_lat, 34.5)
        plt.close(fig)
    
    def test_scenario_4_henan_north(self):
        """场景 4：河南北部 (114.5, 36.0)"""
        fig, ax = create_base_figure(epicenter_lon=114.5, epicenter_lat=36.0, radius_km=90.0)
        self.assertEqual(ax.epicenter_lon, 114.5)
        self.assertEqual(ax.epicenter_lat, 36.0)
        plt.close(fig)
    
    def test_scenario_5_henan_south(self):
        """场景 5：河南南部 (114.0, 32.5)"""
        fig, ax = create_base_figure(epicenter_lon=114.0, epicenter_lat=32.5, radius_km=110.0)
        self.assertEqual(ax.epicenter_lon, 114.0)
        self.assertEqual(ax.epicenter_lat, 32.5)
        plt.close(fig)


def run_tests():
    """运行所有测试"""
    print("=" * 60)
    print("开始运行 eq_cartopy_toolkit 测试套件")
    print("=" * 60)
    
    # 创建测试套件
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # 添加测试类
    suite.addTests(loader.loadTestsFromTestCase(TestAPIConnection))
    suite.addTests(loader.loadTestsFromTestCase(TestAPIQuery))
    suite.addTests(loader.loadTestsFromTestCase(TestEpicenterParameter))
    suite.addTests(loader.loadTestsFromTestCase(TestDataFormatting))
    suite.addTests(loader.loadTestsFromTestCase(TestConvenientFunctions))
    suite.addTests(loader.loadTestsFromTestCase(TestMultipleEpicenterScenarios))
    
    # 运行测试
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    # 输出统计
    print("\n" + "=" * 60)
    print(f"测试统计：运行 {result.testsRun} 个测试")
    print(f"成功：{result.testsRun - len(result.failures) - len(result.errors)}")
    print(f"失败：{len(result.failures)}")
    print(f"错误：{len(result.errors)}")
    print("=" * 60)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
