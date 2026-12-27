"""Pure-white (#FFFFFF) body composition builders — Part B (Slides 6–10).
Covers derivation-ladder, center-callout, literature-matrix, validation-stack, and roadmap-swimlane.
"""
from pathlib import Path
import calibration_ppt_helpers as h
from calibration_slides_a import NOTICE, add_blank_slide, fit_pic, open_heading
from compositions_py import compose_body

OMML_XC = (
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub>'
    '<m:r><m:t>(y, t) = c t − </m:t></m:r>'
    '<m:f><m:num><m:sSup><m:e><m:r><m:t>y</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:num>'
    '<m:den><m:r><m:t>ℓ</m:t></m:r></m:den></m:f>'
)
OMML_P = (
    '<m:r><m:t>p(x, y, t) = P exp</m:t></m:r>'
    '<m:d><m:dPr><m:begChr m:val="["/><m:endChr m:val="]"/></m:dPr><m:e><m:r><m:t>−</m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>x − </m:t></m:r>'
    '<m:sSub><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sub><m:r><m:t>c</m:t></m:r></m:sub></m:sSub></m:num>'
    '<m:den><m:r><m:t>a</m:t></m:r></m:den></m:f></m:e></m:d></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup>'
    '<m:r><m:t> − </m:t></m:r>'
    '<m:sSup><m:e><m:d><m:e><m:f><m:num><m:r><m:t>y</m:t></m:r></m:num><m:den><m:r><m:t>b</m:t></m:r></m:den></m:f></m:e></m:d></m:e>'
    '<m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup></m:e></m:d>'
)
OMML_F = (
    '<m:r><m:t>F(t) = </m:t></m:r>'
    '<m:sSup><m:e><m:r><m:t>10</m:t></m:r></m:e><m:sup><m:r><m:t>−6</m:t></m:r></m:sup></m:sSup>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>−180</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>180</m:t></m:r></m:sup><m:e>'
    '<m:nary><m:naryPr><m:chr m:val="∫"/></m:naryPr><m:sub><m:r><m:t>0</m:t></m:r></m:sub>'
    '<m:sup><m:r><m:t>600</m:t></m:r></m:sup><m:e><m:r><m:t>p(x, y, t) dx dy</m:t></m:r></m:e></m:nary></m:e></m:nary>'
)


def build_derivation_ladder_slide(prs, page_num, fig_geom):
    """Allocate each rung from its equation, measured copy and associated evidence."""
    from page_planner import flow, paragraphs, table_heights, ensure_fit
    from compositions_py import split_cols
    from PIL import Image

    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '从峰线位置到整板合力'
    hdr = h.resolve_header('heu-reference', chapter_label='研究方法', page_title=title)
    body = h.draw_header(slide, hdr, '研究方法', title, notice=NOTICE, page_num=page_num)
    rungs = [
        ('定位峰线', OMML_XC, 'x_c(y,t) = ct − y²/ℓ', 23,
         '峰线沿 x 方向以 c = 30 mm/ms 推进。\nℓ = 200 mm，侧缘比中心滞后 162 mm。'),
        ('求压力场', OMML_P, 'p(x,y,t) = P exp[−((x−x_c)/a)²−(y/b)²]', 20,
         '代入第 1 步的峰线位置。沿 y = 0，压力在距峰线 a 处降至 P/e。'),
        ('面积求积', OMML_F, 'F(t) = 10⁻⁶ ∫[−180,180] ∫[0,600] p(x,y,t) dx dy', 21,
         '在板内积分。单位换算为 1 kPa × 1 mm² = 10⁻⁶ kN。'),
    ]
    geometry = [('图示时刻','方案 A 的白虚线表示峰线。7 ms 时顶点在 210 mm 处，距测点 M 还有 90 mm。'),
                ('测点响应','再过 3 ms，顶点扫过 M(300, 0) mm，此时测点压力达到 P。')]
    params = [
        ['参数与单位','方案 A','方案 B','两方案的可比条件'],
        ['峰值 P (kPa)','100','50','B 的中心峰值减半'],
        ['纵向半宽 a (mm)','50','100','B 的半宽加倍，P·a 不变'],
        ['横向半宽 b (mm)','120','120','沿峰线的横向衰减相同']]
    weights = [1.65,.78,.78,2.85]
    domain = [('积分域','x 从 0 到 600 mm，y 从 −180 到 180 mm。用 1 mm 等距网格的 601 × 361 个节点作二维复合梯形求积。'),
              ('适用范围','刚性板固定，忽略弹性耦合与空化。板外压力不计入合力，因此纵向展宽在靠近板边时未必能补偿峰值损失。')]
    number, gap = 44, 16
    free = body[2]-number-2*gap
    # The first equation is short. Lend its spare width to the figure and probe reading.
    eq_widths = [370,558,558]
    rw = [free-w for w in eq_widths]
    with Image.open(fig_geom) as im:
        aspect = im.width / im.height
    picture_width = 372
    geo_text = rw[0]-picture_width-12
    table_size = table_heights({'rows':params,'widths':weights},rw[1])
    heights = [max(picture_width/aspect, paragraphs(geometry,geo_text,13)[1]),
               sum(table_size)+17, paragraphs(domain,rw[2],13)[1]]
    link_h = [flow(row[-1],w,13)[2] for row,w in zip(rungs,eq_widths)]
    needs = [max(rh,eqh+link+33)+14 for rh,eqh,link in zip(heights,[80,84,80],link_h)]
    ensure_fit(sum(needs)+16,body[3],'方程、几何和参数表')
    z = compose_body('derivation-ladder',body,options=dict(
        bottom=False,stepWeights=needs,rowGap=8,colGap=gap,
        rungWeights=[number,eq_widths[1],rw[1]]))['zones']
    for i, (label,math,fallback,pt,link) in enumerate(rungs):
        row = z[f'rung{i+1}']['row']
        x,y,w,ht = row
        step,eq,note = split_cols(row,[number,eq_widths[i],rw[i]],gap)
        h.add_rule(slide,x,y,x+w,y,.8,'#A3BCD6',name=f'阶梯线/{i+1}')
        h.text(slide,[x,y+8,number,34],f'{i+1:02}',18,True,h.BLUE,font='Bahnschrift')
        ex,_,ew,_ = eq
        h.text(slide,[ex,y+9,ew,29],label,15,True,h.BLUE)
        h.add_omml_box(slide,[ex,y+38,ew,ht-link_h[i]-44],math,
                       fallback_text=fallback,pt=pt,name=f'原生公式/{i+1}')
        h.text(slide,[ex,y+ht-link_h[i]-4,ew,link_h[i]],link,13,name=f'推导衔接/{i+1}')
        nx,_,nw,_ = note
        area = [nx,y+9,nw,ht-13]
        if i == 0:
            fit_pic(slide,fig_geom,[nx,y+6,picture_width,ht-9],name='图/推导几何与测点')
            h.explain(slide,[nx+picture_width+12,y+8,geo_text,ht-12],geometry)
        elif i == 1:
            h.add_table(slide,area,weights,params,style='clean',font='微软雅黑',
                        head_pt=12.5,pt=13,row_heights=table_size,
                        align_cols=['left','center','center','left'],
                        highlight_cells={(1,2),(2,2)},name='参数表/双算例')
        else:
            h.explain(slide,area,domain)
    h.add_notes(slide,['建议用时：45 秒。按峰线、压力、合力递进。t = 0 时峰顶位于左缘，图示 t = 7 ms。侧缘滞后量为 180²/200 mm。'],
                ['原生 OMML 方程逐项对应 calibration_assets.pressure_field 和 normal_force_mesh。以 A 为比较基准。排版示例，非科研结果。'])
    return slide


def build_center_callout_slide(prs, page_num, fig_center):
    """Route each leader from a measured explanation to the corresponding numbered mark."""
    from page_planner import flow, ensure_fit
    from PIL import Image

    slide = add_blank_slide(prs)
    h.set_slide_bg(slide,'#FFFFFF')
    title = '压力峰线与板面测点'
    hdr = h.resolve_header('heu-reference',chapter_label='模型与测点',page_title=title)
    x,y,w,ht = h.draw_header(slide,hdr,'模型与测点',title,notice=NOTICE,page_num=page_num)
    cond = '方案 A　｜　平板 600 × 360 mm　｜　原点在左缘中点，沿 x 正向移动　｜　图示时刻 7 ms　｜　白色虚框对应 P02 的放大区域'
    h.text(slide,[x,y,w,30],cond,13,highlights=[('方案 A',h.BLUE,True)])
    body = [x,y+37,w,ht-37]
    modules = [
        ('leftTop','①',h.BLUE,'前缘与截断区域',
         '白框纵向从 0 到 180 mm，横向从 −55 到 55 mm。\n在更早的 2 ms，峰顶距左缘仅 60 mm。B 的宽带更多地落在板外，合力比 A 低 13.19%。',62,38),
        ('leftBot','②',h.BLUE,'峰线的后掠量',
         '白色虚线满足 x = 30t − y²/200，其中 t 用 ms，坐标用 mm。\n图中顶点在 x = 210 mm。当 y = −135 mm 时，峰线位于约 119 mm 处，比顶点滞后约 91 mm。',102,-135),
        ('rightTop','③','#A24108','板心测点 M',
         '黑点 M 的坐标为 (300, 0) mm。此刻峰顶距 M 还有 90 mm。\n以 30 mm/ms 继续推进，峰顶在 10 ms 通过 M。此处压力达到 100 kPa，读数只代表这个测点。',342,28),
        ('rightBot','④','#007A88','横向衰减与板边',
         '横向半宽 b 均为 120 mm。沿峰线移至板边（y = ±180 mm），幅值降至中心的 10.5%。\n该比值为 exp[−(180/120)²]，仅描述横向幅值衰减。',492,-148)]
    with Image.open(fig_center) as img:
        fw = min(body[3]*img.width/img.height,w-2*294-36)
    side = (w-fw-36)/2
    need = [flow(m[4],side,14)[2]+47 for m in modules]
    for pair in [need[:2],need[2:]]:
        ensure_fit(sum(pair)+18,body[3],'定位说明与引线')
    z = compose_body('center-callout',body,options=dict(bottom=False,centerShare=fw/(w-36),
                     leftWeights=need[:2],rightWeights=need[2:],gap=18))['zones']
    pic = fit_pic(slide,fig_center,z['center'],name='中心图/平板系统与锚点')
    ix,iy,iw,ih = [v/h.EMU_PER_PX for v in (pic.left,pic.top,pic.width,pic.height)]
    # Same axes bounds as render_system_center. End at the near edge of each numbered disc.
    for key,badge,color,label,desc,dx,dy in modules:
        mx,my,mw,mh = z[key]
        tx = ix+(.14+.82*dx/600)*iw
        ty = iy+(.10+.65*(180-dy)/360)*ih
        text_h = flow(desc,mw,14)[2]
        top = my+(mh-text_h-44)*.5
        h.text(slide,[mx,top,mw,30],badge+'  '+label,15,True,color)
        h.text(slide,[mx,top+44,mw,text_h],desc,14,name='说明/'+badge)
        sy = top+35
        left = key.startswith('left')
        edge = mx+mw if left else mx
        elbow = edge+(9 if left else -9)
        h.add_rule(slide,mx,sy,mx+mw,sy,.65,'#B7CADB',name='说明细线/'+badge)
        h.add_rule(slide,edge,sy,elbow,sy,1,color,name='引线横1/'+badge)
        h.add_rule(slide,elbow,sy,elbow,ty,1,color,name='引线竖/'+badge)
        h.add_rule(slide,elbow,ty,tx,ty,1,color,name='引线横2/'+badge)
    h.add_notes(slide,['建议用时：45 秒。图中为 A 的 7 ms 快照，2 ms 与 10 ms 的读数来自 P02 对照表。面积 216000 mm²，采样 0 至 24 ms，间隔 2 ms。'],
                ['图和编号来自 render_system_center。A/B 保持 P·a = 5000 kPa·mm、b = 120 mm、ℓ = 200 mm。合力用 1 mm 梯形积分。排版示例，非科研结果。'])
    return slide


def build_literature_matrix_slide(prs, page_num):
    """Keep each open question in the same native row as its comparison evidence."""
    from page_planner import paragraphs, flow, ensure_fit

    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '冲击载荷建模路线对照'
    hdr = h.resolve_header('heu-reference',chapter_label='研究综述',page_title=title)
    body = h.draw_header(slide,hdr,'研究综述',title,notice=NOTICE+'（文献分类为结构示意）',page_num=page_num)
    question = '同一工况下，测点峰值接近，能否说明整板合力也接近？'
    hint = '同一测点的压力还需结合受压范围和积分步长来解读。下表列出四类方法要核查的证据，未引用具体研究。'
    rows = [
        ['建模路线','控制框架','适用对象','测点峰值','合力与计算代价','对应的证据缺口'],
        ['势流 / Wagner','匹配速度势，近似求解射流根部。','小斜升角楔体或平板入水初期。','标明测点与射流根部的相对位置。','可从解析压力作低维积分，需明确受压范围。','发生破碎或掺气后，原有的受压范围假设还能否成立？'],
        ['VOF / Level-Set','有限体积离散，追踪气液界面。','船体剖面入水及波浪砰击。','检查近壁网格和界面过渡厚度对峰值的影响。','沿壁面积分。加密时记录时间步与计算量。','网格和时间步同时加密，能否区分各自的误差贡献？'],
        ['弱可压 SPH\n与 δ-SPH','粒子核近似与密度扩散项。','自由面翻卷、喷溅与大变形冲击。','对照不同粒子间距下的尖峰和高频波动。','对壁面载荷求和。同一时段比较粒子数及耗时。','改变近壁核修正后，局部峰值与整板合力是否同时收敛？'],
        ['分区耦合\n与闭式基准','用解析场校核局部求解和求积。','给定峰高、带宽及板域。','用解析剖面分别核对峰值和半宽。','对同一板域改变求积步长，再在板边对照宽带和窄带的积分差异。','空化或板面弹性响应能否得到独立试验的验证？']]
    weights = [165,169,164,211,236,287]
    sizes = [max(flow(v,body[2]*cw/sum(weights)-10,14,i==0 or j==0)[2]
                 for j,(v,cw) in enumerate(zip(row,weights)))+6 for i,row in enumerate(rows)]
    gap = [('单点的局限','峰值给出一个位置的读数。压力带展宽或移出板边时，受压面积随之改变，必须回到相同板域比较合力。')]
    entry = [('本例的检验','先对照 P04 的压差场和 P05 的线载荷，再用 P09 的残差表检查积分步长。这里没有求解器或试验数据。')]
    qh = flow(question,body[2],16,True)[2]+flow(hint,body[2],13)[2]+14
    low = max(paragraphs(p,(body[2]-24)/2,13)[1] for p in (gap,entry))+16
    mh = body[3]-qh-low-24
    ensure_fit(sum(sizes),mh,'文献路线与同排缺口')
    z = compose_body('literature-matrix',body,options={'rowWeights':[qh,mh,low]})['zones']
    x,y,w,ht = z['question']
    h.text(slide,[x,y,w,32],question,16,True,h.BLUE)
    h.text(slide,[x,y+35,w,ht-35],hint,13)
    h.add_table(slide,z['matrix'],weights,rows,style='grid',font='微软雅黑',
                pt=14,head_pt=14,align_cols=['left']*6,
                highlight_cells={(r,0) for r in range(1,5)}|{(0,3),(0,4),(0,5)},
                row_heights=sizes,name='表/文献证据矩阵')
    h.explain(slide,z['gap'],gap)
    h.explain(slide,z['entry'],entry)
    h.add_notes(slide,['建议用时：45 秒。先横读每个方法的观测量与证据缺口，再纵向核对能否同工况比较。'],
                ['沿用原校准稿四类路线，文献分类为结构示意。正式稿逐行标注真实文献、页码及工况，不能据此宣称某方法更优。排版示例，非科研结果。'])
    return slide


def build_validation_stack_slide(prs, page_num, ds):
    """Slide 9 — 验证纵向对齐 (validation-stack): Top benchmark vs coarse curves + middle shared-axis residual + bottom norms."""
    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '求积步长与合力残差'
    hdr = h.resolve_header('heu-reference', chapter_label='验证与误差', page_title=title, tone='light')
    body = h.draw_header(slide, hdr, '验证与误差', title, title_kind='rubric', notice=NOTICE, page_num=page_num)
    z = compose_body('validation-stack',body,options=dict(upperShare=.64,stackShare=.605,refShare=.49))['zones']

    s_ref = [
        {'name': '基准 (h = 1 mm)', 'x': ds['t'], 'y': ds['F_A'], 'color': '#004EA2', 'width': 2.3, 'msize': 4},
        {'name': '粗步长 (h = 120 mm)', 'x': ds['t'], 'y': ds['F_h120'], 'color': '#B84C08', 'dash': 'dash', 'msize': 4},
        {'name': '中步长 (h = 60 mm)', 'x': ds['t'], 'y': ds['F_h60'], 'color': '#008B9C', 'dash': 'dot', 'msize': 4},
    ]
    def chart_area(box, n, title):
        x,y,w,height = h.heading(slide,box,n,title,ruled=False)
        return [x,y,w,height]

    upper = chart_area(z['refChart'],1,'整板合力   F (kN)       步长 1 mm（蓝）· 120 mm（橙）· 60 mm（青）')
    lower = chart_area(z['resChart'],2,'逐时残差   ΔF (kN) = 当前合力 − 参考合力      灰虚线为零残差')
    h.add_xy_chart(slide, upper, s_ref,
                   {'min': 0, 'max': 24, 'step': 4, 'label': ''},
                   {'min': 0, 'max': 2.4, 'step': 0.6, 'fmt': '0.0', 'grid': True, 'label': ''},
                   plot=(.095,.06,.868,.72),legend=False,axis_pt=11.5, name='图表/基准对照')

    s_res = [
        {'name': 'ΔF (h = 120 mm)', 'x': ds['t'], 'y': ds['res_h120'], 'color': '#B84C08', 'msize': 4},
        {'name': 'ΔF (h = 60 mm)', 'x': ds['t'], 'y': ds['res_h60'], 'color': '#008B9C', 'dash': 'dash', 'msize': 4},
        {'name': '零残差基线', 'x': ds['t'], 'y': [0.0] * len(ds['t']), 'color': '#64748B', 'dash': 'dot', 'marker': False, 'width': 1.2},
    ]
    h.add_xy_chart(slide, lower, s_res,
                   {'min': 0, 'max': 24, 'step': 4, 'label': '时间 t (ms)'},
                   {'min': -0.8, 'max': 0.8, 'step': 0.4, 'fmt': '0.0', 'grid': True, 'label': ''},
                   plot=(.095,.06,.868,.57),legend=False,axis_pt=11.5, name='图表/残差时序')

    k = max(range(len(ds['t'])), key=lambda i: abs(ds['res_h120'][i]))
    q120, _, q30, *_ = ds['quad_rows']
    diag = [
        ('统计口径','以 1 mm 求积为参照。最大残差取各时刻差值的绝对值上限。相对 L₂ 误差为残差向量的二范数除以参考向量的二范数。'),
        ('极值定位',f"120 mm 组在 {ds['t'][k]} ms 的残差为 −{abs(ds['res_h120'][k]):.4f} kN，绝对值最大。8、12、16 ms 的残差均约为 +0.27 kN。"),
        ('步长影响',f"粗网格间距超过 2a，峰线与节点的相对位置随时间变化。加密到 30 mm 后，最大残差降至 {q30['linf']:.4f} kN，减少 {100*(1-q30['linf']/q120['linf']):.1f}%。"),
        ('适用范围','这里只检验给定解析场的求积误差，不能推断流体求解器的网格收敛性。')]
    h.explain(slide,h.heading(slide,z['diag'],3,'残差的读法与限制'),diag)
    sx,sy,sw,sh = h.heading(slide,z['statsTable'],4,'各步长下的合力与残差统计     方案 A · a = 50 mm · P = 100 kPa',ruled=False)
    verdicts = ['最大偏差出现在前缘阶段','相对 L₂ 误差仍高于 2%','本例首次低于 0.6%','继续加密后残差减小','比较基准，不代表无误差']
    t_rows = [['步长 (mm)','h / a','节点数','峰值合力 (kN)','最大绝对残差 (kN)','相对 L₂ 误差','与相邻步长的比较']]
    for qr, vd in zip(ds['quad_rows'], verdicts):
        t_rows.append([f"{qr['h']}", f"{qr['h']/50.0:.2f}", qr['nodes'], f"{qr['fmax']:.4f}",
                       f"{qr['linf']:.4f}", f"{qr['rel_l2']:.2f}%", vd])
    h.add_table(slide,[sx,sy,sw,sh],[1,.8,1.1,1.4,1.8,1.25,2.65],t_rows,
                style='three',font='微软雅黑',pt=12.5,head_pt=12.5,row_heights=[1]*6,
                align_cols=['center']*6+['left'],highlight_cells={(3,0),(3,5),(3,6)},name='表/求积收敛统计')
    h.add_notes(slide, ['建议用时：45 秒。构图：验证纵向对齐（左上部基准对照与中部残差曲线严格共用时间横轴 → 右侧追查欠采样振荡来源 → 下部通栏统计范数与适用范围表）。'],
                ['数据由 calibration_assets.py 对解析场按不同步长实算复现，排版示例，非科研结果。'])
    return slide


def build_roadmap_swimlane_slide(prs, page_num):
    """Measure the task text and reserve transfer labels only where work changes lanes."""
    from page_planner import flow, ensure_fit

    slide = add_blank_slide(prs)
    h.set_slide_bg(slide, '#FFFFFF')
    title = '基准计算与制稿核验'
    hdr = h.resolve_header('heu-reference',chapter_label='技术路线',page_title=title)
    body = h.draw_header(slide,hdr,'技术路线',title,notice=NOTICE,page_num=page_num)
    lanes = [
        (h.BLUE, [
            ('解析模型','区分局部峰值与整板合力'),
            ('A1  定义压力场','给定板域和峰线，令两方案的 P·a 均为 5000 kPa·mm。'),
            ('A2  求交点','由两方案压力相等求出距峰线 48.1 mm 的两条分界线。'),
            ('A3  比较板边','以 10 ms 为对照，检查 2 和 18 ms 时板边截断的影响。'),
            ('A4  分开读数','以 A 为基准，分别计算测点压差与整板合力相对差。'),
            ('解析基准','用解析式核对零压差位置，复查从 kPa 到 kN 的换算。')]),
        ('#006F7D', [
            ('数值求积','估计空间步长对合力的影响'),
            ('B1  建立参考值','在同一板域以 1 mm 步长作二维梯形求积，保留各时刻合力。'),
            ('B2  逐时作差','对比 120 至 1 mm 五档步长，计算最大绝对残差和相对 L₂ 误差。'),
            ('B3  整理曲线','导出测点压力、线载荷及整板合力。单独标注合成误差棒。'),
            ('B4  核对步长','以 a = 50 mm 为尺度，核查 h/a 与相对误差的关系。'),
            ('求积核验表','对 h ≤ 30 mm 的样本，核查相对 L₂ 误差是否小于 0.6%。')]),
        ('#954514', [
            ('制稿核验','换版后复核原始证据'),
            ('C1  保留原版','沿用原生首尾，限定封面替换字段。'),
            ('C2  组织正文','按证据选用九类构图，统一白底和短页眉。'),
            ('C3  同源对照','核对矩阵页与时序页的点列、误差棒和表格。'),
            ('C4  实渲回查','用 PowerPoint 复核标注、字形及备注。'),
            ('白底构图库','比对原版首尾，确认替换区外无差异，来源可追溯。')])]
    transfers = {(0,2):'↓  同一压力场', (0,3):'↓  相同板域与时刻',
                 (1,3):'↓  曲线和误差棒', (1,4):'↓  残差与统计表'}
    headers = ['任务目标','01　输入与基准','02　计算与组织','03　逐项对照','04　核查范围','交付物与判据']
    opts = dict(bottom=False, columnWeights=[143,207,214,222,209,212],rowGap=12,colGap=15,
                rowWeights=[41,body[3]-53],lanes=len(lanes),stages=len(headers)-2)
    trial = compose_body('roadmap-swimlane',body,options=opts)['zones']
    widths = [b[2]-(10 if j==0 else 6) for j,b in enumerate(trial['headCols'])]
    pt = 14
    heights = []
    for i,(_,cells) in enumerate(lanes):
        ht = max(flow(label,w,pt,True)[2]+flow(detail,w,pt)[2]+8
                 for w,(label,detail) in zip(widths,cells))
        heights.append(ht+22+(32 if i < len(lanes)-1 else 0))
    ensure_fit(sum(heights)+24,trial['lanes'][-1]['row'][1]+trial['lanes'][-1]['row'][3]
               -trial['lanes'][0]['row'][1],'节点正文与交接标注')
    z = compose_body('roadmap-swimlane',body,options=dict(opts,laneWeights=heights))['zones']
    for box,label in zip(z['headCols'],headers):
        h.text(slide,box,label,15,True,h.BLUE)
    for i, (zone,(col,cells)) in enumerate(zip(z['lanes'],lanes)):
        x,y,w,ht = zone['row']
        h.add_rule(slide,x,y-5,x+w,y-5,1.0,'#A6BED3',name='任务分隔')
        h.add_rule(slide,x,y+11,x,y+ht-14,2.2,col,name='泳道色标')
        boxes = [zone['label'],*zone['stages'],zone['deliverable']]
        for j,(box,(label,detail)) in enumerate(zip(boxes,cells)):
            bx,by,bw,bh = box
            tx = bx+(9 if j==0 else 0)
            avail = bw-(10 if j==0 else 6)
            if j==len(cells)-1:
                h.add_rule(slide,bx-10,y+7,bx-10,y+ht-12,.7,'#B5C7D7',name='交付分隔')
            hh = flow(label,avail,pt,True)[2]
            h.text(slide,[tx,y+12,avail,hh],label,pt,True,col,name=f'节点/{i}_{j}')
            h.text(slide,[tx,y+20+hh,avail,ht-hh-22-(30 if i<2 else 0)],detail,
                   pt,valign='top',name=f'任务/{i}_{j}')
            if (i,j) in transfers:
                h.text(slide,[bx,y+ht-40,bw,26],transfers[i,j],12,True,h.BLUE,name=f'跨线依赖/{i}_{j}')
    h.add_notes(slide,['建议用时：45 秒。按行从左向右读四阶段。向下箭头表示复用的输入，参考值由 1 mm 网格求积得到。最后一列列出拟检查的项目。'],
                ['依据本校准稿的建模、求积和制稿任务。0.6% 沿用原计划，仅作本算例已采样步长的检查值，不代表通用收敛标准。排版示例，非科研结果。'])
    return slide
