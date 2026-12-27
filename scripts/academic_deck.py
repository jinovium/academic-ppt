"""Editable white-background HEU slides built directly from the reviewed page plan."""
import argparse
import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.sax.saxutils import escape

from pptx import Presentation
from pptx.util import Pt
from pptx.enum.chart import XL_DATA_LABEL_POSITION

import calibration_ppt_helpers as h
from calibration_ppt_helpers import text, heading, explain
import template as tpl
from build_calibration_deck import BOOKENDS, move_slide_to_end, update_cover_fields
from calibration_slides_a import add_blank_slide, fit_pic
from compositions_py import compose_body, split_cols, split_rows
from page_planner import (ink_width, ensure_fit, table_heights, phase_spans, paragraphs,
                          chart_height, PHASE_H, step_layout, hero_boxes, detail_boxes, picture_box)
from page_planner import compile_plan, digest, inventory, notes, read_csv

BLUE, INK = '#004EA2', '#142B40'


def figure(slide, root, item, box):
    picture = fit_pic(slide, root/item['file'], picture_box(item,box), name='证据/'+Path(item['file']).name)
    picture._element.nvPicPr.cNvPr.set('descr', item.get('caption', item['file']))


def table(slide, box, obj, pt=13):
    if len(obj['widths']) != len(obj['rows'][0]) or min(obj['widths']) <= 0:
        raise ValueError('表格宽度须为各列正权重')
    sizes = table_heights(obj,box[2],pt,pt-.5)
    ensure_fit(sum(sizes),box[3],'表格行高')
    h.add_table(slide, box, obj['widths'], obj['rows'], style='clean', font='微软雅黑',
                pt=pt, head_pt=pt-.5, row_heights=sizes, highlight_cells=[tuple(v) for v in obj.get('highlight', [])])


def chart(slide, root, box, obj, times=()):
    ensure_fit(chart_height(obj,box[2])-34,box[3],'曲线坐标与图例')
    data = read_csv(root / obj['csv'])
    x = [float(r[obj['x']['key']]) for r in data]
    series = [dict(s, x=x, y=[float(r[s['key']]) for r in data]) for s in obj['series']]
    # Highlight only real samples. Never interpolate an observation from an image.
    base_count = len(series)
    if times and base_count == 1:
        series0 = series[0]
        lookup = dict(zip(x, series0['y']))
        if not all(t in lookup for t in times):
            raise ValueError('标注时刻在曲线中没有同一采样，核对时间或撤去对应点')
        series.append(dict(name='图示时刻', x=times, y=[lookup[t] for t in times],
                           color=series0['color'], marker=True, msize=8))
    ch = h.add_xy_chart(slide, box, series, obj['x'], obj['y'],
                        legend=base_count>1, name='曲线/'+obj['title']).chart
    if len(series) > base_count:
        ch.series[-1].format.line.fill.background()
    if obj.get('labelAt') is not None:
        # An editable data label anchored to the original XY point, not a floating text box.
        moment = obj['labelAt']
        if moment not in x or base_count!=1:
            raise ValueError('标注须绑定实际采样的一条曲线')
        index = x.index(moment)
        point = ch.series[0].points[index].data_label
        point.has_text_frame = True
        point.position = XL_DATA_LABEL_POSITION.RIGHT
        unit = obj['y']['unit']
        value = series[0]['y'][index]
        point.text_frame.text = f"{value:g}\u00a0{unit}"
        for run in point.text_frame.paragraphs[0].runs:
            run.font.size = Pt(12.5)
            run.font.bold = True
            run.font.color.rgb = h.rgb(BLUE)
            run.font.name = '微软雅黑'
    if ch.has_legend:
        ch.legend.font.size = Pt(11.5)
    for ax in [ch.category_axis, ch.value_axis]:
        ax.tick_labels.font.size = Pt(11.5)
        for run in ax.axis_title.text_frame.paragraphs[0].runs:
            run.font.size = Pt(11.5)


def draw_group(s, root, p, z, timeline):
    o, imgs = p['options'], p['images']
    rows, cols = o['gridRows'], o['gridCols']
    area = z['timeline' if timeline else 'matrix']
    x, y, w, ht = heading(s, area, 1, p['figureTitle'])
    if p.get('scale'):
        ht -= 44
        figure(s, root, p['scale'], [x, y+ht+4, w, 40])
    if not timeline:
        x += 68
        w -= 68
        for sub, value in zip(split_cols([x, y, w, 30], [1]*cols, o['gridGap']), p['columns']):
            text(s, sub, value, 13.5, True, INK, 'center')
        y += 30
        ht -= 30
    if p.get('columnNotes'):
        ht -= 32
        labels = split_cols([x,y+ht,w,32], [1]*cols, o['gridGap'])
        for sub, value in zip(labels, p['columnNotes'], strict=True):
            text(s, sub, value, 13, True, BLUE, 'center')
    lines = split_rows([x, y, w, ht], [1]*rows, o['gridGap'])
    for r, line in enumerate(lines):
        if not timeline:
            text(s, [x-68, line[1], 64, line[3]], p['rows'][r], 14, True, INK, 'center')
        for c, cell in enumerate(split_cols(line, [1]*cols, o['gridGap'])):
            im = imgs[r*cols+c]
            if timeline:
                cell[3] -= 26+(PHASE_H if p.get('phases') else 0)
                label = f"{im['time']:g} {p['timeUnit']}"
                text(s, [cell[0],cell[1]+cell[3],cell[2],26], label, 13, True, BLUE, 'center')
            figure(s, root, im, cell)
    if p.get('phases'):
        for first,end,label in phase_spans(p, cols):
            row = lines[first//cols]
            cells = split_cols(row, [1]*cols, o['gridGap'])
            a, b = cells[first%cols],cells[end%cols]
            lo, hi, middle = a[0]+3,b[0]+b[2]-3,row[1]+row[3]-PHASE_H/2
            width = ink_width(label,12.5,True)+8
            start = (lo+hi-width)/2
            text(s, [start,middle-13,width,26], label, 12.5, True, BLUE, 'center')
            for edge,inner in ((lo,start-2),(hi,start+width+2)):
                h.add_rule(s,edge,middle-7,edge,middle,.85,BLUE,name='阶段端点')
                h.add_rule(s,edge,middle,inner,middle,.85,BLUE,name='阶段范围')
    if timeline and p.get('chartNotes'):
        explain(s,z['curveTopNotes'],p['chartNotes'])
        x0 = z['curveTop'][0]+z['curveTop'][2]+8
        h.add_rule(s,x0,z['curveTop'][1]+3,x0,z['analysis'][1]+z['analysis'][3],.7,'#91ACCA',name='定量区分隔线')
    for j, obj in enumerate(p['charts']):
        box = z[('curveTop','curveBot')[j] if timeline else ('chartA','chartB')[j]]
        times = [im['time'] for im in imgs] if timeline and obj.get('markFrames') else []
        chart(s, root, heading(s, box, j+2, obj['title']), obj, times)
    if p.get('table'):
        tb = z['table']
        if p.get('tableHeading'):
            tb = heading(s,tb,2+len(p['charts']),p['table']['title'], ruled=False)
        table(s, tb, p['table'])
    explain(s, z['analysis'], p['analysis'])


def draw_geometry(s, root, p, z):
    imgs, parts = p['images'], p['analysis']
    figure(s, root, imgs[0], z['center'])
    local = parts[:-1] if 'datum' in z else parts
    if local:
        pane = z['leftTop']
        if len(imgs)==1:
            x,y,w,hgt = pane
            used = min(hgt,34+paragraphs(local,w,14)[1]+12*len(local))
            pane = [x,y+(hgt-used)/2,w,used]
        left = heading(s,pane,1,p['figureTitle'])
        explain(s,left,local,14)
    if len(imgs)>1:
        sub = z['leftBot' if local else 'leftTop']
        cap = imgs[1]['caption']
        upper, lower = detail_boxes(imgs[1],heading(s,sub,2,cap))
        figure(s, root, imgs[1], upper)
        if lower:
            text(s, lower, imgs[1]['unknown'], 13)
    if p.get('table'):
        table(s, heading(s, z['rightTop'], 3, p['table']['title'], ruled=False), p['table'])
    if p['charts']:
        obj = p['charts'][0]
        chart(s, root, heading(s, z['rightBot' if p.get('table') else 'rightTop'], 4, obj['title']), obj)
    if 'datum' in z:  # Legacy plans with an explicit datum region.
        explain(s, z['datum'], parts[-1:], 15)


def math_runs(value):
    """Translate x_c or p_{max} into editable subscripts in a linear OMML expression."""
    def run(t):
        return '<m:r><m:t>'+escape(t)+'</m:t></m:r>'
    pieces, pos = [], 0
    for match in re.finditer(r'([^\W\d_])_(?:\{([^{}]+)\}|([a-zA-Z0-9]))', value):
        if pos < match.start():
            pieces.append(run(value[pos:match.start()]))
        pieces.append('<m:sSub><m:e>'+run(match[1])+'</m:e><m:sub>'+
                      run(match[2] or match[3])+'</m:sub></m:sSub>')
        pos = match.end()
    return ''.join(pieces)+run(value[pos:])


def draw_steps(s, root, p, z):
    eqs = p['equations']
    for index, item in enumerate(eqs):
        row = z['rung'+str(index+1)]
        boxes = step_layout(p,index,row)
        text(s, boxes['step'], f'{index+1:02}', 23, True, BLUE, 'center', font='Bahnschrift')
        has_table = index == len(eqs)-1 and p.get('table')
        x,y,w,_ = boxes['title']
        h.add_rule(s,x,y-3,x+w,y-3,1,BLUE)
        text(s, boxes['title'], item['title'], 16, True)
        # The brief contains math text, never executable code or arbitrary XML.
        inner = math_runs(item['math'])
        h.add_omml_box(s, boxes['math'], inner, item['math'], pt=18, name='原生公式/'+item['title'])
        text(s, boxes['meaning'], item['meaning'], 14)
        explain(s, boxes['analysis'], boxes['parts'])
        if index < len(p['images']):
            figure(s, root, p['images'][index], boxes['evidence'])
        elif has_table:
            table(s, boxes['evidence'], p['table'])
        if item.get('note'):
            text(s, boxes['note'], item['note'])
    if 'assumptions' in z and not p.get('analysisSteps'):
        explain(s,z['assumptions'],p['analysis'],14,columns=len(p['analysis'])==2)


def draw_hero(s, root, p, z):
    main,data,box = hero_boxes(p,z,p['options'])
    figure(s, root, p['images'][0], heading(s, main, 1, p['figureTitle']))
    if p['charts']:
        chart(s, root, z['auxChart'], p['charts'][0])
    if p.get('table'):
        table(s, data, p['table'])
    explain(s, box, p['analysis'], 14, columns='summary' in z and box[2]>950 and len(p['analysis'])==2)


def draw_other(s, root, p, z):
    parts = p['analysis']
    if p['kind'] == 'validation-stack':
        for idx, obj in enumerate(p['charts']):
            chart(s, root, heading(s, z[['refChart','resChart'][idx]], idx+1, obj['title']), obj)
        if p.get('table'):
            table(s, z['statsTable'], p['table'])
        explain(s, z['diag'], parts)
    elif p['kind'] == 'paired-comparison':
        for j, pair in enumerate(z['tiers']):
            for k, side in enumerate(('left', 'right')):
                im = p['images'][2*j+k]
                label = im['side']+'　'+im['pair']
                figure(s, root, im, heading(s, pair[side], j+1, label))
        sub = z['summaryTable']
        if p.get('table'):
            data, sub = split_cols(sub, [1,1], 18)
            table(s, data, p['table'])
        explain(s, sub, parts)
    elif p['kind'] == 'literature-matrix':
        pt = p.get('readingPt',13)
        text(s, z['question'], p['question'], 17, True)
        table(s, z['matrix'], p['table'], pt)
        if len(parts) == 1:
            explain(s, [*z['gap'][:2], z['matrix'][2], z['gap'][3]], parts, pt)
        else:
            explain(s, z['gap'], parts[:1],pt)
            explain(s, z['entry'], parts[1:],pt)
    elif p['kind'] == 'roadmap-swimlane':
        pt = p.get('readingPt',14)
        for box, value in zip(z['headCols'], ['任务', *p['stages'], '交付物'], strict=True):
            text(s, box, value, pt+1, True, BLUE, 'center')
        for lane, values in zip(z['lanes'], p['lanes'], strict=True):
            x, y, w, ht = lane['row']
            h.add_rule(s, x, y, x+w, y, .8, '#98AFC7')
            for box, value in zip([lane['label'], *lane['stages'], lane['deliverable']], values, strict=True):
                text(s, box, value, pt, box == lane['label'], INK, 'center')
        explain(s, z['footer'], parts, pt-1)
    else:
        raise ValueError(p['kind'])


def build(plan_path, out):
    plan = json.loads(plan_path.read_text('utf-8-sig'))
    root = plan_path.parent
    prs = Presentation(str(BOOKENDS))
    fields = plan['fields']
    update_cover_fields(prs.slides[0], fields)
    for j, topic in enumerate([fields['15'][0], '致谢与讨论']):
        h.add_notes(prs.slides[j], [f'建议用时：10 秒。{topic}。'], ['assets/heu-bookends.pptx'])
    for p in plan['pages']:
        files = []
        for obj in [*p['images'], p.get('scale', {}), *p['charts'], p.get('table', {})]:
            f = obj.get('file', obj.get('csv'))
            if f:
                if digest(root/f) != obj['sha256']:
                    raise ValueError(f'计划后材料已变动，重新核实后再制稿 {f}')
                files.append(f)
        s = add_blank_slide(prs)
        h.set_slide_bg(s, '#FFFFFF')
        hdr = h.resolve_header(plan['header'], chapter_label=p['chapter'], page_title=p['title'], tone='light')
        notice = '排版示例，非科研结果' if plan.get('demo') else p.get('credit', '')
        x, y, w, ht = h.draw_header(s, hdr, p['chapter'], p['title'], title_kind=p.get('titleKind','rubric'),
                                  notice=notice, page_num=p['number'])
        if p['conditions']:
            ch = p['conditionHeight']
            h.add_rule(s, x+1, y+3, x+1, y+ch-3, 2.4, BLUE)
            text(s, [x+14,y,w-14,ch], p['conditions'], 13.5, highlights=[('共用条件', BLUE, True)])
        kind = p['kind']
        z = compose_body(kind, p['area'], options=p['options'])['zones']
        if kind in ('temporal-linked', 'condition-matrix'):
            draw_group(s, root, p, z, kind == 'temporal-linked')
        else:
            draw = {'hero-figure': draw_hero, 'center-callout': draw_geometry,
                    'derivation-ladder': draw_steps}.get(kind, draw_other)
            draw(s, root, p, z)
        h.add_notes(s, [f"建议用时：{p.get('seconds', 45)} 秒。{p['question']}",
                        p.get('cue', ''), *[b for a,b in p.get('chartNotes',[])], *[b for a, b in p['analysis']], *p['warnings']],
                    [p['source'], *dict.fromkeys(files)])
    move_slide_to_end(prs, 1)
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory() as tmp:
        draft = Path(tmp)/'draft.pptx'
        prs.save(str(draft))
        report = tpl.endpoints(draft, fields, out=out)
    print(out, report['pages'], '页，原生首尾核验', report['matchedBookends'])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cmd = cli.add_subparsers(dest='action', required=True)
    cmd.add_parser('inspect').add_argument('folder', type=Path)
    plan = cmd.add_parser('plan')
    plan.add_argument('brief', type=Path)
    plan.add_argument('--feedback', type=Path)
    plan.add_argument('--output', type=Path, required=True)
    make = cmd.add_parser('build')
    make.add_argument('plan', type=Path)
    make.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    if args.action == 'inspect':
        print(json.dumps(list(inventory(args.folder)), ensure_ascii=False, indent=2))
    elif args.action == 'plan':
        out = args.output
        if out.suffix != '.json' or out.resolve() in {p.resolve() for p in (args.brief,args.feedback) if p}:
            cli.error('请为派生计划指定单独的 .json 文件')
        # Only a new plan checks for updates. Do not switch code during build or inspection.
        import update_skill
        if update_skill.daily():
            # This interpreter has already imported the old layout modules.
            import os
            import subprocess
            import sys
            raise SystemExit(subprocess.call(
                [sys.executable, '-B', '-X', 'utf8', *sys.argv],
                env=dict(os.environ, ACADEMIC_PPT_OFFLINE='1')))
        fixes = json.loads(args.feedback.read_text('utf-8-sig')) if args.feedback else {}
        result = compile_plan(args.brief, out.parent, fixes)
        out.parent.mkdir(exist_ok=True, parents=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        out.with_suffix('.md').write_text(notes(result), encoding='utf-8')
        for p in result['pages']:
            print(p['number'], p['title'], p['name'], *p['warnings'])
    else:
        build(args.plan, args.output)


if __name__ == '__main__':
    main()
