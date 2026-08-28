"""
公文转换器 (Gongwen Converter)
一键将文档转换为符合 GB/T 9704-2012 标准的党政机关公文格式

核心特性:
    - 支持多种公文类型（通知、报告、请示、函、批复、意见、决定等）
    - 同时输出 .docx 和 .pdf 格式
    - 全程本地处理，零网络请求，绝对隐私

用法:
    from gongwen import GongwenConverter

    converter = GongwenConverter()
    converter.convert("input.md", output_dir="./output")
"""

__version__ = "0.1.0"
__all__ = ["GongwenConverter", "__version__"]

from .converter import GongwenConverter
