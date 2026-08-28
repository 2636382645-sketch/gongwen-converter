"""
公文类型模板

为每种公文类型定义版式差异，包括:
- 标题结构（发文机关 + 事由 + 文种）
- 版头要素差异
- 主体排版差异
- 版记要素差异

依据 GB/T 9704-2012 及《党政机关公文处理工作条例》
"""

from dataclasses import dataclass
from typing import Dict

from .constants import DocType, DocFormat


@dataclass
class DocTypeTemplate:
    """
    公文类型模板

    定义某一公文类型的特定排版规则和要素要求。
    """
    doc_type: DocType                # 公文类型
    name: str                        # 类型名称
    description: str                 # 类型说明
    doc_format: DocFormat = DocFormat.STANDARD  # 版式格式
    needs_recipient: bool = True     # 是否需要主送机关
    needs_signer: bool = False      # 是否需要签发人（上行文需要）
    needs_cc: bool = True            # 是否需要抄送
    needs_doc_number: bool = True    # 是否需要发文字号
    is_upward: bool = False          # 是否为上行文（请示、报告等）
    title_suffix: str = ""           # 标题文种后缀


# 公文类型模板注册表
TEMPLATES: Dict[DocType, DocTypeTemplate] = {
    DocType.NOTICE: DocTypeTemplate(
        doc_type=DocType.NOTICE,
        name="通知",
        description="适用于发布、传达要求下级机关执行和有关单位周知或者执行的事项",
        needs_recipient=True,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="通知",
    ),
    DocType.REPORT: DocTypeTemplate(
        doc_type=DocType.REPORT,
        name="报告",
        description="适用于汇报工作、反映情况、回复上级机关的询问",
        needs_recipient=True,
        needs_signer=True,
        needs_cc=False,
        needs_doc_number=True,
        is_upward=True,
        title_suffix="报告",
    ),
    DocType.REQUEST: DocTypeTemplate(
        doc_type=DocType.REQUEST,
        name="请示",
        description="适用于向上级机关请求指示、批准",
        needs_recipient=True,
        needs_signer=True,
        needs_cc=False,
        needs_doc_number=True,
        is_upward=True,
        title_suffix="请示",
    ),
    DocType.APPROVAL: DocTypeTemplate(
        doc_type=DocType.APPROVAL,
        name="批复",
        description="适用于答复下级机关请示事项",
        needs_recipient=True,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="批复",
    ),
    DocType.LETTER: DocTypeTemplate(
        doc_type=DocType.LETTER,
        name="函",
        description="适用于不相隶属机关之间商洽工作、询问和答复问题、请求批准等",
        doc_format=DocFormat.LETTER,
        needs_recipient=True,
        needs_cc=False,
        needs_doc_number=True,
        title_suffix="函",
    ),
    DocType.OPINION: DocTypeTemplate(
        doc_type=DocType.OPINION,
        name="意见",
        description="适用于对重要问题提出见解和处理办法",
        needs_recipient=True,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="意见",
    ),
    DocType.DECISION: DocTypeTemplate(
        doc_type=DocType.DECISION,
        name="决定",
        description="适用于对重要事项作出决策和部署、奖惩有关单位和人员",
        needs_recipient=False,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="决定",
    ),
    DocType.ORDER: DocTypeTemplate(
        doc_type=DocType.ORDER,
        name="命令",
        description="适用于公布行政法规和规章、宣布施行重大强制性措施等",
        doc_format=DocFormat.COMMAND,
        needs_recipient=False,
        needs_cc=False,
        needs_doc_number=False,
        title_suffix="令",
    ),
    DocType.ANNOUNCEMENT: DocTypeTemplate(
        doc_type=DocType.ANNOUNCEMENT,
        name="公告",
        description="适用于向国内外宣布重要事项",
        needs_recipient=False,
        needs_cc=False,
        needs_doc_number=True,
        title_suffix="公告",
    ),
    DocType.PROCLAMATION: DocTypeTemplate(
        doc_type=DocType.PROCLAMATION,
        name="通告",
        description="适用于在一定范围内公布应当遵守或者周知的事项",
        needs_recipient=False,
        needs_cc=False,
        needs_doc_number=True,
        title_suffix="通告",
    ),
    DocType.MEMORANDUM: DocTypeTemplate(
        doc_type=DocType.MEMORANDUM,
        name="纪要",
        description="适用于记载会议主要情况和议定事项",
        doc_format=DocFormat.MEMORANDUM,
        needs_recipient=False,
        needs_cc=True,
        needs_doc_number=False,
        title_suffix="纪要",
    ),
    DocType.RESOLUTION: DocTypeTemplate(
        doc_type=DocType.RESOLUTION,
        name="决议",
        description="适用于经会议讨论通过的重大决策事项",
        needs_recipient=False,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="决议",
    ),
    DocType.BULLETIN: DocTypeTemplate(
        doc_type=DocType.BULLETIN,
        name="公报",
        description="适用于公布重要决定或者重大事项",
        needs_recipient=False,
        needs_cc=False,
        needs_doc_number=True,
        title_suffix="公报",
    ),
    DocType.INDICTMENT: DocTypeTemplate(
        doc_type=DocType.INDICTMENT,
        name="指控",
        description="适用于指控违法违纪行为",
        needs_recipient=True,
        needs_cc=True,
        needs_doc_number=True,
        title_suffix="指控书",
    ),
    DocType.PROPOSAL: DocTypeTemplate(
        doc_type=DocType.PROPOSAL,
        name="议案",
        description="适用于由法定机关向人民代表大会提请审议事项",
        needs_recipient=True,
        needs_cc=False,
        needs_doc_number=True,
        title_suffix="议案",
    ),
}


def get_template(doc_type: DocType) -> DocTypeTemplate:
    """
    获取指定公文类型的模板

    Args:
        doc_type: 公文类型枚举

    Returns:
        该类型的排版模板

    Raises:
        ValueError: 不支持的公文类型
    """
    if doc_type not in TEMPLATES:
        raise ValueError(f"不支持的公文类型: {doc_type}")
    return TEMPLATES[doc_type]


def list_supported_types() -> list:
    """列出所有支持的公文类型"""
    return [
        {
            "type": t.doc_type.value,
            "name": t.name,
            "description": t.description,
            "doc_format": t.doc_format.value,
        }
        for t in TEMPLATES.values()
    ]
