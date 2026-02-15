from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN

# 创建演示文稿
prs = Presentation()

# ==================== 第1页：封面页 ====================
slide1 = prs.slides.add_slide(prs.slide_layouts[0])  # 使用标题幻灯片布局
title = slide1.shapes.title
subtitle = slide1.placeholders[1]

title.text = "基于大模型的多模态PPT生成Agent的设计与实现"
subtitle.text = "Learn by Doing\nCreated with python-pptx"

# ==================== 第2页：目录页 ====================
slide2 = prs.slides.add_slide(prs.slide_layouts[1])  # 使用标题和内容布局
title2 = slide2.shapes.title
content2 = slide2.placeholders[1]

title2.text = "Agenda"
text_frame2 = content2.text_frame
text_frame2.text = "1. Introduction"

# 添加更多段落
p2 = text_frame2.add_paragraph()
p2.text = "2. Key Features"
p2.level = 0  # 缩进级别

p3 = text_frame2.add_paragraph()
p3.text = "3. Technology Stack"
p3.level = 0

p4 = text_frame2.add_paragraph()
p4.text = "4. Conclusion"
p4.level = 0

# ==================== 第3页：内容页（带要点）====================
slide3 = prs.slides.add_slide(prs.slide_layouts[1])
title3 = slide3.shapes.title
content3 = slide3.placeholders[1]

title3.text = "Key Features"
text_frame3 = content3.text_frame
text_frame3.text = "Automatic Content Generation"

# 添加子要点
p3_1 = text_frame3.add_paragraph()
p3_1.text = "AI-powered text creation"
p3_1.level = 1  # 二级缩进

p3_2 = text_frame3.add_paragraph()
p3_2.text = "Smart layout selection"
p3_2.level = 1

# 添加第二个主要点
p3_3 = text_frame3.add_paragraph()
p3_3.text = "Multimodal Support"
p3_3.level = 0

p3_4 = text_frame3.add_paragraph()
p3_4.text = "Text and images integration"
p3_4.level = 1

p3_5 = text_frame3.add_paragraph()
p3_5.text = "Dynamic layout adjustment"
p3_5.level = 1

# ==================== 第4页：技术栈 ====================
slide4 = prs.slides.add_slide(prs.slide_layouts[1])
title4 = slide4.shapes.title
content4 = slide4.placeholders[1]

title4.text = "Technology Stack"
text_frame4 = content4.text_frame

# 创建表格样式的内容
text_frame4.text = "Core Technologies:"
p4_1 = text_frame4.add_paragraph()
p4_1.text = "Python 3.13"
p4_1.level = 1

p4_2 = text_frame4.add_paragraph()
p4_2.text = "python-pptx library"
p4_2.level = 1

p4_3 = text_frame4.add_paragraph()
p4_3.text = "GPT-4 API (planned)"
p4_3.level = 1

p4_4 = text_frame4.add_paragraph()
p4_4.text = "CLIP & Stable Diffusion (planned)"
p4_4.level = 1

# ==================== 第5页：总结页 ====================
slide5 = prs.slides.add_slide(prs.slide_layouts[1])
title5 = slide5.shapes.title
content5 = slide5.placeholders[1]

title5.text = "Summary"
text_frame5 = content5.text_frame
text_frame5.text = "We have learned:"

p5_1 = text_frame5.add_paragraph()
p5_1.text = "Creating multiple slides with different layouts"
p5_1.level = 1

p5_2 = text_frame5.add_paragraph()
p5_2.text = "Adding hierarchical bullet points"
p5_2.level = 1

p5_3 = text_frame5.add_paragraph()
p5_3.text = "Structuring a complete presentation"
p5_3.level = 1
# ==================== 第6页：致谢页（新增）====================
slide6 = prs.slides.add_slide(prs.slide_layouts[1])
title6 = slide6.shapes.title
content6 = slide6.placeholders[1]

title6.text = "Acknowledgments"
text_frame6 = content6.text_frame
text_frame6.text = "Special thanks to:"

p6_1 = text_frame6.add_paragraph()
p6_1.text = "My supervisor Professor [Name]"
p6_1.level = 1

p6_2 = text_frame6.add_paragraph()
p6_2.text = "Lab members and classmates"
p6_2.level = 1

p6_3 = text_frame6.add_paragraph()
p6_3.text = "Open source community"
p6_3.level = 1

# ==================== 保存文件 ====================
# ==================== 保存文件 ====================
prs.save('enhanced_demo.pptx')
print("Success! PPT created")
print("File: enhanced_demo.pptx")
print("Total slides: 6")