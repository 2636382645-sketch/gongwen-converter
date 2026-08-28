"""
PDF 转换器

将 DOCX 文件转换为 PDF 格式。

支持的转换方式（按优先级）:
1. LibreOffice headless —— 跨平台，开源，推荐
2. docx2pdf —— 调用 Microsoft Word（仅 Windows/macOS）
3. unoconv —— LibreOffice 的 Python 封装

所有转换均在本地完成，不涉及任何网络请求。
"""

import os
import sys
import shutil
import subprocess
from typing import Optional


class PdfConverter:
    """
    PDF 转换器

    将已生成的 .docx 文件转换为 .pdf 文件。
    所有操作均在本地完成，零网络请求。

    用法:
        converter = PdfConverter()
        converter.convert("input.docx", "output.pdf")
    """

    # 转换后端名称
    BACKEND_LIBREOFFICE = "libreoffice"
    BACKEND_SOFFICE = "soffice"
    BACKEND_DOCX2PDF = "docx2pdf"
    BACKEND_UNOCONV = "unoconv"

    def __init__(self):
        self._backend: Optional[str] = None

    def convert(self, docx_path: str, pdf_path: Optional[str] = None) -> str:
        """
        将 DOCX 文件转换为 PDF

        Args:
            docx_path: 输入 DOCX 文件路径
            pdf_path: 输出 PDF 文件路径（可选，默认与 DOCX 同名）

        Returns:
            输出 PDF 文件路径

        Raises:
            FileNotFoundError: DOCX 文件不存在
            RuntimeError: 无可用的 PDF 转换后端
        """
        if not os.path.exists(docx_path):
            raise FileNotFoundError(f"DOCX 文件不存在: {docx_path}")

        if pdf_path is None:
            pdf_path = os.path.splitext(docx_path)[0] + '.pdf'

        # 自动检测可用的转换后端
        backend = self._detect_backend()

        if backend is None:
            raise RuntimeError(
                "未检测到可用的 PDF 转换后端。\n"
                "请安装以下任一工具:\n"
                "  1. LibreOffice (推荐): https://www.libreoffice.org/download/\n"
                "  2. docx2pdf: pip install docx2pdf (需要 Microsoft Word)\n"
                "  3. unoconv: pip install unoconv\n"
                "所有转换均在本地完成，不会发送任何数据到网络。"
            )

        if backend == self.BACKEND_LIBREOFFICE or backend == self.BACKEND_SOFFICE:
            self._convert_with_libreoffice(docx_path, pdf_path, backend)
        elif backend == self.BACKEND_DOCX2PDF:
            self._convert_with_docx2pdf(docx_path, pdf_path)
        elif backend == self.BACKEND_UNOCONV:
            self._convert_with_unoconv(docx_path, pdf_path)

        if not os.path.exists(pdf_path):
            raise RuntimeError(f"PDF 转换失败，输出文件未生成: {pdf_path}")

        return pdf_path

    def is_available(self) -> bool:
        """检查是否有可用的 PDF 转换后端"""
        return self._detect_backend() is not None

    def get_backend_name(self) -> str:
        """获取当前使用的转换后端名称"""
        if self._backend:
            return self._backend
        detected = self._detect_backend()
        return detected or "无可用后端"

    def _detect_backend(self) -> Optional[str]:
        """
        检测可用的 PDF 转换后端

        检测顺序: libreoffice → soffice → docx2pdf → unoconv
        """
        if self._backend:
            return self._backend

        # 1. LibreOffice (命令名可能是 libreoffice 或 soffice)
        for cmd in (self.BACKEND_LIBREOFFICE, self.BACKEND_SOFFICE):
            if shutil.which(cmd):
                self._backend = cmd
                return self._backend

        # 2. docx2pdf (Python 包，需要 Microsoft Word)
        try:
            import docx2pdf  # noqa: F401
            self._backend = self.BACKEND_DOCX2PDF
            return self._backend
        except ImportError:
            pass

        # 3. unoconv
        if shutil.which(self.BACKEND_UNOCONV):
            self._backend = self.BACKEND_UNOCONV
            return self._backend

        return None

    def _convert_with_libreoffice(
        self, docx_path: str, pdf_path: str, cmd: str
    ) -> None:
        """
        使用 LibreOffice headless 模式转换

        命令: libreoffice --headless --convert-to pdf --outdir <dir> <file>
        """
        output_dir = os.path.dirname(os.path.abspath(pdf_path))
        os.makedirs(output_dir, exist_ok=True)

        # LibreOffice 需要一个独立的用户配置目录，避免冲突
        temp_profile = os.path.join(
            os.environ.get('TEMP', '/tmp'),
            f'lo_profile_{os.getpid()}'
        )

        cmd_args = [
            cmd,
            '--headless',
            f'-env:UserInstallation=file://{temp_profile}',
            '--convert-to', 'pdf',
            '--outdir', output_dir,
            docx_path,
        ]

        try:
            result = subprocess.run(
                cmd_args,
                capture_output=True,
                text=True,
                timeout=120,  # 2分钟超时
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"LibreOffice 转换失败 (exit code {result.returncode}):\n"
                    f"stdout: {result.stdout}\n"
                    f"stderr: {result.stderr}"
                )
        except FileNotFoundError:
            raise RuntimeError(f"未找到 {cmd} 命令")
        except subprocess.TimeoutExpired:
            raise RuntimeError("LibreOffice 转换超时（120秒）")
        finally:
            # 清理临时配置目录
            try:
                shutil.rmtree(temp_profile, ignore_errors=True)
            except Exception:
                pass

        # LibreOffice 输出文件名与输入同名，需要重命名
        expected_output = os.path.join(
            output_dir,
            os.path.splitext(os.path.basename(docx_path))[0] + '.pdf'
        )

        if expected_output != pdf_path and os.path.exists(expected_output):
            shutil.move(expected_output, pdf_path)

    def _convert_with_docx2pdf(self, docx_path: str, pdf_path: str) -> None:
        """使用 docx2pdf 转换（需要 Microsoft Word）"""
        try:
            from docx2pdf import convert
            convert(docx_path, pdf_path)
        except ImportError:
            raise RuntimeError("docx2pdf 未安装，请运行: pip install docx2pdf")
        except Exception as e:
            raise RuntimeError(f"docx2pdf 转换失败: {e}")

    def _convert_with_unoconv(self, docx_path: str, pdf_path: str) -> None:
        """使用 unoconv 转换"""
        output_dir = os.path.dirname(os.path.abspath(pdf_path))
        os.makedirs(output_dir, exist_ok=True)

        cmd_args = [
            self.BACKEND_UNOCONV,
            '-f', 'pdf',
            '-o', pdf_path,
            docx_path,
        ]

        try:
            result = subprocess.run(
                cmd_args,
                capture_output=True,
                text=True,
                timeout=120,
            )

            if result.returncode != 0:
                raise RuntimeError(
                    f"unoconv 转换失败 (exit code {result.returncode}):\n"
                    f"stderr: {result.stderr}"
                )
        except FileNotFoundError:
            raise RuntimeError("未找到 unoconv 命令")
        except subprocess.TimeoutExpired:
            raise RuntimeError("unoconv 转换超时（120秒）")
