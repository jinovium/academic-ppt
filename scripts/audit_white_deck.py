"""Audit body slides (Slides 2..N-1) in a PPTX for strict pure-white (#FFFFFF) compliance.
Checks showMasterSp='0', slide background, non-rule shapes, table cells, and native chart fills.
"""
import posixpath
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

EMU_PER_PX = 9525


def audit_white_pptx(pptx_path: str):
    errors = []
    with ZipFile(pptx_path) as z:
        pres = ET.fromstring(z.read('ppt/presentation.xml'))
        rels = ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
        rmap = {r.get('Id'): posixpath.normpath(posixpath.join('ppt', r.get('Target'))).lstrip('/')
                for r in rels if r.get('Type', '').endswith('/slide')}
        sld_ids = list(pres.find('{*}sldIdLst'))
        for idx, el in enumerate(sld_ids, 1):
            if idx in (1, len(sld_ids)):
                continue  # Native school cover & closing bookends are preserved untouched
            rid = next(v for k, v in el.attrib.items() if k.endswith('}id'))
            sp_path = rmap[rid]
            sld = ET.fromstring(z.read(sp_path))
            if sld.get('showMasterSp') != '0':
                errors.append(f'Slide {idx}: showMasterSp != 0 (master background shapes could bleed through)')
            bg_clr = sld.find('.//{*}bg//{*}solidFill/{*}srgbClr')
            if bg_clr is None or bg_clr.get('val', '').upper() != 'FFFFFF':
                errors.append(f'Slide {idx}: slide background is not #FFFFFF')
            if sld.find('.//{*}bg//{*}gradFill') is not None or sld.find('.//{*}bg//{*}pattFill') is not None:
                errors.append(f'Slide {idx}: gradient/pattern background forbidden')

            # Check non-header, non-rule shapes (> 20 px in both width & height)
            for sp in sld.findall('.//{*}spTree/{*}sp'):
                cnv = sp.find('.//{*}cNvPr')
                nm = cnv.get('name', '') if cnv is not None else ''
                ext = sp.find('.//{*}spPr/{*}xfrm/{*}ext')
                w_px = int(ext.get('cx', '0')) / EMU_PER_PX if ext is not None else 0
                h_px = int(ext.get('cy', '0')) / EMU_PER_PX if ext is not None else 0
                if nm == '页眉/几何标识' or min(w_px, h_px) <= 6.5:
                    continue
                sp_pr = sp.find('{*}spPr')
                if sp_pr is None:
                    continue
                if sp_pr.find('{*}gradFill') is not None:
                    errors.append(f'Slide {idx} shape "{nm}": gradient fill forbidden')
                sf = sp_pr.find('{*}solidFill/{*}srgbClr')
                if sf is not None and sf.get('val', '').upper() != 'FFFFFF':
                    errors.append(f'Slide {idx} shape "{nm}" ({w_px:.0f}x{h_px:.0f}px): non-white fill #{sf.get("val")}')

            # Check all table cells
            for tc_i, tc in enumerate(sld.findall('.//{*}tbl//{*}tc'), 1):
                sf = tc.find('.//{*}tcPr/{*}solidFill/{*}srgbClr')
                if sf is not None and sf.get('val', '').upper() != 'FFFFFF':
                    errors.append(f'Slide {idx} table cell {tc_i}: non-white fill #{sf.get("val")}')

            # Check linked native charts
            s_rels_p = posixpath.join('ppt/slides/_rels', posixpath.basename(sp_path) + '.rels')
            if s_rels_p in z.namelist():
                for r in ET.fromstring(z.read(s_rels_p)):
                    if r.get('Type', '').endswith('/chart'):
                        cp = posixpath.normpath(posixpath.join('ppt/slides', r.get('Target'))).lstrip('/')
                        ch_xml = ET.fromstring(z.read(cp))
                        for tag in ('chartSpace', 'plotArea'):
                            node = ch_xml if tag == 'chartSpace' else ch_xml.find('.//{*}plotArea')
                            sf = node.find('{*}spPr/{*}solidFill/{*}srgbClr') if node is not None else None
                            if sf is None or sf.get('val', '').upper() != 'FFFFFF':
                                errors.append(f'Slide {idx} chart {cp} {tag}: fill is not #FFFFFF')
    if errors:
        raise SystemExit('WHITE_AUDIT_FAILED:\n' + '\n'.join(errors))
    print(f'WHITE_AUDIT_OK: {len(sld_ids) - 2} body slides verified pure #FFFFFF (master hidden, shapes/tables/charts clean).')


if __name__ == '__main__':
    audit_white_pptx(sys.argv[1])
