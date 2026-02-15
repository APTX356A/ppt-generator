"""
主程序
PPT生成器的入口文件
"""

from content_generator import ContentGenerator
from ppt_builder import PPTBuilder

def generate_presentation(topic):
    """
    生成PPT的主函数
    
    参数:
        topic: 主题关键词
    
    返回:
        str: 生成的PPT文件路径
    """
    print(f"Generating presentation for topic: {topic}")
    
    # 1. 生成内容
    generator = ContentGenerator()
    try:
        content = generator.generate(topic)
    except ValueError as e:
        print(f"Error: {e}")
        return None
    
    # 2. 构建PPT
    builder = PPTBuilder()
    filename = f"{topic.lower()}_presentation.pptx"
    output_path = builder.build(content, filename)
    
    # 3. 输出信息
    slide_count = builder.get_slide_count()
    print(f"Success! PPT generated")
    print(f"File: {output_path}")
    print(f"Total slides: {slide_count}")
    print()
    
    return output_path

def main():
    """主函数"""
    print("=" * 50)
    print("PPT Generator - Modular Version")
    print("=" * 50)
    print()
    
    # 显示可用主题
    generator = ContentGenerator()
    topics = generator.get_available_topics()
    print(f"Available topics: {', '.join(topics)}")
    print()
    
    # 生成所有主题的PPT
    for topic in topics:
        generate_presentation(topic)
    
    print("=" * 50)
    print("All presentations generated successfully!")
    print("Check the 'output' folder for results.")
    print("=" * 50)

if __name__ == "__main__":
    main()




## 运行新架构

### 保存所有文件后运行

###**点击 `main.py` 文件，然后点击右上角 ▶️ 运行**



