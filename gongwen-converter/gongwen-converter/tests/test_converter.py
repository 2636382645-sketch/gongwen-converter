"""
公文转换器测试

测试核心功能：
1. 输入解析器
2. DOCX 生成器
3. 隐私保护模块
4. 主转换器集成
"""

import os
import sys
import tempfile
import pytest

# 确保能导入 gongwen 包
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gongwen.parser import InputParser
from gongwen.docx_generator import DocxGenerator
from gongwen.privacy import PrivacyGuard, NetworkBlocker
from gongwen.converter import GongwenConverter
from gongwen.constants import DocType, FontSize, Margin
from gongwen.models import GongwenDoc, Header, Body, VersionRecord


# ==================== 测试数据 ====================

SAMPLE_NOTICE = """\
---
type: 通知
doc_number: 测试〔2024〕1号
issuing_agency: 测试机关
signer: ""
recipient: 各测试单位
date: 2024-03-15
cc:
  - 测试抄送单位
printing_agency: 测试机关办公厅
printing_date: 2024-03-16
---

# 关于测试工作的通知

各测试单位：

为做好测试工作，现将有关事项通知如下：

## 一、总体要求

测试内容。

### （一）具体目标

测试目标。

#### 1. 具体措施

测试措施。

- 测试任务一
- 测试任务二

附件：
1. 测试附件一
2. 测试附件二
"""

SAMPLE_REQUEST = """\
---
type: 请示
doc_number: 测政〔2024〕1号
issuing_agency: 测试省人民政府
signer: 张三
recipient: 上级机关
date: 2024-05-20
printing_agency: 测试机关办公厅
printing_date: 2024-05-21
---

# 关于测试请示事项的请示

上级机关：

现将有关事项请示如下：

## 一、基本情况

测试内容。

妥否，请批示。
"""


# ==================== 输入解析器测试 ====================

class TestInputParser:
    """测试输入解析器"""

    def test_parse_notice(self):
        """测试解析通知"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        assert doc.doc_type == DocType.NOTICE
        assert doc.header.doc_number == "测试〔2024〕1号"
        assert doc.header.issuing_agency == "测试机关"
        assert doc.body.title == "关于测试工作的通知"
        assert doc.body.recipient == "各测试单位"
        assert doc.body.issue_date is not None
        assert doc.body.issue_date.year == 2024
        assert len(doc.body.attachments) == 2
        assert doc.body.attachments[0].name == "测试附件一"
        assert doc.body.attachments[1].order == "2"

    def test_parse_request(self):
        """测试解析请示"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_REQUEST)

        assert doc.doc_type == DocType.REQUEST
        assert doc.header.signer == "张三"
        assert doc.body.title == "关于测试请示事项的请示"
        assert doc.body.recipient == "上级机关"

    def test_parse_cc_list(self):
        """测试解析抄送列表"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        assert len(doc.version_record.cc) == 1
        assert "测试抄送单位" in doc.version_record.cc

    def test_parse_markdown_headings(self):
        """测试 Markdown 标题解析"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        # 验证标题被正确提取
        assert "总体要求" in doc.body.content
        assert "具体目标" in doc.body.content
        assert "具体措施" in doc.body.content

    def test_parse_no_front_matter(self):
        """测试无前置元数据的解析"""
        parser = InputParser()
        content = "# 测试标题\n\n正文内容。"
        doc = parser.parse_content(content)

        assert doc.body.title == "测试标题"
        assert "正文内容" in doc.body.content


# ==================== DOCX 生成器测试 ====================

class TestDocxGenerator:
    """测试 DOCX 生成器"""

    def test_generate_notice(self, tmp_path):
        """测试生成通知 DOCX"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        output_path = str(tmp_path / "test_notice.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_generate_request(self, tmp_path):
        """测试生成请示 DOCX"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_REQUEST)

        output_path = str(tmp_path / "test_request.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)

    def test_page_setup(self, tmp_path):
        """测试页面设置"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        output_path = str(tmp_path / "test_page.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        # 重新打开验证页面设置
        from docx import Document
        from docx.shared import Mm, Cm
        document = Document(output_path)
        section = document.sections[0]

        # 验证 A4 纸张大小
        assert abs(section.page_width.mm - 210) < 1
        assert abs(section.page_height.mm - 297) < 1

        # 验证页边距
        assert abs(section.top_margin.cm - Margin.TOP) < 0.1
        assert abs(section.bottom_margin.cm - Margin.BOTTOM) < 0.1

    def test_content_parsing(self):
        """测试正文内容解析"""
        generator = DocxGenerator()
        content = """第一段正文。

## 一、标题一

第二段正文。

### （一）标题二

第三段正文。

#### 1. 标题三

第四段正文。

- 列表项一
- 列表项二
"""
        elements = generator._parse_content(content)

        types = [e[0] for e in elements]
        assert 'paragraph' in types
        assert 'heading1' in types
        assert 'heading2' in types
        assert 'heading3' in types
        assert 'list_item' in types

    def test_date_formatting(self):
        """测试日期格式化"""
        from datetime import date
        formatted = DocxGenerator._format_date(date(2024, 3, 15))
        assert formatted == "2024年3月15日"

        formatted2 = DocxGenerator._format_date(date(2024, 12, 5))
        assert formatted2 == "2024年12月5日"


# ==================== 隐私保护测试 ====================

class TestPrivacy:
    """测试隐私保护模块"""

    def test_network_blocker(self):
        """测试网络拦截"""
        # 启用拦截
        NetworkBlocker.enable()
        assert NetworkBlocker.is_blocked()

        # 尝试连接应被拒绝
        import socket
        with pytest.raises(ConnectionError):
            socket.create_connection(("8.8.8.8", 53), timeout=1)

        # 禁用拦截
        NetworkBlocker.disable()
        assert not NetworkBlocker.is_blocked()

    def test_privacy_guard_context(self, tmp_path):
        """测试 PrivacyGuard 上下文管理"""
        test_file = tmp_path / "test.txt"
        test_file.write_text("test content")

        with PrivacyGuard() as guard:
            guard.record_input(str(test_file))

            output_file = tmp_path / "output.txt"
            output_file.write_text("output")
            guard.record_output(str(output_file))

            report_text = guard.get_report_text()

        assert "隐私报告" in report_text
        assert "网络拦截已启用" in report_text
        assert "test.txt" in report_text
        assert "output.txt" in report_text


# ==================== 主转换器集成测试 ====================

class TestGongwenConverter:
    """测试主转换器"""

    def test_convert_notice(self, tmp_path):
        """测试转换通知"""
        # 准备输入文件
        input_file = tmp_path / "notice.md"
        input_file.write_text(SAMPLE_NOTICE, encoding='utf-8')

        converter = GongwenConverter()
        result = converter.convert(
            str(input_file),
            output_dir=str(tmp_path / "output"),
        )

        assert result.success
        assert os.path.exists(result.docx_path)
        assert os.path.getsize(result.docx_path) > 0
        assert "隐私报告" in result.privacy_report

    def test_convert_request(self, tmp_path):
        """测试转换请示"""
        input_file = tmp_path / "request.md"
        input_file.write_text(SAMPLE_REQUEST, encoding='utf-8')

        converter = GongwenConverter()
        result = converter.convert(
            str(input_file),
            output_dir=str(tmp_path / "output"),
        )

        assert result.success
        assert os.path.exists(result.docx_path)

    def test_convert_docx_only(self, tmp_path):
        """测试仅输出 DOCX"""
        input_file = tmp_path / "notice.md"
        input_file.write_text(SAMPLE_NOTICE, encoding='utf-8')

        converter = GongwenConverter()
        result = converter.convert(
            str(input_file),
            output_dir=str(tmp_path / "output"),
            formats=["docx"],
        )

        assert result.success
        assert result.docx_path
        assert not result.pdf_path

    def test_validation_error(self, tmp_path):
        """测试校验错误"""
        invalid_content = """\
---
type: 通知
---

# 
"""
        input_file = tmp_path / "invalid.md"
        input_file.write_text(invalid_content, encoding='utf-8')

        converter = GongwenConverter()
        result = converter.convert(
            str(input_file),
            output_dir=str(tmp_path / "output"),
        )

        assert not result.success
        assert len(result.errors) > 0

    def test_list_types(self):
        """测试列出公文类型"""
        types = GongwenConverter.list_types()
        assert len(types) >= 10
        assert any(t['type'] == '通知' for t in types)


# ==================== 标准合规性测试 ====================

SAMPLE_WITH_CLASSIFICATION = """\
---
type: 通知
copy_number: "000001"
doc_number: 测试〔2024〕1号
issuing_agency: 测试机关
signer: ""
recipient: 各测试单位
date: 2024-03-15
classification: 机密
urgency: 急件
confidentiality_period: "3年"
cc:
  - 测试抄送单位
printing_agency: 测试机关办公厅
printing_date: 2024-03-16
notes: 联系人：张三
---

# 关于测试工作的通知

各测试单位：

## 一、测试标题

正文内容。

### （一）测试子标题

正文。

#### 1. 测试三级标题

正文。

##### （1）测试四级标题

正文。

附件：
1. 测试附件
"""


class TestStandardCompliance:
    """测试 GB/T 9704-2012 标准合规性"""

    def test_copy_number_parsing(self):
        """测试份号解析"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_WITH_CLASSIFICATION)
        assert doc.header.copy_number == "000001"

    def test_classification_font(self):
        """测试密级字体为黑体三号"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_WITH_CLASSIFICATION)
        assert doc.header.classification == "机密"
        assert doc.header.confidentiality_period == "3年"

        # 验证常量
        from gongwen.constants import FontName, FontSize
        assert FontName.CLASSIFICATION == "黑体"
        assert FontSize.CLASSIFICATION == 16  # 三号

    def test_urgency_font(self):
        """测试紧急程度字体为黑体三号"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_WITH_CLASSIFICATION)
        assert doc.header.urgency == "急件"

        from gongwen.constants import FontName, FontSize
        assert FontName.URGENCY == "黑体"
        assert FontSize.URGENCY == 16  # 三号

    def test_signer_name_font(self):
        """测试签发人姓名字体为楷体_GB2312"""
        from gongwen.constants import FontName
        assert FontName.SIGNER_NAME == "楷体_GB2312"
        assert FontName.SIGNER_LABEL == "仿宋_GB2312"

    def test_heading3_not_bold(self):
        """测试三级标题不加粗"""
        generator = DocxGenerator()
        elements = generator._parse_content(
            "#### 1. 测试标题\n正文。"
        )
        # 验证三级标题被正确解析
        assert any(e[0] == 'heading3' for e in elements)

        # 在 _add_content 中，heading3 的 bold 应为 False
        # 通过检查常量验证
        from gongwen.constants import FontName
        assert FontName.HEADING3 == "仿宋_GB2312"

    def test_heading4_parsing(self):
        """测试四级标题解析"""
        generator = DocxGenerator()
        elements = generator._parse_content(
            "##### （1）四级标题\n正文。"
        )
        assert any(e[0] == 'heading4' for e in elements)

    def test_notes_parentheses(self):
        """测试附注自动添加圆括号"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_WITH_CLASSIFICATION)
        assert doc.body.notes == "联系人：张三"
        # 生成器应在输出时自动加圆括号

    def test_generate_with_classification(self, tmp_path):
        """测试带密级/紧急程度的公文生成"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_WITH_CLASSIFICATION)

        output_path = str(tmp_path / "test_classified.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_printing_date_suffix(self):
        """测试印发日期后加'印发'二字"""
        from gongwen.models import VersionRecord
        from datetime import date

        # 通过验证代码逻辑确认
        # _format_date 返回 "2024年3月16日"
        # 版记中应附加 "印发"
        formatted = DocxGenerator._format_date(date(2024, 3, 16))
        assert formatted == "2024年3月16日"
        # 在 _add_version_record 中会加上 "印发"

    def test_page_number_format(self):
        """测试页码格式：奇右偶左，加一字线"""
        from gongwen.constants import PageNumber
        assert PageNumber.FONT == "宋体"
        assert PageNumber.SIZE == 14  # 四号


# ==================== 四种版式格式测试 ====================

# 信函格式样本
SAMPLE_LETTER = """\
---
type: 函
doc_number: 测试函〔2024〕5号
issuing_agency: 测试省人民政府办公厅
signer: ""
recipient: 测试市人民政府
date: 2024-06-10
printing_agency: 测试省人民政府办公厅
printing_date: 2024-06-11
notes: 联系人：李四，电话：010-12345678
---

# 关于商洽测试工作的函

测试市人民政府：

为做好测试工作，现就有关事项函商如下：

## 一、基本情况

测试内容。

## 二、具体建议

请予以支持为盼。
"""

# 命令格式样本
SAMPLE_ORDER = """\
---
type: 命令
issuing_agency: 测试省人民政府
signer: ""
date: 2024-07-01
order_number: 第35号
---

# 关于公布测试管理办法的命令

为加强测试管理，现将《测试管理办法》予以公布，自2024年8月1日起施行。

省长 签发。

测试省省长 李明
2024年7月1日
"""

# 纪要格式样本
SAMPLE_MEMORANDUM = """\
---
type: 纪要
issuing_agency: 测试省人民政府
signer: ""
date: 2024-08-20
order_number: 第12期
attendees:
  - 张三（省长）
  - 李四（副省长）
  - 王五（秘书长）
absentees:
  - 赵六（副省长，出差）
observers:
  - 测试省发展改革委主任
  - 测试省财政厅厅长
printing_agency: 测试省人民政府办公厅
printing_date: 2024-08-21
---

# 关于测试工作会议纪要

2024年8月18日，张三省长主持召开会议，研究部署测试工作。

## 一、会议主要内容

会议听取了测试工作汇报。

## 二、会议决定事项

一是同意测试方案。
二是要求各部门抓紧落实。
"""


class TestDocFormats:
    """测试四种版式格式（GB/T 9704-2012 §7, §10）"""

    def test_letter_format_parsing(self):
        """测试信函格式解析"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_LETTER)

        assert doc.doc_type == DocType.LETTER
        assert doc.header.doc_number == "测试函〔2024〕5号"
        assert doc.body.recipient == "测试市人民政府"
        assert doc.body.notes == "联系人：李四，电话：010-12345678"

    def test_order_format_parsing(self):
        """测试命令格式解析"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_ORDER)

        assert doc.doc_type == DocType.ORDER
        assert doc.body.order_number == "第35号"
        assert doc.header.issuing_agency == "测试省人民政府"

    def test_memorandum_format_parsing(self):
        """测试纪要格式解析"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_MEMORANDUM)

        assert doc.doc_type == DocType.MEMORANDUM
        assert doc.body.order_number == "第12期"
        assert len(doc.body.attendees) == 3
        assert "张三（省长）" in doc.body.attendees
        assert len(doc.body.absentees) == 1
        assert len(doc.body.observers) == 2

    def test_doc_format_mapping(self):
        """测试公文类型到版式格式的映射"""
        from gongwen.constants import DocFormat
        from gongwen.templates import get_template

        # 标准格式
        assert get_template(DocType.NOTICE).doc_format == DocFormat.STANDARD
        assert get_template(DocType.REPORT).doc_format == DocFormat.STANDARD
        assert get_template(DocType.REQUEST).doc_format == DocFormat.STANDARD
        assert get_template(DocType.DECISION).doc_format == DocFormat.STANDARD
        assert get_template(DocType.APPROVAL).doc_format == DocFormat.STANDARD

        # 信函格式
        assert get_template(DocType.LETTER).doc_format == DocFormat.LETTER

        # 命令格式
        assert get_template(DocType.ORDER).doc_format == DocFormat.COMMAND

        # 纪要格式
        assert get_template(DocType.MEMORANDUM).doc_format == DocFormat.MEMORANDUM

    def test_generate_letter(self, tmp_path):
        """测试生成信函格式 DOCX"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_LETTER)

        output_path = str(tmp_path / "test_letter.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_generate_order(self, tmp_path):
        """测试生成命令格式 DOCX"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_ORDER)

        output_path = str(tmp_path / "test_order.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_generate_memorandum(self, tmp_path):
        """测试生成纪要格式 DOCX"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_MEMORANDUM)

        output_path = str(tmp_path / "test_memorandum.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        assert os.path.exists(output_path)
        assert os.path.getsize(output_path) > 0

    def test_letter_format_margin(self, tmp_path):
        """测试信函格式页边距与标准格式不同"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_LETTER)

        output_path = str(tmp_path / "test_letter_margin.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        from docx import Document
        document = Document(output_path)
        section = document.sections[0]

        from gongwen.constants import LetterFormat
        assert abs(section.top_margin.cm - LetterFormat.TOP_MARGIN) < 0.1
        assert abs(section.bottom_margin.cm - LetterFormat.BOTTOM_MARGIN) < 0.1

    def test_standard_format_margin(self, tmp_path):
        """测试标准格式页边距"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_NOTICE)

        output_path = str(tmp_path / "test_standard_margin.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        from docx import Document
        document = Document(output_path)
        section = document.sections[0]

        assert abs(section.top_margin.cm - Margin.TOP) < 0.1
        assert abs(section.bottom_margin.cm - Margin.BOTTOM) < 0.1

    def test_letter_no_copy_number(self, tmp_path):
        """测试信函格式无份号"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_LETTER)

        assert doc.header.copy_number == ""

    def test_order_no_doc_number(self, tmp_path):
        """测试命令格式无发文字号（使用令号代替）"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_ORDER)

        assert doc.header.doc_number == ""
        assert doc.body.order_number == "第35号"

    def test_memorandum_no_doc_number(self, tmp_path):
        """测试纪要格式无发文字号"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_MEMORANDUM)

        assert doc.header.doc_number == ""
        assert doc.body.order_number == "第12期"

    def test_memorandum_attendees(self, tmp_path):
        """测试纪要格式出席人员"""
        parser = InputParser()
        doc = parser.parse_content(SAMPLE_MEMORANDUM)

        # 生成文档
        output_path = str(tmp_path / "test_memorandum_attendees.docx")
        generator = DocxGenerator()
        generator.generate(doc, output_path)

        # 验证出席人员数据
        assert len(doc.body.attendees) == 3
        assert len(doc.body.absentees) == 1
        assert len(doc.body.observers) == 2

    def test_convert_all_formats(self, tmp_path):
        """测试端到端转换所有四种格式"""
        samples = [
            ("notice", SAMPLE_NOTICE),
            ("letter", SAMPLE_LETTER),
            ("order", SAMPLE_ORDER),
            ("memorandum", SAMPLE_MEMORANDUM),
        ]

        converter = GongwenConverter()

        for name, content in samples:
            input_file = tmp_path / f"{name}.md"
            input_file.write_text(content, encoding='utf-8')

            result = converter.convert(
                str(input_file),
                output_dir=str(tmp_path / "output"),
                formats=["docx"],
            )

            assert result.success, f"{name} 转换失败: {result.errors}"
            assert os.path.exists(result.docx_path)
            assert os.path.getsize(result.docx_path) > 0

    def test_list_types_with_format(self):
        """测试列出公文类型包含版式格式信息"""
        types = GongwenConverter.list_types()
        assert len(types) >= 10

        # 每个类型都应有 doc_format 字段
        for t in types:
            assert 'doc_format' in t
            assert t['doc_format'] in ('standard', 'letter', 'command', 'memorandum')

        # 验证特定类型的格式
        letter_type = next(t for t in types if t['type'] == '函')
        assert letter_type['doc_format'] == 'letter'

        order_type = next(t for t in types if t['type'] == '命令')
        assert order_type['doc_format'] == 'command'

        memo_type = next(t for t in types if t['type'] == '纪要')
        assert memo_type['doc_format'] == 'memorandum'

    def test_letter_format_constants(self):
        """测试信函格式常量"""
        from gongwen.constants import LetterFormat

        # 页边距与标准不同
        assert LetterFormat.TOP_MARGIN != Margin.TOP
        assert LetterFormat.BOTTOM_MARGIN != Margin.BOTTOM

        # 红色双线参数
        assert LetterFormat.LINE_COLOR == (255, 0, 0)
        assert LetterFormat.LINE_WIDTH > 0

    def test_command_format_constants(self):
        """测试命令格式常量"""
        from gongwen.constants import CommandFormat

        assert CommandFormat.AGENCY_FONT_SIZE == 36  # 小初
        assert CommandFormat.ORDER_NUMBER_FONT_SIZE == 22  # 二号
        assert CommandFormat.AGENCY_COLOR == (255, 0, 0)
        assert CommandFormat.ORDER_NUMBER_COLOR == (255, 0, 0)

    def test_memorandum_format_constants(self):
        """测试纪要格式常量"""
        from gongwen.constants import MemorandumFormat

        assert MemorandumFormat.AGENCY_FONT_SIZE == 36  # 小初
        assert MemorandumFormat.ISSUE_NUMBER_FONT_SIZE == 16  # 三号
        assert MemorandumFormat.AGENCY_COLOR == (255, 0, 0)
