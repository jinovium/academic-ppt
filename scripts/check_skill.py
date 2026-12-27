"""Read-only smoke checks for the installed skill and its bundled examples."""
import argparse
import hashlib
import json
from template import BRAND, PAIR, inspect as inspect_template
from check_deck import inspect as inspect_deck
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
    for name in [
        'academic-layout.mjs', 'visual-design.mjs', 'compositions.mjs', 'compositions_py.py',
        'test_compositions.mjs', 'header-profiles.mjs', 'header_profiles_py.py',
        'test_header_adaptation.mjs', 'render_js_header_regression.py',
        'compare_evidence.py', 'test_compare_evidence.py', 'template.py',
        'check_deck.py', 'audit_white_deck.py', 'defense-layout.mjs', 'example-decks.mjs',
        'build_calibration_deck.py', 'calibration_slides_a.py', 'calibration_slides_b.py',
        'calibration_assets.py', 'calibration_ppt_helpers.py', 'build_gallery_sheets.py',
        'preview.ps1', 'rehearse.py', 'academic_deck.py', 'page_planner.py',
        'test_adaptive_compositions.mjs', 'test_adaptive_output.py', 'test_page_planner.py', 'test_calibration_reflow.py',
        'pressure_materials.py', 'update_skill.py', 'test_skill_update.py', 'test_update_git.py',
    ]:
        check((ROOT / 'scripts' / name).is_file(), f'缺少 {name}')
    for img in [*(f'0{n}' for n in range(1, 6)), 'preview', 'white-compositions', 'same-content-compositions', 'header-comparison', 'calibration-overview', 'adaptive', 'approved-white']:
        with (ROOT / 'references/gallery' / (img + '.png')).open('rb') as file:
            check(file.read(8) == b'\x89PNG\r\n\x1a\n', f'图片格式异常 {img}')
    gallery = ROOT / 'references/gallery'
    for n in range(2, 11):
        page = gallery / 'pages' / f'p{n:03}.png'
        with page.open('rb') as f:
            header = f.read(24)
        check(header.startswith(b'\x89PNG\r\n\x1a\n') and
              header[16:24] == (1920).to_bytes(4, 'big') + (1080).to_bytes(4, 'big'),
              f'构图库单页须使用 1920 × 1080 原尺寸导出图 {page.name}')
    check((gallery / 'white-compositions.png').read_bytes() ==
          (gallery / 'calibration-overview.png').read_bytes(), '两处构图总览不同步')
    print('技能入口、脚本、本地链接及参考图检查通过')


def check_brand():
    files = [(PAIR, BRAND['templateSha256']),
             (ROOT / 'assets' / BRAND['publicRender'], BRAND['publicRenderSha256']),
             (ROOT / 'assets' / BRAND['archivedReference'], BRAND['archivedReferenceSha256']),
             (ROOT / 'assets' / BRAND['logo'], BRAND['logoSha256'])]
    local = ROOT / 'assets' / BRAND['reference']
    if local.is_file():
        files.append((local, BRAND['referenceSha256']))
    print('白底参考图', '本地确认图和公开实页' if local.is_file() else '公开自制实页')
    for path, expected in files:
        check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, f'请核对资产版本 {path.name}')
    hp = json.loads((ROOT / 'assets' / BRAND['headerProfiles']).read_text('utf-8'))
    check({'heu-reference', 'formal-academic'}.issubset(hp.get('profiles', {})), '正式页眉配置缺失')
    report = inspect_template(PAIR)
    check(report['pages'] == 2 and report['canvasEmu'] == BRAND['canvasEmu'], '首尾页或画幅异常')
    cover,closing = [p['objects'] for p in report['endpoints']]
    check(all(any(s['id']==key and s['runs']==value for s in cover)
              for key,value in BRAND['fields'].items()), '封面字段与配置不符')
    for objects in [cover,closing]:
        check(any(s['kind']=='pic' for s in objects), '首尾页校标丢失')
        check(any(BRAND['palette']['primary'][1:] in s['rgb'] for s in objects), '校色不匹配')
        check(any(BRAND['font'] in s['fonts'] for s in objects), '标题字体不匹配')
    check(all(re.fullmatch(r'#[0-9A-Fa-f]{6}',v) for v in BRAND['palette'].values()), '配色值格式异常')
    check(any('请各位老师指正' in s['runs'] for s in closing), '结束页与所选母本不一致')
    _, issues, review = inspect_deck(PAIR, count=2)
    check(not issues and not review, str(issues+review))
    print('参考资产、校色、模板首尾对象和原生字段检查通过')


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
    parser.add_argument('--release', action='store_true', help='另核对发布清单中的全部文件')
    args = parser.parse_args()
    check_docs()
    from update_skill import MANIFEST, metadata, read_json, check_local, Blocked
    try:
        release = metadata(read_json(ROOT/MANIFEST))
        if args.release:
            check_local(ROOT, release, release)
            print('发布清单核验通过', release['version'], len(release['files']), '个文件')
    except Blocked as exc:
        raise ValueError(str(exc)) from exc
    check_brand()
    brief = json.loads((ROOT/'examples/pressure/brief.json').read_text('utf-8'))
    check(all(not {'kind','composition','options'}.intersection(page) for page in brief['pages']),
          '普通示例不应事先指定版式')
    check_pptx(ROOT / 'assets/heu-cover.pptx', 1, True)
    for name, pages, end, minutes, evidence in EXAMPLES:
        file = ROOT / 'assets' / name
        check_pptx(file, pages)
        cmd = [sys.executable, '-X', 'utf8', str(ROOT / 'scripts/rehearse.py'), str(file),
               '--main-end', str(end), '--minutes', str(minutes), '--evidence', *map(str, evidence)]
        result = subprocess.run(cmd, encoding='utf-8', capture_output=True)
        check(result.returncode == 0, result.stdout + result.stderr)
    reg = subprocess.run([sys.executable, '-X', 'utf8', str(ROOT / 'scripts/test_compare_evidence.py')],
                         encoding='utf-8', capture_output=True)
    check(reg.returncode == 0, reg.stdout + reg.stderr)
    # Smoke check Python header resolver on normal short-title & chapter inputs
    from header_profiles_py import resolve_header
    h_ref = resolve_header('heu-reference', chapter_label='结果分析', page_title='峰值减半与半宽加倍下的测点与合力响应')
    check(h_ref['id'] == 'heu-reference' and h_ref['variant'] == 'single' and h_ref['fit']['titleLines'] == 1, '默认页眉单行短题适配异常')
    h_fa = resolve_header('formal-academic', chapter_label='研究方法', page_title='移动压力场控制方程与积分口径')
    check(h_fa['id'] == 'formal-academic' and h_fa['variant'] == 'single' and h_fa['fit']['titleLines'] == 1, '正式左齐页眉单行短题适配异常')
    from compositions_py import COMPOSITION_CATALOG, compose_body
    check(len(COMPOSITION_CATALOG) == 9, '正文空间构图数量异常')
    for ck in COMPOSITION_CATALOG:
        cres = compose_body(ck, h_ref['body'])
        check(cres['kind'] == ck and len(cres['zones']) >= 3, f'构图 {ck} 分区异常')
    print('Python 端示例用时、来源段、页眉接口、九类白底构图与证据比较器检查通过（未自动运行 Node.js 脚本，视觉和科研内容另行核对）。')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, BadZipFile, ET.ParseError) as error:
        sys.exit(f'检查失败  {error}')
