"""
PPT构建模块 v3.0
Ocean Gradient主题 · 专业视觉设计

页面结构:
  1. 封面页     — 渐变背景 + 大标题 + 副标题 + 装饰线
  2. 目录页     — 编号章节列表
  3. 过渡页x N  — 每章节前的章节标题页（深色背景）
  4. 内容页x N  — 图文混排 or 纯文字
  5. 总结页     — 结语 + 致谢
"""

import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from config import OUTPUT_DIR

# Ocean Gradient 配色
C_DARK    = RGBColor(0x21, 0x29, 0x5C)
C_PRIMARY = RGBColor(0x06, 0x5A, 0x82)
C_SEC     = RGBColor(0x1C, 0x72, 0x93)
C_ACCENT  = RGBColor(0x02, 0xC3, 0x9A)
C_WHITE   = RGBColor(0xFF, 0xFF, 0xFF)
C_LIGHT   = RGBColor(0xF0, 0xF7, 0xFC)
C_TEXT    = RGBColor(0x1A, 0x20, 0x40)
C_BORDER  = RGBColor(0xD0, 0xE8, 0xF2)

SLIDE_W = Inches(13.33)
SLIDE_H = Inches(7.5)


class PPTBuilder:

    def __init__(self):
        os.makedirs(OUTPUT_DIR, exist_ok=True)

    def build(self, content: dict, output_filename: str,
              images: dict = None) -> str:
        prs = Presentation()
        prs.slide_width  = SLIDE_W
        prs.slide_height = SLIDE_H

        sections = content.get("sections", [])
        imgs     = images or {}
        sec_imgs = imgs.get("sections", [])

        self._add_cover(prs, content, imgs.get("cover"))
        self._add_outline(prs, sections)
        for i, section in enumerate(sections):
            img_path = sec_imgs[i] if i < len(sec_imgs) else None
            self._add_transition(prs, section, i + 1, len(sections))
            self._add_content(prs, section, img_path)
        self._add_conclusion(prs, content)

        output_path = os.path.join(OUTPUT_DIR, output_filename)
        prs.save(output_path)
        print(f"[PPTBuilder] 已保存: {output_path}（共{len(prs.slides)}页）")
        return output_path

    # ── 封面页 ──────────────────────────────────────────────
    def _add_cover(self, prs, content, cover_img=None):
        slide = self._blank(prs)
        self._grad(slide, C_DARK, C_PRIMARY)
        self._rect(slide, 0, 0, Inches(0.08), SLIDE_H, C_ACCENT)
        self._circle(slide, SLIDE_W - Inches(2.5), -Inches(0.8), Inches(3.5), C_SEC)
        self._circle(slide, SLIDE_W - Inches(1.5), SLIDE_H - Inches(1.2), Inches(2.2), C_ACCENT)

        if cover_img and os.path.exists(cover_img):
            try:
                slide.shapes.add_picture(cover_img,
                    left=Inches(7.8), top=Inches(1.2),
                    width=Inches(4.8), height=Inches(4.8))
            except Exception:
                pass

        self._label(slide, Inches(0.5), Inches(1.8), "PRESENTATION")
        self._text(slide, content.get("title",""),
                   Inches(0.5), Inches(2.2), Inches(7.0), Inches(2.0),
                   size=36, bold=True, color=C_WHITE)
        self._rect(slide, Inches(0.5), Inches(4.35), Inches(2.0), Inches(0.04), C_ACCENT)
        self._text(slide, content.get("subtitle",""),
                   Inches(0.5), Inches(4.5), Inches(7.0), Inches(1.2),
                   size=16, color=RGBColor(0xCA, 0xDC, 0xFC))

    # ── 目录页 ──────────────────────────────────────────────
    def _add_outline(self, prs, sections):
        slide = self._blank(prs)
        self._solid(slide, C_LIGHT)
        self._rect(slide, 0, 0, SLIDE_W, Inches(1.35), C_PRIMARY)
        self._rect(slide, 0, 0, Inches(0.08), Inches(1.35), C_ACCENT)
        self._text(slide, "目  录", Inches(0.4), Inches(0.28),
                   SLIDE_W - Inches(0.8), Inches(0.8),
                   size=28, bold=True, color=C_WHITE)

        for i, sec in enumerate(sections):
            y = Inches(1.7) + i * Inches(1.35)
            self._rect(slide, Inches(0.5), y, Inches(0.7), Inches(0.7), C_PRIMARY)
            self._text(slide, str(i+1), Inches(0.5), y, Inches(0.7), Inches(0.7),
                       size=22, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
            self._text(slide, sec.get("title",""),
                       Inches(1.4), y + Inches(0.1), Inches(10.0), Inches(0.6),
                       size=18, color=C_TEXT)
            self._rect(slide, Inches(1.4), y + Inches(0.72),
                       Inches(10.5), Inches(0.02), C_BORDER)

    # ── 过渡页 ──────────────────────────────────────────────
    def _add_transition(self, prs, section, idx, total):
        slide = self._blank(prs)
        self._grad(slide, C_PRIMARY, C_SEC)
        self._rect(slide, 0, 0, Inches(0.08), SLIDE_H, C_ACCENT)
        self._circle(slide, SLIDE_W - Inches(3), SLIDE_H - Inches(2.5),
                     Inches(4.5), C_ACCENT)

        self._text(slide, f"0{idx}",
                   Inches(0.6), Inches(1.8), Inches(2.5), Inches(2.5),
                   size=72, bold=True, color=RGBColor(0xA0, 0xC4, 0xD8))
        self._rect(slide, Inches(0.6), Inches(4.0), Inches(1.5), Inches(0.05), C_ACCENT)
        self._text(slide, section.get("title",""),
                   Inches(0.6), Inches(4.2), Inches(8.5), Inches(1.5),
                   size=32, bold=True, color=C_WHITE)
        self._text(slide, f"SECTION  {idx} / {total}",
                   Inches(0.6), Inches(5.9), Inches(4.0), Inches(0.5),
                   size=11, color=RGBColor(0xA0, 0xC4, 0xD8))

    # ── 内容页 ──────────────────────────────────────────────
    def _add_content(self, prs, section, img_path=None):
        slide = self._blank(prs)
        self._solid(slide, C_WHITE)
        self._rect(slide, 0, 0, SLIDE_W, Inches(1.2), C_PRIMARY)
        self._rect(slide, 0, 0, Inches(0.08), Inches(1.2), C_ACCENT)
        self._text(slide, section.get("title",""),
                   Inches(0.4), Inches(0.2), SLIDE_W - Inches(0.8), Inches(0.85),
                   size=24, bold=True, color=C_WHITE)

        has_img = img_path and os.path.exists(img_path)
        content_w = Inches(7.2) if has_img else SLIDE_W - Inches(0.8)

        if has_img:
            try:
                slide.shapes.add_picture(img_path,
                    left=Inches(8.0), top=Inches(1.3),
                    width=Inches(4.6), height=Inches(5.5))
                self._rect(slide, Inches(7.85), Inches(1.3),
                           Inches(0.05), Inches(5.5), C_ACCENT)
            except Exception:
                content_w = SLIDE_W - Inches(0.8)

        points  = section.get("points", [])
        y_start = Inches(1.4)
        row_h   = Inches(0.82)

        for i, point in enumerate(points):
            y = y_start + i * row_h
            if i % 2 == 0:
                self._rect(slide, Inches(0.35), y,
                           content_w - Inches(0.2), row_h - Inches(0.06), C_LIGHT)
            self._circle(slide, Inches(0.45), y + Inches(0.18), Inches(0.42), C_ACCENT)
            self._text(slide, str(i+1),
                       Inches(0.45), y + Inches(0.18), Inches(0.42), Inches(0.42),
                       size=11, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
            self._text(slide, point,
                       Inches(1.0), y + Inches(0.12),
                       content_w - Inches(1.2), row_h - Inches(0.1),
                       size=14, color=C_TEXT)

    # ── 总结页 ──────────────────────────────────────────────
    def _add_conclusion(self, prs, content):
        slide = self._blank(prs)
        self._grad(slide, C_DARK, C_PRIMARY)
        self._rect(slide, 0, 0, Inches(0.08), SLIDE_H, C_ACCENT)
        self._circle(slide, SLIDE_W - Inches(2.8), -Inches(0.6), Inches(3.8), C_SEC)
        self._label(slide, Inches(0.5), Inches(1.5), "CONCLUSION")
        self._text(slide, content.get("conclusion","感谢聆听"),
                   Inches(0.5), Inches(2.2), Inches(8.5), Inches(2.5),
                   size=20, color=C_WHITE)
        self._rect(slide, Inches(0.5), Inches(5.0), Inches(3.0), Inches(0.04), C_ACCENT)
        self._text(slide, "感谢聆听  Thank You",
                   Inches(0.5), Inches(5.2), Inches(6.0), Inches(0.8),
                   size=22, bold=True, color=RGBColor(0xCA, 0xDC, 0xFC))

    # ── 工具方法 ─────────────────────────────────────────────
    def _blank(self, prs):
        return prs.slides.add_slide(prs.slide_layouts[6])

    def _solid(self, slide, color):
        bg = slide.background.fill
        bg.solid()
        bg.fore_color.rgb = color

    def _grad(self, slide, c1, c2):
        self._solid(slide, c1)
        shape = slide.shapes.add_shape(1, 0, 0, SLIDE_W, SLIDE_H)
        shape.fill.gradient()
        shape.fill.gradient_angle = 135
        s = shape.fill.gradient_stops
        s[0].position = 0.0; s[0].color.rgb = c1
        s[1].position = 1.0; s[1].color.rgb = c2
        shape.line.fill.background()

    def _rect(self, slide, left, top, width, height, color):
        s = slide.shapes.add_shape(1, left, top, width, height)
        s.fill.solid(); s.fill.fore_color.rgb = color
        s.line.fill.background()
        return s

    def _circle(self, slide, left, top, size, color):
        s = slide.shapes.add_shape(9, left, top, size, size)
        s.fill.solid(); s.fill.fore_color.rgb = color
        s.line.fill.background()
        return s

    def _text(self, slide, text, left, top, width, height,
              size=14, bold=False, color=None, align=PP_ALIGN.LEFT):
        box = slide.shapes.add_textbox(left, top, width, height)
        tf  = box.text_frame; tf.word_wrap = True
        p   = tf.paragraphs[0]; p.alignment = align
        run = p.add_run()
        run.text = text; run.font.size = Pt(size)
        run.font.bold = bold; run.font.name = "Microsoft YaHei"
        if color: run.font.color.rgb = color
        return box

    def _label(self, slide, left, top, text):
        box = slide.shapes.add_textbox(left, top, Inches(3), Inches(0.4))
        p   = box.text_frame.paragraphs[0]
        run = p.add_run()
        run.text = text; run.font.size = Pt(10)
        run.font.bold = True; run.font.name = "Arial"
        run.font.color.rgb = C_ACCENT
        return box

    def get_slide_count(self):
        return 0