"""
输入文件解析器

支持 Markdown + YAML 前置元数据格式的输入文件，
将其解析为 GongwenDoc 数据模型。

输入文件格式示例:

    ---
    type: 通知
    doc_number: 国办发〔2024〕1号
    issuing_agency: 国务院办公厅
    signer: 张三
    recipient: 各省、自治区、直辖市人民政府
    date: 2024-01-15
    classification: ""
    urgency: ""
    cc:
      - 中央军委办公厅
    printing_agency: 国务院办公厅
    printing_date: 2024-01-16
    ---

    # 关于做好某某工作的通知

    各省、自治区、直辖市人民政府：

    ## 一、总体要求

    正文内容...
"""

import re
import os
from typing import Tuple, List, Optional
from datetime import datetime, date

import yaml

from .constants import DocType
from .models import GongwenDoc, Header, Body, VersionRecord, Attachment
from .templates import TEMPLATES


class InputParser:
    """
    输入文件解析器

    将 Markdown + YAML 前置元数据文件解析为 GongwenDoc 对象。
    """

    # YAML 前置元数据分隔符
    FRONT_MATTER_DELIMITER = "---"

    def parse(self, file_path: str) -> GongwenDoc:
        """
        解析输入文件

        Args:
            file_path: 输入文件路径（.md 格式）

        Returns:
            GongwenDoc 公文数据模型

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 文件格式错误
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"输入文件不存在: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        return self.parse_content(content)

    def parse_content(self, content: str) -> GongwenDoc:
        """
        解析文本内容

        Args:
            content: 文本内容（Markdown + YAML 前置元数据）

        Returns:
            GongwenDoc 公文数据模型
        """
        # 分离 YAML 前置元数据和 Markdown 正文
        front_matter, body_content = self._split_front_matter(content)

        # 解析 YAML 元数据
        metadata = yaml.safe_load(front_matter) if front_matter else {}

        if not isinstance(metadata, dict):
            metadata = {}

        # 解析 Markdown 正文
        title, body_text, attachments = self._parse_markdown_body(body_content)

        # 构建 GongwenDoc
        return self._build_gongwen_doc(metadata, title, body_text, attachments)

    def _split_front_matter(self, content: str) -> Tuple[str, str]:
        """
        分离 YAML 前置元数据和 Markdown 正文

        格式:
            ---
            yaml content
            ---
            markdown content
        """
        lines = content.strip().split('\n')

        # 检查是否以 --- 开头
        if not lines or lines[0].strip() != self.FRONT_MATTER_DELIMITER:
            # 无前置元数据，全部作为正文
            return "", content.strip()

        # 找到第二个 ---
        end_index = None
        for i in range(1, len(lines)):
            if lines[i].strip() == self.FRONT_MATTER_DELIMITER:
                end_index = i
                break

        if end_index is None:
            # 没有闭合的 ---，全部作为正文
            return "", content.strip()

        front_matter = '\n'.join(lines[1:end_index])
        body_content = '\n'.join(lines[end_index + 1:])

        return front_matter, body_content.strip()

    def _parse_markdown_body(
        self, body_content: str
    ) -> Tuple[str, str, List[Attachment]]:
        """
        解析 Markdown 正文

        提取标题（第一个 # 开头的行），
        分离附件说明，
        返回剩余正文。

        Returns:
            (title, body_text, attachments)
        """
        lines = body_content.split('\n')
        title = ""
        body_lines: List[str] = []
        attachments: List[Attachment] = []
        in_attachment_section = False

        for line in lines:
            stripped = line.strip()

            # 提取标题（第一个 # 开头的行）
            if not title and stripped.startswith('# ') and not stripped.startswith('## '):
                title = stripped[2:].strip()
                continue

            # 检测附件区域
            if re.match(r'^附件[:：]\s*$', stripped) or re.match(r'^附件[:：]\s*\d', stripped):
                in_attachment_section = True

            if in_attachment_section:
                # 解析附件条目
                att_match = re.match(r'^(\d+)\.\s*(.+)', stripped)
                if att_match:
                    attachments.append(Attachment(
                        name=att_match.group(2).strip(),
                        order=att_match.group(1),
                    ))
                elif stripped and not stripped.startswith('附件'):
                    # 附件续行（缩进的附件名称）
                    if attachments:
                        attachments[-1].name += " " + stripped
                continue

            body_lines.append(line)

        body_text = '\n'.join(body_lines).strip()
        return title, body_text, attachments

    def _build_gongwen_doc(
        self,
        metadata: dict,
        title: str,
        body_text: str,
        attachments: List[Attachment],
    ) -> GongwenDoc:
        """
        从解析结果构建 GongwenDoc 数据模型

        Args:
            metadata: YAML 前置元数据字典
            title: 从 Markdown 提取的标题
            body_text: 正文文本
            attachments: 附件列表

        Returns:
            GongwenDoc 数据模型
        """
        # 解析公文类型
        type_str = metadata.get('type', '通知')
        doc_type = self._parse_doc_type(type_str)

        # 解析日期
        issue_date = self._parse_date(metadata.get('date'))
        printing_date = self._parse_date(metadata.get('printing_date'))

        # 解析抄送
        cc = metadata.get('cc', [])
        if isinstance(cc, str):
            cc = [cc.strip() for cc in cc.split(',') if cc.strip()]

        # 版头抄送和版记抄送可能不同，优先用 cc 字段
        body_cc = cc if cc else []

        # 构建 Header
        header = Header(
            copy_number=metadata.get('copy_number', ''),
            issuing_agency=metadata.get('issuing_agency', ''),
            doc_number=metadata.get('doc_number', ''),
            signer=metadata.get('signer', ''),
            classification=metadata.get('classification', ''),
            urgency=metadata.get('urgency', ''),
            confidentiality_period=metadata.get('confidentiality_period', ''),
        )

        # 构建 Body
        # 标题优先使用元数据中的 title，其次使用 Markdown 提取的标题
        body_title = metadata.get('title', '') or title

        body = Body(
            title=body_title,
            recipient=metadata.get('recipient', ''),
            content=body_text,
            attachments=attachments,
            cc=body_cc,
            issuing_agency_name=metadata.get('issuing_agency_name', '') or metadata.get('issuing_agency', ''),
            issue_date=issue_date,
            notes=metadata.get('notes', ''),
            order_number=metadata.get('order_number', ''),
            attendees=metadata.get('attendees', []) or [],
            absentees=metadata.get('absentees', []) or [],
            observers=metadata.get('observers', []) or [],
        )

        # 构建 VersionRecord
        version_record = VersionRecord(
            cc=cc,
            printing_agency=metadata.get('printing_agency', ''),
            printing_date=printing_date,
        )

        return GongwenDoc(
            doc_type=doc_type,
            header=header,
            body=body,
            version_record=version_record,
        )

    @staticmethod
    def _parse_doc_type(type_str: str) -> DocType:
        """
        解析公文类型字符串为枚举

        支持中文名称和枚举值。
        """
        type_map = {t.value: t for t in DocType}

        # 精确匹配
        if type_str in type_map:
            return type_map[type_str]

        # 去空格后匹配
        type_str_clean = type_str.strip()
        if type_str_clean in type_map:
            return type_map[type_str_clean]

        # 模糊匹配
        for key, value in type_map.items():
            if type_str_clean in key or key in type_str_clean:
                return value

        # 默认返回通知
        return DocType.NOTICE

    @staticmethod
    def _parse_date(date_value) -> Optional[date]:
        """
        解析日期值

        支持:
        - date 对象
        - "2024-01-15" 格式字符串
        - "2024年1月15日" 格式字符串
        """
        if date_value is None:
            return None

        if isinstance(date_value, date):
            return date_value

        if isinstance(date_value, datetime):
            return date_value.date()

        if isinstance(date_value, str):
            date_value = date_value.strip()
            if not date_value:
                return None

            # 尝试 ISO 格式
            try:
                return date.fromisoformat(date_value)
            except ValueError:
                pass

            # 尝试中文格式 "2024年1月15日"
            match = re.match(
                r'(\d{4})年(\d{1,2})月(\d{1,2})日', date_value
            )
            if match:
                return date(
                    int(match.group(1)),
                    int(match.group(2)),
                    int(match.group(3)),
                )

            # 尝试 datetime 解析
            for fmt in ('%Y-%m-%d', '%Y/%m/%d', '%Y.%m.%d', '%Y年%m月%d日'):
                try:
                    return datetime.strptime(date_value, fmt).date()
                except ValueError:
                    continue

        return None
