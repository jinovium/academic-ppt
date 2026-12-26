"""Read-only smoke checks for the installed skill and its bundled examples."""
import argparse
import posixpath
import re
import subprocess
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile

ROOT = Path(__file__).resolve().parents[1]
# File name, page count, last main slide, available minutes, evidence pages.
EXAMPLES = [
    ('开题答辩示例.pptx', 7, 7, 4, [3, 4, 5, 6, 7]),
    ('液面峰值的采样误差.pptx', 6, 5, 3, [2, 3, 4, 5, 6]),
    ('会议短讲示例.pptx', 4, 4, 2, [2, 3, 4]),
]


def check(ok, message):
    if not ok:
        raise ValueError(message)


def check_docs():
    entry = (ROOT / 'SKILL.md').read_text('utf-8-sig')
    fields = entry.split('---', 2)
    check(len(fields) == 3 and not fields[0].strip(), '技能头缺失')
    check(re.search(r'(?m)^name: academic-ppt\s*$', fields[1]), '技能名称有误')
    check(re.search(r'(?m)^description: \S', fields[1]), '技能描述缺失')
    ui = (ROOT / 'agents/openai.yaml').read_text('utf-8-sig')
    check('$academic-ppt' in ui, '启动提示词未指定技能')
    for page in [ROOT / 'SKILL.md', ROOT / 'README.md', *(ROOT / 'references').glob('*.md')]:
        body = page.read_text('utf-8-sig')
        for link in re.findall(r'\]\((<[^>]+>|[^)]+)\)', body):
            target, _, anchor = link.strip('<>').partition('#')
            if target.startswith(('https://', 'http://')):
                continue
            item = (page.parent / target).resolve() if target else page
            check(ROOT in item.parents and item.is_file(), f'{page.name} 本地链接失效 {link}')
            if anchor and item.suffix == '.md':
                headings = re.findall(r'^#{1,6} (.+)$',item.read_text('utf-8-sig'),re.M)
                check(anchor in [h.lower().replace(' ', '-') for h in headings],
                      f'{page.name} 章节链接失效 {link}')
    for name in ['defense-layout.mjs', 'example-decks.mjs', 'preview.ps1', 'rehearse.py']:
        check((ROOT / 'scripts' / name).is_file(), f'缺少 {name}')
    for img in [*(f'0{n}' for n in range(1, 6)), 'preview']:
        with (ROOT / 'references/gallery' / (img + '.png')).open('rb') as file:
            check(file.read(8) == b'\x89PNG\r\n\x1a\n', f'图片格式异常 {img}')
    print('技能入口、脚本、本地链接及参考图检查通过')


def check_pptx(file, expected, cover_only=False):
    with ZipFile(file) as z:
        check(z.testzip() is None, f'{file.name} 压缩包有损坏')
        doc = ET.fromstring(z.read('ppt/presentation.xml'))
        order = doc.find('{*}sldIdLst')
        check(order is not None and len(order) == expected, f'{file.name} 页数异常')
        size = doc.find('{*}sldSz')
        check(size is not None and int(size.get('cx'))*9 == int(size.get('cy'))*16,
              f'{file.name} 画幅异常')
        rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        mapping = {r.get('Id'):posixpath.normpath(posixpath.join('ppt',r.get('Target'))).lstrip('/')
                   for r in rels if r.get('Type','').endswith('/slide')}
        charts = 0
        for i, element in enumerate(order,1):
            rid = next((v for k,v in element.attrib.items() if k.endswith('}id')), None)
            slide = ET.fromstring(z.read(mapping[rid]))
            if i == 1:
                check(slide.find('.//{*}pic') is not None, f'{file.name} 校标图片缺失')
                check(slide.find('.//{*}sp/{*}txBody') is not None, f'{file.name} 封面无可编辑文字')
            else:
                check(slide.find('.//{*}t') is not None, f'{file.name} 第 {i} 页缺少可编辑文字')
            charts += len(slide.findall('.//{*}chart'))
        if not cover_only:
            workbooks = [n for n in z.namelist() if n.startswith('ppt/embeddings/') and n.endswith('.xlsx')]
            check(charts > 0 and len(workbooks) == charts, f'{file.name} 原生图表或内嵌数据缺失')
    print(f'{file.name}  {expected} 页，{charts} 个原生图表')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    check_docs()
    check_pptx(ROOT / 'assets/heu-cover.pptx', 1, True)
    for name, pages, end, minutes, evidence in EXAMPLES:
        file = ROOT / 'assets' / name
        check_pptx(file, pages)
        cmd = [sys.executable, '-X', 'utf8', str(ROOT / 'scripts/rehearse.py'), str(file),
               '--main-end', str(end), '--minutes', str(minutes), '--evidence', *map(str, evidence)]
        result = subprocess.run(cmd, encoding='utf-8', capture_output=True)
        check(result.returncode == 0, result.stdout + result.stderr)
    print('示例用时和来源段检查通过。视觉和科研内容另行核对。')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError) as error:
        sys.exit(f'检查失败  {error}')
