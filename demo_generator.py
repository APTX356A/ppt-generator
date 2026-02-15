from pptx import Presentation
from pptx.util import Inches, Pt

# ==================== 内容数据库（模拟不同主题的内容）====================
CONTENT_DATABASE = {
    
    "AI": {
        "title": "Artificial Intelligence Overview",
        "subtitle": "The Future of Technology",
        "sections": [
            {
                "title": "What is AI?",
                "points": [
                    "Machine learning and deep learning",
                    "Natural language processing",
                    "Computer vision",
                    "Robotics and automation"
                ]
            },
            {
                "title": "AI Applications",
                "points": [
                    "Healthcare: Disease diagnosis",
                    "Finance: Fraud detection",
                    "Transportation: Autonomous vehicles",
                    "Education: Personalized learning"
                ]
            },
            {
                "title": "Future Trends",
                "points": [
                    "AGI (Artificial General Intelligence)",
                    "AI Ethics and Regulations",
                    "Human-AI Collaboration",
                    "Quantum AI"
                ]
            }
        ],
        "conclusion": "AI is transforming every aspect of our lives"
    },
    
    "Python": {
        "title": "Python Programming",
        "subtitle": "From Beginner to Advanced",
        "sections": [
            {
                "title": "Why Python?",
                "points": [
                    "Easy to learn and read",
                    "Versatile and powerful",
                    "Large community support",
                    "Rich library ecosystem"
                ]
            },
            {
                "title": "Key Features",
                "points": [
                    "Dynamic typing",
                    "Object-oriented programming",
                    "Functional programming support",
                    "Extensive standard library"
                ]
            },
            {
                "title": "Popular Use Cases",
                "points": [
                    "Web development (Django, Flask)",
                    "Data science (Pandas, NumPy)",
                    "Machine learning (TensorFlow, PyTorch)",
                    "Automation and scripting"
                ]
            }
        ],
        "conclusion": "Python is the go-to language for modern development"
    },
    
    "Graduation": {
        "title": "Multimodal PPT Generation with LLM",
        "subtitle": "Graduation Project Proposal",
        "sections": [
            {
                "title": "Research Background",
                "points": [
                    "Manual PPT creation is time-consuming",
                    "Large language models enable automation",
                    "Multimodal content enhances presentation",
                    "Agent-based systems improve flexibility"
                ]
            },
            {
                "title": "System Architecture",
                "points": [
                    "Requirement understanding module",
                    "Content generation with GPT-4",
                    "Multimodal fusion (CLIP + SD)",
                    "Layout design with Agent workflow"
                ]
            },
            {
                "title": "Expected Outcomes",
                "points": [
                    "Automatic PPT generation from topics",
                    "High-quality text and image content",
                    "Professional layout and design",
                    "User-friendly interface"
                ]
            }
        ],
        "conclusion": "This project will revolutionize PPT creation"
    },
    "DeepLearning": {     # ← 添加新主题
        "title": "Deep Learning Fundamentals",
        "subtitle": "Neural Networks and Beyond",
        "sections": [
            {
                "title": "What is Deep Learning?",
                "points": [
                    "Neural networks with multiple layers",
                    "Learning hierarchical representations",
                    "Automatic feature extraction",
                    "End-to-end learning approach"
                ]
            },
            {
                "title": "Core Architectures",
                "points": [
                    "CNN: Convolutional Neural Networks",
                    "RNN: Recurrent Neural Networks",
                    "Transformer: Attention mechanism",
                    "GAN: Generative Adversarial Networks"
                ]
            },
            {
                "title": "Applications",
                "points": [
                    "Image recognition and classification",
                    "Natural language understanding",
                    "Speech recognition",
                    "Autonomous driving"
                ]
            }
        ],
        "conclusion": "Deep learning is revolutionizing artificial intelligence"
    }
    
    
}

# ==================== PPT生成函数 ====================
def generate_presentation(topic):
    """
    根据主题生成PPT
    
    参数:
        topic (str): 主题关键词，如 "AI", "Python", "Graduation"
    
    返回:
        str: 生成的PPT文件名
    """
    # 检查主题是否存在
    if topic not in CONTENT_DATABASE:
        print(f"Error: Topic '{topic}' not found!")
        print(f"Available topics: {', '.join(CONTENT_DATABASE.keys())}")
        return None
    
    # 获取主题内容
    content = CONTENT_DATABASE[topic]
    
    # 创建演示文稿
    prs = Presentation()
    
    # ========== 第1页：封面 ==========
    slide1 = prs.slides.add_slide(prs.slide_layouts[0])
    title1 = slide1.shapes.title
    subtitle1 = slide1.placeholders[1]
    
    title1.text = content["title"]
    subtitle1.text = content["subtitle"]
    
    # ========== 第2页：目录 ==========
    slide2 = prs.slides.add_slide(prs.slide_layouts[1])
    title2 = slide2.shapes.title
    content2 = slide2.placeholders[1]
    
    title2.text = "Outline"
    text_frame2 = content2.text_frame
    text_frame2.clear()  # 清空默认内容
    
    # 添加目录项
    for i, section in enumerate(content["sections"], 1):
        if i == 1:
            text_frame2.text = f"{i}. {section['title']}"
        else:
            p = text_frame2.add_paragraph()
            p.text = f"{i}. {section['title']}"
            p.level = 0
    
    # ========== 内容页：根据sections生成 ==========
    for section in content["sections"]:
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        title = slide.shapes.title
        body = slide.placeholders[1]
        
        title.text = section["title"]
        text_frame = body.text_frame
        text_frame.clear()
        
        # 添加要点
        for i, point in enumerate(section["points"]):
            if i == 0:
                text_frame.text = point
            else:
                p = text_frame.add_paragraph()
                p.text = point
                p.level = 0
    
    # ========== 最后一页：总结 ==========
    slide_last = prs.slides.add_slide(prs.slide_layouts[1])
    title_last = slide_last.shapes.title
    content_last = slide_last.placeholders[1]
    
    title_last.text = "Conclusion"
    text_frame_last = content_last.text_frame
    text_frame_last.text = content["conclusion"]
    
    # ========== 保存文件 ==========
    filename = f"{topic.lower()}_presentation.pptx"
    prs.save(filename)
    
    # 统计信息
    total_slides = len(prs.slides)
    print(f"Success! PPT generated")
    print(f"Topic: {topic}")
    print(f"File: {filename}")
    print(f"Total slides: {total_slides}")
    
    return filename

# ==================== 主程序 ====================
if __name__ == "__main__":
    print("=== PPT Generator Demo ===")
    print("Available topics:", ", ".join(CONTENT_DATABASE.keys()))
    print()
    
    # 生成三个示例PPT
    generate_presentation("AI")
    print()
    generate_presentation("Python")
    print()
    generate_presentation("Graduation")
    print()
    

    generate_presentation("DeepLearning")
    print()
    
    print("All presentations generated successfully!")