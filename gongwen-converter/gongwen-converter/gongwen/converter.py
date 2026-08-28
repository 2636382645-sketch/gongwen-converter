"""
公文转换器主模块

协调输入解析、DOCX 生成、PDF 转换和隐私保护，
提供统一的 convert() 接口。

用法:
    from gongwen import GongwenConverter

    converter = GongwenConverter()
    result = converter.convert("input.md", output_dir="./output")
    print(result)
"""

import os
from typing import List, Optional, Union
from dataclasses import dataclass

from .parser import InputParser
from .docx_generator import DocxGenerator
from .pdf_converter import PdfConverter
from .privacy import PrivacyGuard, NetworkBlocker
from .models import GongwenDoc
from .templates import list_supported_types


@dataclass
class ConversionResult:
    """转换结果"""
    success: bool = True
    docx_path: str = ""
    pdf_path: str = ""
    errors: List[str] = None
    privacy_report: str = ""

    def __post_init__(self):
        if self.errors is None:
            self.errors = []

    def __str__(self) -> str:
        if not self.success:
            return f"转换失败: {'; '.join(self.errors)}"
        parts = ["转换成功!"]
        if self.docx_path:
            parts.append(f"  DOCX: {self.docx_path}")
        if self.pdf_path:
            parts.append(f"  PDF:  {self.pdf_path}")
        if self.privacy_report:
            parts.append("")
            parts.append(self.privacy_report)
        return "\n".join(parts)


class GongwenConverter:
    """
    公文转换器

    一键将 Markdown 文档转换为符合 GB/T 9704-2012 标准的公文格式，
    同时输出 .docx 和 .pdf 文件。

    核心特性:
        - 支持多种公文类型（通知、报告、请示、函等 15 种）
        - 同时输出 .docx 和 .pdf
        - 全程本地处理，零网络请求，绝对隐私

    用法:
        converter = GongwenConverter()

        # 基本用法
        result = converter.convert("input.md", output_dir="./output")

        # 只输出 DOCX
        result = converter.convert("input.md", output_dir="./output", formats=["docx"])

        # 获取隐私报告
        print(result.privacy_report)
    """

    def __init__(self):
        self.parser = InputParser()
        self.docx_generator = DocxGenerator()
        self.pdf_converter = PdfConverter()

    def convert(
        self,
        input_path: str,
        output_dir: str = ".",
        formats: Optional[List[str]] = None,
        base_name: Optional[str] = None,
        show_privacy_report: bool = True,
    ) -> ConversionResult:
        """
        转换文档为公文格式

        Args:
            input_path: 输入文件路径（.md 格式，含 YAML 前置元数据）
            output_dir: 输出目录，默认当前目录
            formats: 输出格式列表，默认 ["docx", "pdf"]
            base_name: 输出文件名（不含扩展名），默认使用输入文件名
            show_privacy_report: 是否生成隐私报告

        Returns:
            ConversionResult 转换结果
        """
        if formats is None:
            formats = ["docx", "pdf"]

        result = ConversionResult()

        # 使用 PrivacyGuard 确保零网络请求
        with PrivacyGuard() as guard:
            guard.record_input(input_path)

            try:
                # 1. 解析输入文件
                doc = self.parser.parse(input_path)

                # 2. 校验数据完整性
                errors = doc.validate()
                if errors:
                    result.success = False
                    result.errors = errors
                    return result

                # 3. 确定输出文件名
                if base_name is None:
                    base_name = os.path.splitext(
                        os.path.basename(input_path)
                    )[0]

                os.makedirs(output_dir, exist_ok=True)

                # 4. 生成 DOCX
                docx_path = os.path.join(output_dir, f"{base_name}.docx")
                self.docx_generator.generate(doc, docx_path)
                guard.record_output(docx_path)
                result.docx_path = os.path.abspath(docx_path)

                # 5. 生成 PDF（如果需要）
                if "pdf" in formats:
                    pdf_path = os.path.join(output_dir, f"{base_name}.pdf")
                    try:
                        self.pdf_converter.convert(docx_path, pdf_path)
                        guard.record_output(pdf_path)
                        result.pdf_path = os.path.abspath(pdf_path)
                    except RuntimeError as e:
                        # PDF 转换失败不阻断整个流程
                        result.errors.append(f"PDF 转换失败: {e}")
                        result.errors.append(
                            "DOCX 文件已生成，可手动使用 LibreOffice 转换。"
                        )

            except Exception as e:
                result.success = False
                result.errors.append(str(e))
                return result

            # 6. 生成隐私报告
            if show_privacy_report:
                result.privacy_report = guard.get_report_text()

        return result

    @staticmethod
    def list_types() -> list:
        """列出所有支持的公文类型"""
        return list_supported_types()

    @staticmethod
    def parse_from_content(content: str) -> GongwenDoc:
        """
        直接从文本内容解析公文数据模型

        适用于程序化调用，无需中间文件。
        """
        return InputParser().parse_content(content)
