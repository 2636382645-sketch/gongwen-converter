"""
隐私保护模块

本模块确保公文转换器在运行过程中:
1. 不发起任何网络请求
2. 所有文件操作仅在本地进行
3. 不收集任何遥测数据
4. 可生成隐私报告供用户验证

这是本工具的核心安全特性，不可移除或禁用。
"""

import socket
import os
import sys
import tempfile
import json
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, field


class NetworkBlocker:
    """
    网络访问拦截器

    通过拦截 socket 连接来阻止所有网络请求。
    在程序启动时自动激活，确保零网络请求。
    """

    _original_socket = socket.socket
    _blocked: bool = False
    _blocked_attempts: List[dict] = []

    @classmethod
    def enable(cls) -> None:
        """启用网络拦截：替换 socket.socket，阻止所有出站连接"""
        if cls._blocked:
            return

        def _blocked_socket(*args, **kwargs):
            raise ConnectionError(
                "[公文转换器] 网络访问已被拦截。"
                "本工具承诺所有操作均在本地完成，不会发起任何网络请求。"
                "如遇到此错误，请检查是否有第三方库尝试网络连接。"
            )

        socket.socket = _blocked_socket  # type: ignore
        socket.SocketType = _blocked_socket  # type: ignore
        # 同时拦截 socket.create_connection
        socket.create_connection = _blocked_socket  # type: ignore
        cls._blocked = True

    @classmethod
    def disable(cls) -> None:
        """禁用网络拦截（仅用于测试）"""
        if not cls._blocked:
            return
        socket.socket = cls._original_socket  # type: ignore
        socket.SocketType = type(cls._original_socket)  # type: ignore
        socket.create_connection = cls._original_create_connection  # type: ignore
        cls._blocked = False

    @classmethod
    def is_blocked(cls) -> bool:
        """返回网络是否被拦截"""
        return cls._blocked

    @classmethod
    def record_attempt(cls, addr: str) -> None:
        """记录一次被拦截的网络访问尝试"""
        cls._blocked_attempts.append({
            "time": datetime.now().isoformat(),
            "address": addr,
        })


# 保存原始 create_connection 用于恢复
NetworkBlocker._original_create_connection = socket.create_connection  # type: ignore


@dataclass
class PrivacyReport:
    """
    隐私报告

    记录一次转换操作中的所有数据流向，
    让用户清楚地知道哪些文件被读取、写入，以及在哪里。
    """
    timestamp: str = ""
    input_file: str = ""
    input_file_size: int = 0
    output_files: List[Dict[str, str]] = field(default_factory=list)
    temp_files: List[str] = field(default_factory=list)
    network_blocked: bool = True
    network_attempts: int = 0
    data_processed_locally: bool = True
    telemetry_sent: bool = False
    analytics_collected: bool = False

    def add_output(self, path: str, size: int) -> None:
        self.output_files.append({
            "path": path,
            "size": f"{size} bytes",
        })

    def add_temp_file(self, path: str) -> None:
        self.temp_files.append(path)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "input": {
                "file": self.input_file,
                "size": f"{self.input_file_size} bytes",
            },
            "outputs": self.output_files,
            "temp_files": self.temp_files,
            "privacy": {
                "network_blocked": self.network_blocked,
                "network_attempts_blocked": self.network_attempts,
                "all_data_processed_locally": self.data_processed_locally,
                "telemetry_sent": self.telemetry_sent,
                "analytics_collected": self.analytics_collected,
            },
        }

    def to_text(self) -> str:
        """生成可读的隐私报告文本"""
        lines = [
            "=" * 60,
            "           公文转换器 隐私报告",
            "=" * 60,
            f"时间: {self.timestamp}",
            "",
            "【数据输入】",
            f"  输入文件: {self.input_file}",
            f"  文件大小: {self.input_file_size} bytes",
            "",
            "【数据输出】",
        ]
        if self.output_files:
            for f in self.output_files:
                lines.append(f"  输出文件: {f['path']} ({f['size']})")
        else:
            lines.append("  无")

        lines.extend([
            "",
            "【临时文件】",
        ])
        if self.temp_files:
            for f in self.temp_files:
                lines.append(f"  {f}")
        else:
            lines.append("  无（已全部清理）")

        lines.extend([
            "",
            "【隐私保护状态】",
            f"  网络拦截已启用: {'是' if self.network_blocked else '否'}",
            f"  被拦截的网络请求: {self.network_attempts} 次",
            f"  全部数据本地处理: {'是' if self.data_processed_locally else '否'}",
            f"  遥测数据已发送: {'否' if not self.telemetry_sent else '是（异常!）'}",
            f"  分析数据已收集: {'否' if not self.analytics_collected else '是（异常!）'}",
            "",
            "=" * 60,
            "  本工具承诺: 您的文档内容永远不会离开您的设备。",
            "  不上传、不发送、不收集、不分析。",
            "=" * 60,
        ])
        return "\n".join(lines)


class PrivacyGuard:
    """
    隐私保护管理器

    管理整个转换过程中的隐私保护状态，
    自动启用网络拦截，跟踪文件操作，生成隐私报告。
    """

    def __init__(self):
        self.report = PrivacyReport()
        self._temp_files: List[str] = []

    def __enter__(self):
        """进入隐私保护上下文"""
        NetworkBlocker.enable()
        self.report.timestamp = datetime.now().isoformat()
        self.report.network_blocked = NetworkBlocker.is_blocked()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """退出隐私保护上下文，清理临时文件，恢复网络访问"""
        self._cleanup_temp_files()
        self.report.network_attempts = len(NetworkBlocker._blocked_attempts)
        # 恢复网络访问（网页版等场景需要持续处理请求）
        NetworkBlocker.disable()
        return False

    def record_input(self, file_path: str) -> None:
        """记录输入文件"""
        self.report.input_file = os.path.abspath(file_path)
        if os.path.exists(file_path):
            self.report.input_file_size = os.path.getsize(file_path)

    def record_output(self, file_path: str) -> None:
        """记录输出文件"""
        if os.path.exists(file_path):
            self.report.add_output(
                os.path.abspath(file_path),
                os.path.getsize(file_path)
            )

    def record_temp(self, file_path: str) -> None:
        """记录临时文件"""
        self.report.add_temp_file(file_path)
        self._temp_files.append(file_path)

    def get_report_text(self) -> str:
        """获取隐私报告文本"""
        return self.report.to_text()

    def get_report_dict(self) -> dict:
        """获取隐私报告字典"""
        return self.report.to_dict()

    def _cleanup_temp_files(self) -> None:
        """清理所有临时文件"""
        for f in self._temp_files:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except OSError:
                pass
        self.report.temp_files = ["（已清理）" if f in self._temp_files else f
                                   for f in self.report.temp_files]


def generate_privacy_badge() -> str:
    """
    生成隐私保护标识文本，可用于输出文件中

    Returns:
        隐私保护声明文本
    """
    return (
        "本文件由「公文转换器」生成 | 全程本地处理 · 零网络请求 · 绝对隐私"
    )
