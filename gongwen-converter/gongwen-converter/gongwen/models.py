"""
公文数据模型

定义公文各要素的数据结构，作为输入解析和输出生成的中间层。
"""

from dataclasses import dataclass, field
from typing import List, Optional
from datetime import date

from .constants import (
    DocType,
    ClassificationLevel,
    UrgencyLevel,
)


@dataclass
class Header:
    """
    版头（眉首）要素
    包含份号、发文字号、签发人、密级、紧急程度等
    """
    copy_number: str = ""             # 份号（6位阿拉伯数字，如000001）
    issuing_agency: str = ""          # 发文机关标志
    doc_number: str = ""              # 发文字号，如"国办发〔2024〕1号"
    signer: str = ""                  # 签发人姓名
    classification: str = ""         # 密级
    urgency: str = ""                # 紧急程度
    confidentiality_period: str = ""  # 保密期限，如"5年"


@dataclass
class Attachment:
    """附件"""
    name: str                         # 附件名称
    order: str                         # 序号，如"1"、"2"


@dataclass
class Body:
    """
    主体要素
    包含标题、主送机关、正文、附件说明、落款等
    """
    title: str = ""                   # 公文标题
    recipient: str = ""               # 主送机关
    content: str = ""                 # 正文内容（Markdown格式）
    attachments: List[Attachment] = field(default_factory=list)  # 附件列表
    cc: List[str] = field(default_factory=list)                 # 抄送机关
    issuing_agency_name: str = ""     # 发文机关署名
    issue_date: Optional[date] = None  # 成文日期
    notes: str = ""                   # 附注（如联系人、联系电话等）
    # 命令格式专用
    order_number: str = ""            # 令号（如"第35号"）
    # 纪要格式专用
    attendees: List[str] = field(default_factory=list)       # 出席人员
    absentees: List[str] = field(default_factory=list)      # 请假人员
    observers: List[str] = field(default_factory=list)      # 列席人员


@dataclass
class VersionRecord:
    """
    版记（文尾）要素
    包含抄送、印发机关和印发日期等
    """
    cc: List[str] = field(default_factory=list)       # 抄送机关
    printing_agency: str = ""                          # 印发机关
    printing_date: Optional[date] = None               # 印发日期


@dataclass
class GongwenDoc:
    """
    完整的公文数据模型

    将一篇公文分解为版头、主体、版记三大部分，
    各部分独立配置，最终合并生成符合国标的公文文档。
    """
    doc_type: DocType = DocType.NOTICE   # 公文类型
    header: Header = field(default_factory=Header)      # 版头
    body: Body = field(default_factory=Body)            # 主体
    version_record: VersionRecord = field(default_factory=VersionRecord)  # 版记

    def validate(self) -> List[str]:
        """
        校验公文要素完整性，返回错误信息列表。
        空列表表示校验通过。
        """
        errors = []

        if not self.body.title:
            errors.append("公文标题不能为空")

        if not self.body.content:
            errors.append("正文内容不能为空")

        if self.doc_type in (DocType.REQUEST, DocType.REPORT, DocType.LETTER):
            if not self.body.recipient:
                errors.append(f"{self.doc_type.value}必须有主送机关")

        if self.doc_type == DocType.REQUEST:
            if not self.body.issue_date:
                errors.append("请示必须有成文日期")

        if self.header.classification and not self.header.confidentiality_period:
            errors.append("设定密级时必须同时设定保密期限")

        return errors

    def to_dict(self) -> dict:
        """转为字典，便于序列化和调试"""
        return {
            "doc_type": self.doc_type.value,
            "header": {
                "copy_number": self.header.copy_number,
                "issuing_agency": self.header.issuing_agency,
                "doc_number": self.header.doc_number,
                "signer": self.header.signer,
                "classification": self.header.classification,
                "urgency": self.header.urgency,
                "confidentiality_period": self.header.confidentiality_period,
            },
            "body": {
                "title": self.body.title,
                "recipient": self.body.recipient,
                "content": self.body.content,
                "attachments": [
                    {"name": a.name, "order": a.order}
                    for a in self.body.attachments
                ],
                "cc": self.body.cc,
                "issuing_agency_name": self.body.issuing_agency_name,
                "issue_date": self.body.issue_date.isoformat() if self.body.issue_date else None,
                "notes": self.body.notes,
                "order_number": self.body.order_number,
                "attendees": self.body.attendees,
                "absentees": self.body.absentees,
                "observers": self.body.observers,
            },
            "version_record": {
                "cc": self.version_record.cc,
                "printing_agency": self.version_record.printing_agency,
                "printing_date": self.version_record.printing_date.isoformat()
                if self.version_record.printing_date else None,
            },
        }
