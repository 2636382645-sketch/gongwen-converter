"""
公文转换器命令行界面

使用方法:
    # 基本用法：转换文件，同时输出 .docx 和 .pdf
    gongwen convert input.md

    # 指定输出目录
    gongwen convert input.md -o ./output

    # 只输出 DOCX
    gongwen convert input.md -f docx

    # 查看支持的公文类型
    gongwen types

    # 查看隐私保护说明
    gongwen privacy
"""

import os
import sys
import click

from . import __version__
from .converter import GongwenConverter, ConversionResult


@click.group(invoke_without_command=True)
@click.version_option(__version__, prog_name="公文转换器")
@click.pass_context
def main(ctx):
    """
    公文转换器 —— 一键将文档转换为符合 GB/T 9704-2012 标准的公文格式

    全程本地处理，零网络请求，绝对隐私。
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.argument('input_file', type=click.Path(exists=True))
@click.option(
    '-o', '--output-dir',
    default='.',
    help='输出目录（默认当前目录）'
)
@click.option(
    '-f', '--format',
    'formats',
    multiple=True,
    type=click.Choice(['docx', 'pdf']),
    default=['docx', 'pdf'],
    help='输出格式（可多选，默认 docx 和 pdf）'
)
@click.option(
    '-n', '--name',
    'base_name',
    default=None,
    help='输出文件名（不含扩展名，默认使用输入文件名）'
)
@click.option(
    '--no-privacy-report',
    is_flag=True,
    default=False,
    help='不显示隐私报告'
)
def convert(input_file, output_dir, formats, base_name, no_privacy_report):
    """转换文档为公文格式"""
    converter = GongwenConverter()

    click.echo("=" * 50)
    click.echo("  公文转换器 v" + __version__)
    click.echo("  全程本地处理 · 零网络请求 · 绝对隐私")
    click.echo("=" * 50)
    click.echo()

    formats_list = list(formats) if formats else ['docx', 'pdf']

    result = converter.convert(
        input_path=input_file,
        output_dir=output_dir,
        formats=formats_list,
        base_name=base_name,
        show_privacy_report=not no_privacy_report,
    )

    if result.success:
        click.secho("✓ 转换成功！", fg='green', bold=True)
        if result.docx_path:
            click.echo(f"  DOCX: {result.docx_path}")
        if result.pdf_path:
            click.echo(f"  PDF:  {result.pdf_path}")

        if result.errors:
            click.echo()
            for err in result.errors:
                click.secho(f"  ⚠ {err}", fg='yellow')

        if result.privacy_report:
            click.echo()
            click.echo(result.privacy_report)
    else:
        click.secho("✗ 转换失败！", fg='red', bold=True)
        for err in result.errors:
            click.echo(f"  - {err}")
        sys.exit(1)


@main.command()
def types():
    """查看支持的公文类型"""
    converter = GongwenConverter()
    type_list = converter.list_types()

    click.echo("支持的公文类型（依据《党政机关公文处理工作条例》）：")
    click.echo()
    for t in type_list:
        click.secho(f"  {t['type']}", fg='cyan', bold=True, nl=False)
        click.echo(f"  — {t['description']}")
    click.echo()
    click.echo(f"共 {len(type_list)} 种公文类型。")


@main.command()
def privacy():
    """查看隐私保护说明"""
    click.echo("=" * 60)
    click.echo("         公文转换器 隐私保护说明")
    click.echo("=" * 60)
    click.echo()
    click.echo("本工具承诺以下隐私保护措施：")
    click.echo()
    click.secho("1. 零网络请求", fg='green', bold=True)
    click.echo("   程序启动时自动拦截所有网络访问（socket 层面），")
    click.echo("   确保不会向任何服务器发送数据。")
    click.echo()
    click.secho("2. 全程本地处理", fg='green', bold=True)
    click.echo("   所有文档解析、格式转换、文件生成均在本地完成，")
    click.echo("   文档内容永远不会离开您的设备。")
    click.echo()
    click.secho("3. 无遥测分析", fg='green', bold=True)
    click.echo("   不收集任何使用数据、不发送任何分析信息、")
    click.echo("   不包含任何追踪代码。")
    click.echo()
    click.secho("4. 临时文件自动清理", fg='green', bold=True)
    click.echo("   转换过程中产生的临时文件会在完成后自动删除。")
    click.echo()
    click.secho("5. 可验证的隐私报告", fg='green', bold=True)
    click.echo("   每次转换都会生成隐私报告，记录所有文件操作，")
    click.echo("   您可以使用 --no-privacy-report 关闭报告显示。")
    click.echo()
    click.echo("代码完全开源，欢迎审查：")
    click.echo("  隐私保护模块: gongwen/privacy.py")
    click.echo("  网络拦截逻辑: NetworkBlocker 类")
    click.echo("=" * 60)


@main.command()
def check():
    """检查运行环境"""
    click.echo("环境检查：")
    click.echo()

    # Python 版本
    click.secho(f"  Python: {sys.version.split()[0]}", fg='green')

    # 检查依赖
    deps = [
        ('python-docx', 'docx'),
        ('PyYAML', 'yaml'),
        ('click', 'click'),
    ]
    for name, mod in deps:
        try:
            __import__(mod)
            click.secho(f"  {name}: ✓", fg='green')
        except ImportError:
            click.secho(f"  {name}: ✗ (未安装)", fg='red')

    # 检查 Flask（网页版依赖）
    try:
        import flask
        click.secho(f"  Flask (网页版): ✓", fg='green')
    except ImportError:
        click.secho(f"  Flask (网页版): ✗ (未安装，网页版不可用)", fg='yellow')
        click.echo("    安装命令: pip install flask")

    # 检查 PDF 转换后端
    converter = GongwenConverter()
    backend = converter.pdf_converter.get_backend_name()
    if converter.pdf_converter.is_available():
        click.secho(f"  PDF 转换后端: {backend} ✓", fg='green')
    else:
        click.secho(f"  PDF 转换后端: 未检测到", fg='yellow')
        click.echo("    安装 LibreOffice 即可启用 PDF 输出:")
        click.echo("    https://www.libreoffice.org/download/")

    click.echo()
    click.secho("  网络拦截: ", nl=False)
    from .privacy import NetworkBlocker
    if NetworkBlocker.is_blocked():
        click.secho("已启用 ✓", fg='green')
    else:
        click.secho("待启用（转换时自动激活）", fg='cyan')


@main.command()
@click.option('-h', '--host', default='127.0.0.1', help='监听地址（默认仅本地 127.0.0.1）')
@click.option('-p', '--port', default=5000, type=int, help='监听端口（默认 5000）')
@click.option('--debug', is_flag=True, default=False, help='启用调试模式')
def web(host, port, debug):
    """启动网页版（本地浏览器访问）"""
    try:
        from .webapp import run_web
    except ImportError as e:
        if 'flask' in str(e).lower():
            click.secho("错误: 未安装 Flask，无法启动网页版", fg='red')
            click.echo()
            click.echo("请先安装 Flask:")
            click.secho("  pip install flask", fg='cyan')
            sys.exit(1)
        raise

    click.echo("=" * 50)
    click.echo("  公文转换器 网页版")
    click.echo("  全程本地处理 · 零网络请求 · 绝对隐私")
    click.echo("=" * 50)
    click.echo()
    click.echo(f"  服务地址: http://{host}:{port}")
    click.echo(f"  监听地址: {host}")
    click.echo()
    click.secho("  按 Ctrl+C 停止服务", fg='yellow')
    click.echo()
    click.echo("  🔒 隐私提示:")
    click.echo("     - 服务仅在本地运行，数据永不离开您的设备")
    click.echo("     - 请勿将 host 设置为 0.0.0.0 暴露到公网")
    click.echo()

    try:
        run_web(host=host, port=port, debug=debug)
    except KeyboardInterrupt:
        click.echo()
        click.echo("服务已停止。")


if __name__ == '__main__':
    main()
