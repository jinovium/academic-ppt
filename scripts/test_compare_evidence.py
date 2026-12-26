"""Regression tests for scripts/compare_evidence.py (errBars semantics & claim titles)."""
import os
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import compare_evidence as ce


def _chart_xml(err_xml=''):
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart"
              xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
              xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <c:chart><c:plotArea><c:barChart><c:ser>
    <c:idx val="0"/><c:order val="0"/>
    <c:tx><c:v>Case A</c:v></c:tx>
    <c:cat><c:strRef><c:strCache><c:pt idx="0"><c:v>t1</c:v></c:pt></c:strCache></c:strRef></c:cat>
    <c:val><c:numRef><c:numCache><c:pt idx="0"><c:v>5</c:v></c:pt></c:numCache></c:numRef></c:val>
    {err_xml}
  </c:ser></c:barChart></c:plotArea></c:chart>
</c:chartSpace>'''


def _slide_xml(title_name='Title', title_text='结果分析', note_text='均值 5 kPa'):
    return f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sld xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"
       xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"
       xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"
       xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart">
  <p:cSld><p:spTree>
    <p:sp><p:nvSpPr><p:cNvPr id="1" name="{title_name}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
      <p:txBody><a:bodyPr/><a:p><a:r><a:t>{title_text}</a:t></a:r></a:p></p:txBody></p:sp>
    <p:sp><p:nvSpPr><p:cNvPr id="2" name="证据/peak"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>
      <p:txBody><a:bodyPr/><a:p><a:r><a:t>{note_text}</a:t></a:r></a:p></p:txBody></p:sp>
    <p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="3" name="Chart"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>
      <a:graphic><a:graphicData><c:chart r:id="rId1"/></a:graphicData></a:graphic></p:graphicFrame>
  </p:spTree></p:cSld>
</p:sld>'''


def _make_pair(chart1, chart2, s1=None, s2=None):
    fd, tmp = tempfile.mkstemp(suffix='.pptx')
    os.close(fd)
    rels = lambda t: f'<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/chart" Target="{t}"/></Relationships>'
    with zipfile.ZipFile(tmp, 'w') as z:
        z.writestr('ppt/presentation.xml', '<p:presentation xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><p:sldIdLst><p:sldId id="256" r:id="rId1"/><p:sldId id="257" r:id="rId2"/></p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/></p:presentation>')
        z.writestr('ppt/_rels/presentation.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide1.xml"/><Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" Target="slides/slide2.xml"/></Relationships>')
        z.writestr('ppt/slides/slide1.xml', s1 or _slide_xml())
        z.writestr('ppt/slides/_rels/slide1.xml.rels', rels('../charts/chart1.xml'))
        z.writestr('ppt/charts/chart1.xml', _chart_xml(chart1))
        z.writestr('ppt/slides/slide2.xml', s2 or _slide_xml())
        z.writestr('ppt/slides/_rels/slide2.xml.rels', rels('../charts/chart2.xml'))
        z.writestr('ppt/charts/chart2.xml', _chart_xml(chart2))
    return tmp


def _expect_diff(path, token):
    try:
        ce.compare(path, [[1, 2]], require_text=True)
    except ValueError as exc:
        assert token in str(exc), f'Expected {token} in {exc}'
        return
    finally:
        os.remove(path)
    raise AssertionError(f'Expected ValueError containing {token}, but compare() passed')


def _expect_pass(path):
    try:
        ce.compare(path, [[1, 2]], require_text=True)
    finally:
        os.remove(path)


def run_all():
    eb = lambda d='y', bt='both', vt='fixedVal', v='1', extra='': (
        f'<c:errBars><c:errDir val="{d}"/><c:errBarType val="{bt}"/>'
        f'<c:errValType val="{vt}"/><c:val val="{v}"/>{extra}</c:errBars>'
    )
    cust = lambda p, m: (
        '<c:errBars><c:errDir val="y"/><c:errBarType val="both"/><c:errValType val="cust"/>'
        f'<c:plus><c:numLit><c:pt idx="0"><c:v>{p}</c:v></c:pt></c:numLit></c:plus>'
        f'<c:minus><c:numLit><c:pt idx="0"><c:v>{m}</c:v></c:pt></c:numLit></c:minus></c:errBars>'
    )
    # 1. Uncertainty differences MUST fail
    _expect_diff(_make_pair(eb(v='1'), eb(v='4')), '图表与工作簿')
    _expect_diff(_make_pair(eb(d='y'), eb(d='x')), '图表与工作簿')
    _expect_diff(_make_pair(eb(bt='both'), eb(bt='plus')), '图表与工作簿')
    _expect_diff(_make_pair(eb(vt='fixedVal', v='1'), eb(vt='stdDev', v='1')), '图表与工作簿')
    _expect_diff(_make_pair(eb(v='1'), ''), '图表与工作簿')
    _expect_diff(_make_pair(cust('0.8', '0.5'), cust('0.8', '1.2')), '图表与工作簿')

    # 2. Pure visual styling changes on error bars MUST pass
    styled_a = eb(v='1', extra='<c:noEndCap val="0"/><c:spPr><a:ln w="12700"><a:solidFill><a:srgbClr val="004EA2"/></a:solidFill></a:ln></c:spPr>')
    styled_b = eb(v='1.0', extra='<c:noEndCap val="1"/><c:spPr><a:ln w="25400"><a:solidFill><a:srgbClr val="778899"/></a:solidFill><a:prstDash val="dash"/></a:ln></c:spPr>')
    _expect_pass(_make_pair(styled_a, styled_b))

    # 3. Claim title change MUST fail; rubric title change MUST pass
    s_claim1 = _slide_xml('结论标题/页题', '10 m/s 入水下峰值较基准下降 13.2%')
    s_claim2 = _slide_xml('结论标题/页题', '峰值明显下降')
    _expect_diff(_make_pair(eb(), eb(), s_claim1, s_claim2), '结论标题')

    s_rubric1 = _slide_xml('Title', '研究背景与意义')
    s_rubric2 = _slide_xml('Title', '研究背景')
    _expect_pass(_make_pair(eb(), eb(), s_rubric1, s_rubric2))
    print('ALL compare_evidence REGRESSION TESTS PASSED')


if __name__ == '__main__':
    run_all()
