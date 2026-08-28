"""
网页版后端

基于 Flask 的本地 Web 界面，提供浏览器访问的公文转换功能。
所有处理仍在本地完成，服务仅监听 127.0.0.1，确保隐私安全。
"""

import os
import io
import tempfile
from datetime import datetime
from typing import Optional

from flask import Flask, render_template, request, jsonify, send_file, abort

from .converter import GongwenConverter
from .parser import InputParser
from .templates import list_supported_types


def create_app() -> Flask:
    """
    创建 Flask 应用

    Returns:
        Flask 应用实例
    """
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), 'templates'),
        static_folder=None,
    )

    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024  # 10MB

    converter = GongwenConverter()
    parser = InputParser()

    # 临时文件存储目录
    temp_dir = tempfile.mkdtemp(prefix='gongwen_web_')

    @app.route('/')
    def index():
        """首页"""
        return render_template('index.html')

    @app.route('/api/types')
    def api_types():
        """获取支持的公文类型列表"""
        types = list_supported_types()
        return jsonify({
            'success': True,
            'types': types,
        })

    @app.route('/api/preview', methods=['POST'])
    def api_preview():
        """
        预览公文结构（不生成文件）

        接收表单数据，解析后返回结构化信息，
        用于前端实时预览。
        """
        try:
            data = request.get_json() or {}
            content = _build_markdown_content(data)
            doc = parser.parse_content(content)

            result = {
                'success': True,
                'doc_type': doc.doc_type.value,
                'doc_format': _get_doc_format(doc.doc_type),
                'title': doc.body.title,
                'has_header': bool(doc.header.issuing_agency),
                'has_doc_number': bool(doc.header.doc_number),
                'has_signer': bool(doc.header.signer),
                'has_recipient': bool(doc.body.recipient),
                'has_attachments': len(doc.body.attachments) > 0,
                'has_version_record': bool(
                    doc.version_record.cc or doc.version_record.printing_agency
                ),
                'has_notes': bool(doc.body.notes),
                'has_order_number': bool(doc.body.order_number),
                'has_attendees': bool(doc.body.attendees or doc.body.absentees or doc.body.observers),
            }
            return jsonify(result)
        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    @app.route('/api/convert', methods=['POST'])
    def api_convert():
        """
        转换公文

        接收表单数据，生成 DOCX 和/或 PDF 文件，
        返回下载链接。
        """
        try:
            data = request.get_json() or {}
            content = _build_markdown_content(data)
            formats = data.get('formats', ['docx'])

            # 生成临时文件名
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            base_name = f"gongwen_{timestamp}"

            # 写入临时输入文件
            input_path = os.path.join(temp_dir, f"{base_name}.md")
            with open(input_path, 'w', encoding='utf-8') as f:
                f.write(content)

            # 执行转换
            result = converter.convert(
                input_path=input_path,
                output_dir=temp_dir,
                formats=formats,
                base_name=base_name,
                show_privacy_report=True,
            )

            if not result.success:
                return jsonify({
                    'success': False,
                    'errors': result.errors,
                }), 400

            # 构建下载链接
            downloads = {}
            if result.docx_path:
                filename = os.path.basename(result.docx_path)
                downloads['docx'] = {
                    'filename': filename,
                    'url': f'/api/download/{filename}',
                    'size': os.path.getsize(result.docx_path),
                }
            if result.pdf_path:
                filename = os.path.basename(result.pdf_path)
                downloads['pdf'] = {
                    'filename': filename,
                    'url': f'/api/download/{filename}',
                    'size': os.path.getsize(result.pdf_path),
                }

            return jsonify({
                'success': True,
                'downloads': downloads,
                'privacy_report': result.privacy_report,
            })

        except Exception as e:
            return jsonify({'success': False, 'error': str(e)}), 400

    @app.route('/api/download/<filename>')
    def api_download(filename):
        """下载生成的文件"""
        # 防止路径遍历
        if '..' in filename or '/' in filename or '\\' in filename:
            abort(404)

        file_path = os.path.join(temp_dir, filename)
        if not os.path.exists(file_path):
            abort(404)

        return send_file(
            file_path,
            as_attachment=True,
            download_name=filename,
        )

    @app.route('/api/health')
    def api_health():
        """健康检查"""
        return jsonify({'status': 'ok', 'version': '0.1.0'})

    return app


def _build_markdown_content(data: dict) -> str:
    """
    根据表单数据构建 Markdown + YAML 内容

    Args:
        data: 表单数据字典

    Returns:
        完整的 Markdown 内容字符串
    """
    # 构建 YAML 前置元数据
    yaml_lines = ['---']

    # 公文类型
    if data.get('doc_type'):
        yaml_lines.append(f"type: {data['doc_type']}")

    # 发文字号
    if data.get('doc_number'):
        yaml_lines.append(f"doc_number: {data['doc_number']}")

    # 发文机关
    if data.get('issuing_agency'):
        yaml_lines.append(f"issuing_agency: {data['issuing_agency']}")

    # 签发人
    if data.get('signer'):
        yaml_lines.append(f"signer: {data['signer']}")

    # 主送机关
    if data.get('recipient'):
        yaml_lines.append(f"recipient: {data['recipient']}")

    # 成文日期
    if data.get('issue_date'):
        yaml_lines.append(f"date: {data['issue_date']}")

    # 份号
    if data.get('copy_number'):
        yaml_lines.append(f"copy_number: \"{data['copy_number']}\"")

    # 密级
    if data.get('classification'):
        yaml_lines.append(f"classification: {data['classification']}")

    # 保密期限
    if data.get('confidentiality_period'):
        yaml_lines.append(f"confidentiality_period: \"{data['confidentiality_period']}\"")

    # 紧急程度
    if data.get('urgency'):
        yaml_lines.append(f"urgency: {data['urgency']}")

    # 抄送
    if data.get('cc'):
        cc_list = [c.strip() for c in data['cc'].split('\n') if c.strip()]
        if cc_list:
            yaml_lines.append('cc:')
            for c in cc_list:
                yaml_lines.append(f"  - {c}")

    # 印发机关
    if data.get('printing_agency'):
        yaml_lines.append(f"printing_agency: {data['printing_agency']}")

    # 印发日期
    if data.get('printing_date'):
        yaml_lines.append(f"printing_date: {data['printing_date']}")

    # 附注
    if data.get('notes'):
        yaml_lines.append(f"notes: {data['notes']}")

    # 令号/期号
    if data.get('order_number'):
        yaml_lines.append(f"order_number: {data['order_number']}")

    # 出席人员
    if data.get('attendees'):
        att_list = [a.strip() for a in data['attendees'].split('\n') if a.strip()]
        if att_list:
            yaml_lines.append('attendees:')
            for a in att_list:
                yaml_lines.append(f"  - {a}")

    # 请假人员
    if data.get('absentees'):
        abs_list = [a.strip() for a in data['absentees'].split('\n') if a.strip()]
        if abs_list:
            yaml_lines.append('absentees:')
            for a in abs_list:
                yaml_lines.append(f"  - {a}")

    # 列席人员
    if data.get('observers'):
        obs_list = [o.strip() for o in data['observers'].split('\n') if o.strip()]
        if obs_list:
            yaml_lines.append('observers:')
            for o in obs_list:
                yaml_lines.append(f"  - {o}")

    yaml_lines.append('---')

    # 正文
    body = data.get('content', '').strip()

    # 如果正文没有标题，添加一个
    if body and not body.startswith('# '):
        title = data.get('title', '').strip()
        if title:
            body = f"# {title}\n\n{body}"

    return '\n'.join(yaml_lines) + '\n\n' + body + '\n'


def _get_doc_format(doc_type) -> str:
    """获取公文类型对应的版式格式"""
    from .templates import get_template
    try:
        tpl = get_template(doc_type)
        return tpl.doc_format.value
    except Exception:
        return 'standard'


def run_web(host: str = '127.0.0.1', port: int = 5000, debug: bool = False) -> None:
    """
    启动网页版服务

    Args:
        host: 监听地址（默认仅本地）
        port: 监听端口
        debug: 是否启用调试模式
    """
    app = create_app()
    app.run(host=host, port=port, debug=debug)
