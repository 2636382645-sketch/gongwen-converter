"""
公文格式常量定义

依据标准: GB/T 9704-2012《党政机关公文格式》
所有尺寸、字体、字号均严格遵循国家标准。
"""

from enum import Enum


class PaperSize:
    """纸张尺寸（毫米）"""
    A4_WIDTH = 210      # A4 宽度 210mm
    A4_HEIGHT = 297     # A4 高度 297mm


class Margin:
    """页边距（厘米）- 国标规定"""
    TOP = 3.7           # 上边距 3.7cm
    BOTTOM = 3.5        # 下边距 3.5cm
    LEFT = 2.8          # 左边距 2.8cm
    RIGHT = 2.6         # 右边距 2.6cm
    HEADER = 2.0        # 页眉距边界 2.0cm
    FOOTER = 1.75       # 页脚距边界 1.75cm


class FontName:
    """
    公文字体定义
    注意: 方正小标宋简体为商业字体，如系统未安装将回退至宋体。
          仿宋_GB2312 如未安装将回退至仿宋或 FangSong。
    """
    TITLE = "方正小标宋简体"           # 标题字体
    TITLE_FALLBACK = "宋体"            # 标题回退字体
    BODY = "仿宋_GB2312"              # 正文字体
    BODY_FALLBACK = "仿宋"            # 正文回退字体
    HEADING1 = "黑体"                 # 一级标题字体
    HEADING2 = "楷体_GB2312"          # 二级标题字体
    HEADING2_FALLBACK = "楷体"        # 二级标题回退字体
    HEADING3 = "仿宋_GB2312"          # 三级标题字体（不加粗）
    HEADING4 = "仿宋_GB2312"          # 四级标题字体
    DOC_NUMBER = "仿宋_GB2312"        # 发文字号字体
    SIGNER_LABEL = "仿宋_GB2312"     # "签发人"三字字体
    SIGNER_NAME = "楷体_GB2312"       # 签发人姓名字体
    SIGNER_NAME_FALLBACK = "楷体"     # 签发人姓名回退字体
    VERSION_RECORD = "仿宋_GB2312"    # 版记字体
    SEAL = "仿宋_GB2312"             # 印章位置字体
    COPY_NUMBER = "黑体"              # 份号字体
    CLASSIFICATION = "黑体"           # 密级字体
    URGENCY = "黑体"                  # 紧急程度字体


class FontSize:
    """
    公文字号定义（磅）
    字号对照: 初号=42, 小初=36, 一号=26, 小一=24, 二号=22,
    小二=18, 三号=16, 小三=15, 四号=14, 小四=12, 五号=10.5
    """
    TITLE = 22          # 二号 - 标题
    BODY = 16           # 三号 - 正文
    HEADING1 = 16        # 三号 - 一级标题
    HEADING2 = 16        # 三号 - 二级标题
    HEADING3 = 16        # 三号 - 三级标题
    DOC_NUMBER = 16      # 三号 - 发文字号
    SIGNER = 16          # 三号 - 签发人
    RECIPIENT = 16       # 三号 - 主送机关
    DATE = 16            # 三号 - 成文日期
    ATTACHMENT = 16      # 三号 - 附件说明
    VERSION_RECORD = 14  # 四号 - 版记
    CLASSIFICATION = 16  # 三号 - 密级（黑体）
    URGENCY = 16         # 三号 - 紧急程度（黑体）
    COPY_NUMBER = 16      # 三号 - 份号（黑体）


class LineSpacing:
    """行间距（磅）"""
    BODY = 28            # 正文行距 28-30磅
    TITLE = 30           # 标题行距
    HEADER = 28          # 版头行距
    VERSION_RECORD = 22  # 版记行距


class DocType(Enum):
    """
    公文类型枚举
    依据《党政机关公文处理工作条例》第八条规定的15种公文类型
    """
    DECISION = "决定"        # 对重要事项作出决策和部署
    ORDER = "命令"           # 公布行政法规和规章、宣布施行重大强制性措施
    NOTICE = "通知"          # 发布、传达要求下级机关执行的事项
    OPINION = "意见"         # 对重要问题提出见解和处理办法
    REPORT = "报告"          # 汇报工作、反映情况、回复询问
    REQUEST = "请示"         # 向上级机关请求指示、批准
    APPROVAL = "批复"        # 答复下级机关请示事项
    ANNOUNCEMENT = "公告"    # 向国内外宣布重要事项
    PROCLAMATION = "通告"    # 在一定范围内公布应当遵守事项
    BULLETIN = "公报"        # 公布重要决定或重大事项
    LETTER = "函"            # 不相隶属机关之间商洽工作、询问和答复
    MEMORANDUM = "纪要"      # 记载会议主要情况和议定事项
    RESOLUTION = "决议"      # 经会议讨论通过的重大决策事项
    INDICTMENT = "指控"      # 指控违法违纪行为
    PROPOSAL = "议案"        # 由法定机关向人民代表大会提请审议事项


class ClassificationLevel:
    """密级"""
    NONE = ""              # 无密级
    CONFIDENTIAL = "秘密"  # 秘密
    SECRET = "机密"        # 机密
    TOP_SECRET = "绝密"    # 绝密


class UrgencyLevel:
    """紧急程度"""
    NONE = ""              # 普通
    URGENT = "急件"        # 急件
    VERY_URGENT = "特急"   # 特急


class TextAlign:
    """对齐方式"""
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    JUSTIFY = "justify"


class RedLineColor:
    """发文字号下方红色分隔线颜色 (RGB)"""
    RED = (255, 0, 0)


class DocFormat(Enum):
    """
    公文版式格式

    GB/T 9704-2012 第10章规定了三种特定格式，
    其余类型使用标准格式（第7章）。
    """
    STANDARD = "standard"      # 标准格式（§7）- 大多数公文
    LETTER = "letter"          # 信函格式（§10.1）- 函
    COMMAND = "command"        # 命令格式（§10.2）- 命令/令
    MEMORANDUM = "memorandum"  # 纪要格式（§10.3）- 纪要


class PageNumber:
    """页码格式"""
    FONT = "宋体"
    SIZE = 14              # 四号
    POSITION = "bottom_center"  # 页脚居中


# 公文版头红色线宽度（磅）
RED_LINE_WIDTH = 2.0  # 红色分隔线粗细

# 公文用纸行数（每页）
LINES_PER_PAGE = 22

# 标题与红色分隔线间距（空行数）
TITLE_SPACE_BEFORE = 2

# 成文日期与印章间距
SEAL_SPACE = 5  # mm


class LetterFormat:
    """
    信函格式专用参数（GB/T 9704-2012 §10.1）

    信函格式特征:
    - 发文机关标志后加"函"字，红色居中
    - 武文线: 首页上方红色双线
    - 文武线: 首页版记下方红色双线
    - 首页不标页码
    - 无份号、密级、紧急程度
    - 页边距与标准格式不同
    """
    # 页边距（厘米）
    TOP_MARGIN = 3.0       # 上边距
    BOTTOM_MARGIN = 2.5    # 下边距
    LEFT_MARGIN = 2.8      # 左边距
    RIGHT_MARGIN = 2.6     # 右边距

    # 武文线/文武线参数
    LINE_COLOR = (255, 0, 0)     # 红色
    LINE_WIDTH = 18              # 线宽 1/8 pt → 约 2.25pt
    LINE_GAP = 4                 # 双线间距（磅）

    # 发文机关标志字号
    AGENCY_FONT_SIZE = 22  # 二号
    AGENCY_COLOR = (255, 0, 0)  # 红色


class CommandFormat:
    """
    命令格式专用参数（GB/T 9704-2012 §10.2）

    命令格式特征:
    - 发文机关标志后加"令"或"命令"，红色大字居中
    - 令号: "第×号"，红色居中，在标志下方
    - 无红色分隔线
    - 无份号、密级、紧急程度
    - 落款: 发文机关署名 + 成文日期
    """
    # 发文机关标志
    AGENCY_FONT_SIZE = 36   # 小初
    AGENCY_COLOR = (255, 0, 0)   # 红色

    # 令号
    ORDER_NUMBER_FONT_SIZE = 22  # 二号
    ORDER_NUMBER_COLOR = (255, 0, 0)  # 红色

    # 标题
    TITLE_FONT_SIZE = 22  # 二号


class MemorandumFormat:
    """
    纪要格式专用参数（GB/T 9704-2012 §10.3）

    纪要格式特征:
    - 发文机关标志后加"纪要"，红色大字居中
    - 期号: "第×期"，仿宋三号居中
    - 无发文字号
    - 无红色分隔线
    - 无份号、密级、紧急程度
    - 出席人员名单
    - 编号: "〔年份〕序号"
    """
    # 发文机关标志
    AGENCY_FONT_SIZE = 36   # 小初
    AGENCY_COLOR = (255, 0, 0)   # 红色

    # 期号
    ISSUE_NUMBER_FONT_SIZE = 16  # 三号
    ISSUE_NUMBER_FONT_NAME = "仿宋_GB2312"
    ISSUE_NUMBER_FONT_FALLBACK = "仿宋"

    # 出席人员
    ATTENDEE_FONT_SIZE = 16  # 三号
    ATTENDEE_FONT_NAME = "仿宋_GB2312"
