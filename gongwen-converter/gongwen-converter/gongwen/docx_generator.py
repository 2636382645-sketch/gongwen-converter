"""
DOCX 公文生成器

依据 GB/T 9704-2012《党政机关公文格式》标准，
将公文数据模型渲染为符合规范的 .docx 文件。

核心排版要素:
    - 页面设置: A4 纸, 标准页边距
    - 版头: 密级/紧急程度/发文字号/签发人 + 红色分隔线
    - 主体: 标题/主送机关/正文/附件/落款/成文日期
    - 版记: 抄送/印发机关和日期 + 分隔线
    - 页码: 四号宋体, 页脚居中
"""

from typing import List, Tuple, Optional
from datetime import date

from docx import Document
from docx.shared import Pt, Cm, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from .constants import (
    PaperSize, Margin, FontName, FontSize, LineSpacing,
    DocType, TextAlign, RedLineColor, PageNumber, DocFormat,
    LetterFormat, CommandFormat, MemorandumFormat,
)
from .models import GongwenDoc, Header, Body, VersionRecord, Attachment
from .templates import get_template, DocTypeTemplate


class DocxGenerator:
    """
    DOCX 公文文档生成器

    将 GongwenDoc 数据模型转换为符合 GB/T 9704-2012 标准的 Word 文档。

    用法:
        gen = DocxGenerator()
        gen.generate(gongwen_doc, "output.docx")
    """

    def __init__(self):
        self.document: Document = Document()
        self.template: Optional[DocTypeTemplate] = None

    def generate(self, doc: GongwenDoc, output_path: str) -> str:
        """
        生成 DOCX 公文文件

        根据 GB/T 9704-2012 第7章和第10章，
        不同公文类型使用不同版式格式:
        - 标准格式（§7）: 决定、通知、报告、请示、批复等
        - 信函格式（§10.1）: 函
        - 命令格式（§10.2）: 命令/令
        - 纪要格式（§10.3）: 纪要

        Args:
            doc: 公文数据模型
            output_path: 输出文件路径

        Returns:
            输出文件路径
        """
        self.template = get_template(doc.doc_type)
        fmt = self.template.doc_format

        # 1. 页面设置（信函格式使用不同页边距）
        self._setup_page(fmt)

        # 根据版式格式分支渲染
        if fmt == DocFormat.LETTER:
            self._generate_letter(doc)
        elif fmt == DocFormat.COMMAND:
            self._generate_command(doc)
        elif fmt == DocFormat.MEMORANDUM:
            self._generate_memorandum(doc)
        else:
            self._generate_standard(doc)

        # 保存
        self.document.save(output_path)
        return output_path

    # ==================== 标准格式（§7）====================

    def _generate_standard(self, doc: GongwenDoc) -> None:
        """标准格式渲染"""
        # 版头: 份号→密级→紧急程度→发文机关标志→发文字号/签发人
        self._add_header(doc.header)
        # 红色分隔线
        self._add_red_line()
        # 主体: 标题→主送→正文→附件→落款→附注
        self._add_body(doc.body)
        # 版记: 抄送→印发机关和日期
        if doc.version_record.cc or doc.version_record.printing_agency:
            self._add_version_record(doc.version_record)
        # 页码: 奇右偶左+一字线
        self._add_page_number()

    # ==================== 信函格式（§10.1）====================

    def _generate_letter(self, doc: GongwenDoc) -> None:
        """
        信函格式渲染

        版式特征:
        - 发文机关标志后加"函"字，红色居中
        - 武文线: 发文字号下红色双线
        - 文武线: 首页版记下红色双线
        - 首页不标页码
        - 无份号、密级、紧急程度
        """
        # 发文机关标志（红色，居中，后加"函"字）
        agency_text = doc.header.issuing_agency
        if agency_text and not agency_text.endswith("函"):
            agency_text += "函"
        self._add_paragraph(
            agency_text,
            font_name=FontName.TITLE,
            font_size=LetterFormat.AGENCY_FONT_SIZE,
            bold=False,
            color=LetterFormat.AGENCY_COLOR,
            alignment=TextAlign.CENTER,
            line_spacing=30,
            space_before=12,
            space_after=6,
            font_fallback=FontName.TITLE_FALLBACK,
        )

        # 发文字号（居中）
        if doc.header.doc_number:
            self._add_paragraph(
                doc.header.doc_number,
                font_name=FontName.DOC_NUMBER,
                font_size=FontSize.DOC_NUMBER,
                alignment=TextAlign.CENTER,
                space_before=0,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 武文线（红色双线）
        self._add_double_red_line()

        # 主体: 标题→主送→正文→附件→落款→附注
        self._add_body(doc.body)

        # 简化版记
        if doc.version_record.cc or doc.version_record.printing_agency:
            self._add_letter_version_record(doc.version_record)

        # 文武线（红色双线）
        self._add_double_red_line()

        # 页码（首页不标页码，从第2页开始）
        self._add_letter_page_number()

    def _add_letter_version_record(self, vr: VersionRecord) -> None:
        """
        信函格式简化版记

        与标准格式版记的区别:
        - 无上方空行
        - 抄送和印发机关在同一区域
        """
        # 抄送
        if vr.cc:
            cc_text = "抄送：" + "，".join(vr.cc) + "。"
            self._add_paragraph(
                cc_text,
                font_name=FontName.VERSION_RECORD,
                font_size=FontSize.VERSION_RECORD,
                alignment=TextAlign.LEFT,
                line_spacing=LineSpacing.VERSION_RECORD,
                space_before=6,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 印发机关和印发日期
        if vr.printing_agency or vr.printing_date:
            parts = []
            if vr.printing_agency:
                parts.append(f" {vr.printing_agency}")
            if vr.printing_date:
                date_text = self._format_date(vr.printing_date) + "印发"
                parts.append(f"{date_text} ")
            text = "    ".join(parts)
            self._add_paragraph(
                text,
                font_name=FontName.VERSION_RECORD,
                font_size=FontSize.VERSION_RECORD,
                alignment=TextAlign.LEFT,
                line_spacing=LineSpacing.VERSION_RECORD,
                space_before=0,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

    def _add_double_red_line(self) -> None:
        """
        添加红色双线（信函格式武文线/文武线）

        国标规定: 红色，双线，横跨版心宽度。
        """
        p = self.document.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(3)
        pf.space_after = Pt(3)
        pf.line_spacing = Pt(1)

        # 添加段落上下边框作为双红线
        pPr = p._element.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        # 上线
        top = OxmlElement('w:top')
        top.set(qn('w:val'), 'single')
        top.set(qn('w:sz'), str(LetterFormat.LINE_WIDTH))
        top.set(qn('w:space'), '1')
        top.set(qn('w:color'), 'FF0000')
        pBdr.append(top)
        # 下线
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), str(LetterFormat.LINE_WIDTH))
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), 'FF0000')
        pBdr.append(bottom)
        pPr.append(pBdr)

    def _add_letter_page_number(self) -> None:
        """
        信函格式页码

        首页不标页码，从第2页起标注页码。
        实现方式: 设置首页页脚为空，奇偶页分别右左对齐。
        """
        section = self.document.sections[0]

        # 启用首页不同
        sectPr = section._sectPr
        titlePg = OxmlElement('w:titlePg')
        sectPr.append(titlePg)

        # 启用奇偶页不同
        existing = sectPr.find(qn('w:evenAndOddHeaders'))
        if existing is None:
            evenAndOdd = OxmlElement('w:evenAndOddHeaders')
            sectPr.append(evenAndOdd)

        # 首页页脚（空）
        first_footer = section.first_page_footer
        first_footer.is_linked_to_previous = False
        fp = first_footer.paragraphs[0] if first_footer.paragraphs else first_footer.add_paragraph()
        for run in fp.runs:
            run.text = ""

        # 奇数页页脚（居右）
        odd_footer = section.footer
        odd_footer.is_linked_to_previous = False
        self._setup_page_footer_paragraph(odd_footer, WD_ALIGN_PARAGRAPH.RIGHT)

        # 偶数页页脚（居左）
        try:
            even_footer = section.even_page_footer
            even_footer.is_linked_to_previous = False
            self._setup_page_footer_paragraph(even_footer, WD_ALIGN_PARAGRAPH.LEFT)
        except Exception:
            pass

    # ==================== 命令格式（§10.2）====================

    def _generate_command(self, doc: GongwenDoc) -> None:
        """
        命令格式渲染

        版式特征:
        - 发文机关标志后加"令"字，红色大字居中
        - 令号: "第×号"，红色居中
        - 无红色分隔线
        - 无份号、密级、紧急程度、发文字号
        - 落款: 发文机关署名 + 成文日期
        """
        # 发文机关标志（红色大字，居中，后加"令"）
        agency_text = doc.header.issuing_agency
        if agency_text and not agency_text.endswith("令"):
            agency_text += "令"
        self._add_paragraph(
            agency_text,
            font_name=FontName.TITLE,
            font_size=CommandFormat.AGENCY_FONT_SIZE,
            bold=True,
            color=CommandFormat.AGENCY_COLOR,
            alignment=TextAlign.CENTER,
            line_spacing=48,
            space_before=12,
            space_after=12,
            font_fallback=FontName.TITLE_FALLBACK,
        )

        # 令号（红色居中，二号）
        if doc.body.order_number:
            self._add_paragraph(
                doc.body.order_number,
                font_name=FontName.TITLE,
                font_size=CommandFormat.ORDER_NUMBER_FONT_SIZE,
                bold=False,
                color=CommandFormat.ORDER_NUMBER_COLOR,
                alignment=TextAlign.CENTER,
                line_spacing=30,
                space_before=6,
                space_after=12,
                font_fallback=FontName.TITLE_FALLBACK,
            )

        # 主体（标题→正文→落款，无主送机关）
        self._add_command_body(doc.body)

        # 页码
        self._add_page_number()

    def _add_command_body(self, body: Body) -> None:
        """
        命令主体

        与标准格式的区别:
        - 无主送机关
        - 落款为发文机关署名 + 成文日期（右空二字）
        """
        # 标题
        if body.title:
            self._add_title(body.title)

        # 正文内容
        if body.content:
            self._add_content(body.content)

        # 附件说明
        if body.attachments:
            self._add_attachment_description(body.attachments)

        # 发文机关署名（右空二字）
        if body.issuing_agency_name:
            self._add_paragraph(
                body.issuing_agency_name,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=12,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')

        # 成文日期
        if body.issue_date:
            date_str = self._format_date(body.issue_date)
            self._add_paragraph(
                date_str,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=0,
                space_after=12,
                font_fallback=FontName.BODY_FALLBACK,
            )
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')

    # ==================== 纪要格式（§10.3）====================

    def _generate_memorandum(self, doc: GongwenDoc) -> None:
        """
        纪要格式渲染

        版式特征:
        - 发文机关标志后加"纪要"字样，红色大字居中
        - 期号: "第×期"，仿宋三号居中
        - 无发文字号
        - 无红色分隔线
        - 无份号、密级、紧急程度
        - 出席人员名单
        - 正文: 会议主要情况和议定事项
        """
        # 发文机关标志（红色大字，居中，后加"纪要"）
        agency_text = doc.header.issuing_agency
        if agency_text and not agency_text.endswith("纪要"):
            agency_text += "纪要"
        self._add_paragraph(
            agency_text,
            font_name=FontName.TITLE,
            font_size=MemorandumFormat.AGENCY_FONT_SIZE,
            bold=True,
            color=MemorandumFormat.AGENCY_COLOR,
            alignment=TextAlign.CENTER,
            line_spacing=48,
            space_before=12,
            space_after=6,
            font_fallback=FontName.TITLE_FALLBACK,
        )

        # 期号（居中，仿宋三号）
        if doc.body.order_number:
            self._add_paragraph(
                doc.body.order_number,
                font_name=MemorandumFormat.ISSUE_NUMBER_FONT_NAME,
                font_size=MemorandumFormat.ISSUE_NUMBER_FONT_SIZE,
                alignment=TextAlign.CENTER,
                space_before=0,
                space_after=12,
                font_fallback=MemorandumFormat.ISSUE_NUMBER_FONT_FALLBACK,
            )

        # 出席人员名单
        self._add_memorandum_attendees(doc.body)

        # 标题
        if doc.body.title:
            self._add_title(doc.body.title)

        # 正文内容
        if doc.body.content:
            self._add_content(doc.body.content)

        # 附件说明
        if doc.body.attachments:
            self._add_attachment_description(doc.body.attachments)

        # 发文机关署名
        if doc.body.issuing_agency_name:
            self._add_paragraph(
                doc.body.issuing_agency_name,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=12,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')

        # 成文日期
        if doc.body.issue_date:
            date_str = self._format_date(doc.body.issue_date)
            self._add_paragraph(
                date_str,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=0,
                space_after=12,
                font_fallback=FontName.BODY_FALLBACK,
            )
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')

        # 页码
        self._add_page_number()

    def _add_memorandum_attendees(self, body: Body) -> None:
        """
        添加纪要出席人员名单

        格式:
        出席：XXX、XXX、XXX
        列席：XXX、XXX、XXX
        请假：XXX、XXX、XXX
        """
        has_attendees = body.attendees or body.absentees or body.observers
        if not has_attendees:
            return

        # 出席人员
        if body.attendees:
            text = "出席：" + "、".join(body.attendees)
            self._add_paragraph(
                text,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.LEFT,
                first_line_indent_chars=2,
                space_before=6,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 列席人员
        if body.observers:
            text = "列席：" + "、".join(body.observers)
            self._add_paragraph(
                text,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.LEFT,
                first_line_indent_chars=2,
                space_before=0,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 请假人员
        if body.absentees:
            text = "请假：" + "、".join(body.absentees)
            self._add_paragraph(
                text,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.LEFT,
                first_line_indent_chars=2,
                space_before=0,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

    # ==================== 页面设置 ====================

    def _setup_page(self, fmt: DocFormat = DocFormat.STANDARD) -> None:
        """
        设置纸张大小和页边距

        信函格式使用不同的页边距（GB/T 9704-2012 §10.1）。
        """
        section = self.document.sections[0]

        # 纸张大小: A4
        section.page_width = Mm(PaperSize.A4_WIDTH)
        section.page_height = Mm(PaperSize.A4_HEIGHT)

        # 页边距（信函格式不同）
        if fmt == DocFormat.LETTER:
            section.top_margin = Cm(LetterFormat.TOP_MARGIN)
            section.bottom_margin = Cm(LetterFormat.BOTTOM_MARGIN)
            section.left_margin = Cm(LetterFormat.LEFT_MARGIN)
            section.right_margin = Cm(LetterFormat.RIGHT_MARGIN)
        else:
            section.top_margin = Cm(Margin.TOP)
            section.bottom_margin = Cm(Margin.BOTTOM)
            section.left_margin = Cm(Margin.LEFT)
            section.right_margin = Cm(Margin.RIGHT)

        # 页眉页脚距离
        section.header_distance = Cm(Margin.HEADER)
        section.footer_distance = Cm(Margin.FOOTER)

    # ==================== 字体设置 ====================

    @staticmethod
    def _set_run_font(
        run,
        font_name: str,
        size: float,
        bold: bool = False,
        color: Optional[Tuple[int, int, int]] = None,
        font_fallback: Optional[str] = None,
    ) -> None:
        """
        设置 Run 的字体属性，包括东亚字体

        python-docx 默认不设置东亚字体，需要通过 XML 手动设置 w:eastAsia。
        """
        run.font.size = Pt(size)
        run.font.bold = bold

        if color:
            run.font.color.rgb = RGBColor(*color)

        # 设置西文字体
        run.font.name = font_name

        # 设置东亚字体（中文）
        r_element = run._element
        rPr = r_element.get_or_add_rPr()
        rFonts = rPr.find(qn('w:rFonts'))
        if rFonts is None:
            rFonts = OxmlElement('w:rFonts')
            rPr.insert(0, rFonts)

        rFonts.set(qn('w:eastAsia'), font_name)
        rFonts.set(qn('w:ascii'), font_name)
        rFonts.set(qn('w:hAnsi'), font_name)
        if font_fallback:
            rFonts.set(qn('w:cs'), font_fallback)

    @staticmethod
    def _set_paragraph_format(
        paragraph,
        alignment: str = TextAlign.JUSTIFY,
        line_spacing: float = LineSpacing.BODY,
        first_line_indent_chars: int = 0,
        space_before: float = 0,
        space_after: float = 0,
    ) -> None:
        """设置段落格式"""
        align_map = {
            TextAlign.CENTER: WD_ALIGN_PARAGRAPH.CENTER,
            TextAlign.LEFT: WD_ALIGN_PARAGRAPH.LEFT,
            TextAlign.RIGHT: WD_ALIGN_PARAGRAPH.RIGHT,
            TextAlign.JUSTIFY: WD_ALIGN_PARAGRAPH.JUSTIFY,
        }
        paragraph.alignment = align_map.get(alignment, WD_ALIGN_PARAGRAPH.JUSTIFY)

        pf = paragraph.paragraph_format
        pf.line_spacing = Pt(line_spacing)
        pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        pf.space_before = Pt(space_before)
        pf.space_after = Pt(space_after)

        # 首行缩进（按字符数）
        if first_line_indent_chars > 0:
            pPr = paragraph._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            # firstLineChars: 单位为百分之一字符，200 = 2字符
            ind.set(qn('w:firstLineChars'), str(first_line_indent_chars * 100))

    def _add_paragraph(
        self,
        text: str,
        font_name: str = FontName.BODY,
        font_size: float = FontSize.BODY,
        bold: bool = False,
        color: Optional[Tuple[int, int, int]] = None,
        alignment: str = TextAlign.JUSTIFY,
        line_spacing: float = LineSpacing.BODY,
        first_line_indent_chars: int = 0,
        space_before: float = 0,
        space_after: float = 0,
        font_fallback: Optional[str] = None,
    ):
        """添加一个带完整格式的段落"""
        p = self.document.add_paragraph()
        self._set_paragraph_format(
            p, alignment, line_spacing,
            first_line_indent_chars, space_before, space_after,
        )
        run = p.add_run(text)
        self._set_run_font(run, font_name, font_size, bold, color, font_fallback)
        return p

    # ==================== 版头 ====================

    def _add_header(self, header: Header) -> None:
        """
        添加版头要素

        版头包含（按国标顺序）:
        份号 → 密级 → 紧急程度 → 发文机关标志 → 发文字号/签发人
        """
        # 份号（6位阿拉伯数字，黑体三号，顶格左上角第一行）
        if header.copy_number:
            self._add_paragraph(
                header.copy_number,
                font_name=FontName.COPY_NUMBER,
                font_size=FontSize.COPY_NUMBER,
                alignment=TextAlign.LEFT,
                space_before=0,
                space_after=0,
            )

        # 密级和保密期限（黑体三号，左上角第二行）
        if header.classification:
            text = header.classification
            if header.confidentiality_period:
                text += f"★{header.confidentiality_period}"
            self._add_paragraph(
                text,
                font_name=FontName.CLASSIFICATION,
                font_size=FontSize.CLASSIFICATION,
                bold=False,
                alignment=TextAlign.LEFT,
                space_before=0,
                space_after=0,
            )

        # 紧急程度（黑体三号，左上角第三行）
        if header.urgency:
            self._add_paragraph(
                header.urgency,
                font_name=FontName.URGENCY,
                font_size=FontSize.URGENCY,
                bold=False,
                alignment=TextAlign.LEFT,
                space_before=0,
                space_after=6,
            )

        # 发文机关标志（红色大字，居中）
        if header.issuing_agency:
            self._add_paragraph(
                header.issuing_agency,
                font_name=FontName.TITLE,
                font_size=36,  # 小初
                bold=True,
                color=RedLineColor.RED,
                alignment=TextAlign.CENTER,
                line_spacing=48,
                space_before=12,
                space_after=12,
                font_fallback=FontName.TITLE_FALLBACK,
            )

        # 发文字号 和 签发人
        if self.template and self.template.needs_signer and header.signer:
            # 上行文：发文字号居左，签发人居右，同一行
            self._add_doc_number_and_signer(header.doc_number, header.signer)
        elif header.doc_number:
            # 普通公文：发文字号居中
            self._add_paragraph(
                header.doc_number,
                font_name=FontName.DOC_NUMBER,
                font_size=FontSize.DOC_NUMBER,
                alignment=TextAlign.CENTER,
                space_before=6,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

    def _add_doc_number_and_signer(self, doc_number: str, signer: str) -> None:
        """
        上行文版头：发文字号居左，签发人居右

        使用表格实现左右排列，然后隐藏边框。
        """
        table = self.document.add_table(rows=1, cols=2)
        table.autofit = True

        # 隐藏表格边框
        self._set_table_no_border(table)

        # 左侧：发文字号
        cell_left = table.cell(0, 0)
        p_left = cell_left.paragraphs[0]
        self._set_paragraph_format(p_left, TextAlign.LEFT, LineSpacing.BODY)
        run_left = p_left.add_run(doc_number)
        self._set_run_font(
            run_left, FontName.DOC_NUMBER, FontSize.DOC_NUMBER,
            font_fallback=FontName.BODY_FALLBACK,
        )

        # 右侧：签发人（"签发人"三字用仿宋，姓名用楷体）
        cell_right = table.cell(0, 1)
        p_right = cell_right.paragraphs[0]
        self._set_paragraph_format(p_right, TextAlign.RIGHT, LineSpacing.BODY)
        run_label = p_right.add_run("签发人：")
        self._set_run_font(
            run_label, FontName.SIGNER_LABEL, FontSize.SIGNER,
            font_fallback=FontName.BODY_FALLBACK,
        )
        run_signer = p_right.add_run(signer)
        self._set_run_font(
            run_signer, FontName.SIGNER_NAME, FontSize.SIGNER,
            font_fallback=FontName.SIGNER_NAME_FALLBACK,
        )

    @staticmethod
    def _set_table_no_border(table) -> None:
        """设置表格无边框"""
        tbl = table._tbl
        tblPr = tbl.tblPr
        borders = OxmlElement('w:tblBorders')
        for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
            border = OxmlElement(f'w:{edge}')
            border.set(qn('w:val'), 'none')
            border.set(qn('w:sz'), '0')
            borders.append(border)
        tblPr.append(borders)

    # ==================== 红色分隔线 ====================

    def _add_red_line(self) -> None:
        """
        添加版头与主体之间的红色分隔线

        国标规定: 红色, 宽度约 2 磅, 横跨版心宽度。
        """
        p = self.document.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(6)
        pf.space_after = Pt(12)
        pf.line_spacing = Pt(1)

        # 添加段落底边框作为红色线
        pPr = p._element.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '36')  # 线宽约 2.25pt (sz 单位: 1/8 pt)
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), 'FF0000')
        pBdr.append(bottom)
        pPr.append(pBdr)

    # ==================== 主体 ====================

    def _add_body(self, body: Body) -> None:
        """添加主体要素"""
        # 标题
        if body.title:
            self._add_title(body.title)

        # 主送机关
        if body.recipient:
            self._add_paragraph(
                body.recipient,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.LEFT,
                space_before=6,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 正文内容
        if body.content:
            self._add_content(body.content)

        # 附件说明
        if body.attachments:
            self._add_attachment_description(body.attachments)

        # 发文机关署名
        if body.issuing_agency_name:
            self._add_paragraph(
                body.issuing_agency_name,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=12,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )
            # 右缩进2字符（国标：右空二字）
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')  # 2字符右缩进

        # 成文日期（署名下一行，首字比署名右移2字）
        if body.issue_date:
            date_str = self._format_date(body.issue_date)
            self._add_paragraph(
                date_str,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.RIGHT,
                line_spacing=LineSpacing.BODY,
                space_before=0,
                space_after=12,
                font_fallback=FontName.BODY_FALLBACK,
            )
            p = self.document.paragraphs[-1]
            pPr = p._element.get_or_add_pPr()
            ind = pPr.find(qn('w:ind'))
            if ind is None:
                ind = OxmlElement('w:ind')
                pPr.append(ind)
            ind.set(qn('w:rightChars'), '200')  # 2字符右缩进

        # 附注（加圆括号，成文日期下一行左空二字）
        if body.notes:
            notes_text = body.notes
            if not notes_text.startswith('（'):
                notes_text = f"（{notes_text}）"
            self._add_paragraph(
                notes_text,
                font_name=FontName.BODY,
                font_size=FontSize.BODY,
                alignment=TextAlign.LEFT,
                space_before=6,
                space_after=6,
                font_fallback=FontName.BODY_FALLBACK,
            )

    def _add_title(self, title: str) -> None:
        """
        添加公文标题

        标题格式: 方正小标宋简体, 二号, 居中, 可多行
        标题前空 2 行
        """
        # 标题前空行
        for _ in range(2):
            p = self.document.add_paragraph()
            pf = p.paragraph_format
            pf.line_spacing = Pt(LineSpacing.TITLE)
            pf.space_before = Pt(0)
            pf.space_after = Pt(0)

        # 标题可能多行，每行居中
        lines = title.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            self._add_paragraph(
                line,
                font_name=FontName.TITLE,
                font_size=FontSize.TITLE,
                bold=False,
                alignment=TextAlign.CENTER,
                line_spacing=LineSpacing.TITLE,
                space_before=0,
                space_after=0,
                font_fallback=FontName.TITLE_FALLBACK,
            )

        # 标题后空行
        p = self.document.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = Pt(LineSpacing.TITLE)
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)

    def _add_content(self, content: str) -> None:
        """
        解析并添加正文内容

        支持 Markdown 简易语法:
        - ##### → 四级标题（仿宋，对应"（1）"层次）
        - #### → 三级标题（仿宋，对应"1."层次）
        - ### → 二级标题（楷体，对应"（一）"层次）
        - ## → 一级标题（黑体，对应"一、"层次）
        - - → 列表项
        - 普通文本 → 正文段落（仿宋, 首行缩进2字符）
        """
        elements = self._parse_content(content)
        for elem_type, text in elements:
            if elem_type == 'heading1':
                self._add_paragraph(
                    text,
                    font_name=FontName.HEADING1,
                    font_size=FontSize.HEADING1,
                    bold=False,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=6,
                    space_after=3,
                )
            elif elem_type == 'heading2':
                self._add_paragraph(
                    text,
                    font_name=FontName.HEADING2,
                    font_size=FontSize.HEADING2,
                    bold=False,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=3,
                    space_after=3,
                    font_fallback=FontName.HEADING2_FALLBACK,
                )
            elif elem_type == 'heading3':
                self._add_paragraph(
                    text,
                    font_name=FontName.HEADING3,
                    font_size=FontSize.HEADING3,
                    bold=False,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=3,
                    space_after=3,
                    font_fallback=FontName.BODY_FALLBACK,
                )
            elif elem_type == 'heading4':
                self._add_paragraph(
                    text,
                    font_name=FontName.HEADING4,
                    font_size=FontSize.BODY,
                    bold=False,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=3,
                    space_after=3,
                    font_fallback=FontName.BODY_FALLBACK,
                )
            elif elem_type == 'list_item':
                self._add_paragraph(
                    f"— {text}",
                    font_name=FontName.BODY,
                    font_size=FontSize.BODY,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=0,
                    space_after=0,
                    font_fallback=FontName.BODY_FALLBACK,
                )
            elif elem_type == 'attachment_note':
                self._add_paragraph(
                    text,
                    font_name=FontName.BODY,
                    font_size=FontSize.ATTACHMENT,
                    alignment=TextAlign.LEFT,
                    first_line_indent_chars=2,
                    space_before=6,
                    space_after=0,
                    font_fallback=FontName.BODY_FALLBACK,
                )
            else:
                # 普通正文段落
                self._add_paragraph(
                    text,
                    font_name=FontName.BODY,
                    font_size=FontSize.BODY,
                    alignment=TextAlign.JUSTIFY,
                    first_line_indent_chars=2,
                    space_before=0,
                    space_after=0,
                    font_fallback=FontName.BODY_FALLBACK,
                )

    @staticmethod
    def _parse_content(content: str) -> List[Tuple[str, str]]:
        """
        解析 Markdown 正文内容

        将 Markdown 文本解析为结构化元素列表。
        每个元素为 (类型, 文本) 元组。

        支持的类型:
        - heading1: 一级标题 (##)
        - heading2: 二级标题 (###)
        - heading3: 三级标题 (####)
        - heading4: 四级标题 (#####)
        - list_item: 列表项 (-)
        - attachment_note: 附件说明 (附件：)
        - paragraph: 普通段落
        """
        elements: List[Tuple[str, str]] = []
        lines = content.strip().split('\n')
        paragraph_buffer: List[str] = []

        def flush_paragraph():
            """将缓冲的文本合并为一个段落"""
            if paragraph_buffer:
                text = '\n'.join(paragraph_buffer).strip()
                if text:
                    elements.append(('paragraph', text))
                paragraph_buffer.clear()

        for raw_line in lines:
            line = raw_line.rstrip()

            # 空行 → 段落分隔
            if not line.strip():
                flush_paragraph()
                continue

            stripped = line.strip()

            # 标题（从长到短检测，避免误判）
            if stripped.startswith('##### '):
                flush_paragraph()
                elements.append(('heading4', stripped[6:].strip()))
            elif stripped.startswith('#### '):
                flush_paragraph()
                elements.append(('heading3', stripped[5:].strip()))
            elif stripped.startswith('### '):
                flush_paragraph()
                elements.append(('heading2', stripped[4:].strip()))
            elif stripped.startswith('## '):
                flush_paragraph()
                elements.append(('heading1', stripped[3:].strip()))
            elif stripped.startswith('- ') or stripped.startswith('* '):
                flush_paragraph()
                elements.append(('list_item', stripped[2:].strip()))
            elif stripped.startswith('附件'):
                flush_paragraph()
                elements.append(('attachment_note', stripped))
            else:
                paragraph_buffer.append(stripped)

        flush_paragraph()
        return elements

    def _add_attachment_description(self, attachments: List[Attachment]) -> None:
        """添加附件说明"""
        self._add_paragraph(
            "附件：",
            font_name=FontName.BODY,
            font_size=FontSize.ATTACHMENT,
            alignment=TextAlign.LEFT,
            first_line_indent_chars=2,
            space_before=12,
            space_after=0,
            font_fallback=FontName.BODY_FALLBACK,
        )
        for att in attachments:
            self._add_paragraph(
                f"{att.order}. {att.name}",
                font_name=FontName.BODY,
                font_size=FontSize.ATTACHMENT,
                alignment=TextAlign.LEFT,
                first_line_indent_chars=2,
                space_before=0,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )

    # ==================== 版记 ====================

    def _add_version_record(self, vr: VersionRecord) -> None:
        """
        添加版记

        版记包含: 上分隔线 → 抄送 → 下分隔线 → 印发机关和日期 → 底分隔线
        """
        # 版记上方空行
        p = self.document.add_paragraph()
        p.paragraph_format.space_before = Pt(24)
        p.paragraph_format.line_spacing = Pt(LineSpacing.VERSION_RECORD)

        # 上分隔线
        self._add_separator_line()

        # 抄送
        if vr.cc:
            cc_text = "抄送：" + "，".join(vr.cc) + "。"
            self._add_paragraph(
                cc_text,
                font_name=FontName.VERSION_RECORD,
                font_size=FontSize.VERSION_RECORD,
                alignment=TextAlign.LEFT,
                line_spacing=LineSpacing.VERSION_RECORD,
                space_before=0,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )

        # 下分隔线
        self._add_separator_line()

        # 印发机关和印发日期（机关左空一字，日期右空一字，日期后加"印发"）
        if vr.printing_agency or vr.printing_date:
            parts = []
            if vr.printing_agency:
                parts.append(f" {vr.printing_agency}")
            if vr.printing_date:
                date_text = self._format_date(vr.printing_date) + "印发"
                parts.append(f"{date_text} ")
            text = "    ".join(parts)
            self._add_paragraph(
                text,
                font_name=FontName.VERSION_RECORD,
                font_size=FontSize.VERSION_RECORD,
                alignment=TextAlign.LEFT,
                line_spacing=LineSpacing.VERSION_RECORD,
                space_before=0,
                space_after=0,
                font_fallback=FontName.BODY_FALLBACK,
            )
            # 底分隔线
            self._add_separator_line()

    def _add_separator_line(self) -> None:
        """添加黑色分隔线（版记用）"""
        p = self.document.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(1)

        pPr = p._element.get_or_add_pPr()
        pBdr = OxmlElement('w:pBdr')
        bottom = OxmlElement('w:bottom')
        bottom.set(qn('w:val'), 'single')
        bottom.set(qn('w:sz'), '6')  # 约 0.75pt
        bottom.set(qn('w:space'), '1')
        bottom.set(qn('w:color'), '000000')
        pBdr.append(bottom)
        pPr.append(pBdr)

    # ==================== 页码 ====================

    def _add_page_number(self) -> None:
        """
        添加页码

        国标规定: 四号半角宋体阿拉伯数字
        - 单页码: 居右空一字
        - 双页码: 居左空一字
        - 数字左右各放一条一字线（—）
        """
        section = self.document.sections[0]

        # 启用奇偶页不同页脚
        sectPr = section._sectPr
        existing = sectPr.find(qn('w:evenAndOddHeaders'))
        if existing is None:
            evenAndOdd = OxmlElement('w:evenAndOddHeaders')
            sectPr.append(evenAndOdd)

        # === 奇数页页脚（居右）===
        odd_footer = section.footer
        odd_footer.is_linked_to_previous = False
        self._setup_page_footer_paragraph(odd_footer, WD_ALIGN_PARAGRAPH.RIGHT)

        # === 偶数页页脚（居左）===
        try:
            even_footer = section.even_page_footer
            even_footer.is_linked_to_previous = False
            self._setup_page_footer_paragraph(even_footer, WD_ALIGN_PARAGRAPH.LEFT)
        except Exception:
            # 如果不支持奇偶页页脚，回退为居中
            pass

    def _setup_page_footer_paragraph(self, footer, alignment) -> None:
        """设置页脚段落：一字线 + 页码 + 一字线"""
        p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
        p.alignment = alignment

        # 清空已有内容
        for run in p.runs:
            run.text = ""

        # 左一字线
        run_dash1 = p.add_run("— ")
        self._set_run_font(run_dash1, PageNumber.FONT, PageNumber.SIZE)

        # 页码字段
        run_page = p.add_run()
        self._set_run_font(run_page, PageNumber.FONT, PageNumber.SIZE)

        fldChar1 = OxmlElement('w:fldChar')
        fldChar1.set(qn('w:fldCharType'), 'begin')

        instrText = OxmlElement('w:instrText')
        instrText.set(qn('xml:space'), 'preserve')
        instrText.text = ' PAGE \\* MERGEFORMAT '

        fldChar2 = OxmlElement('w:fldChar')
        fldChar2.set(qn('w:fldCharType'), 'end')

        run_page._element.append(fldChar1)
        run_page._element.append(instrText)
        run_page._element.append(fldChar2)

        # 右一字线
        run_dash2 = p.add_run(" —")
        self._set_run_font(run_dash2, PageNumber.FONT, PageNumber.SIZE)

    # ==================== 工具方法 ====================

    @staticmethod
    def _format_date(d: date) -> str:
        """
        格式化日期为公文标准格式

        国标规定: 使用阿拉伯数字, 不编虚位
        如: 2024年1月15日
        """
        return f"{d.year}年{d.month}月{d.day}日"
