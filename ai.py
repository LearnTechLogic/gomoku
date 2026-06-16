"""AI模块入口：向后兼容导入"""
# 保持向后兼容：从ai_core导入AI类
from ai_core import AI

# 导出子模块供直接使用
from ai_search import Search
from ai_evaluation import Evaluation

__all__ = ['AI', 'Search', 'Evaluation']