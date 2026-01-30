from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from typing import List, Optional
from utils import get_llm, search_image, generate_image, download_image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import json
import os

# --- Data Models ---

class IntentCheck(BaseModel):
    is_clear: bool = Field(..., description="用户意图是否清晰")
    clarification_needed: Optional[str] = Field(None, description="如果意图不清晰，需要向用户询问的具体问题")

class ResearchPlan(BaseModel):
    sub_tasks: List[str] = Field(..., description="拆分后的子研究任务列表")
    reasoning: str = Field(..., description="任务拆分的逻辑说明")

class ReviewResult(BaseModel):
    is_high_quality: bool = Field(..., description="报告是否达到了高质量标准")
    feedback: Optional[str] = Field(None, description="如果不合格，具体的改进建议")

class Slide(BaseModel):
    title: str = Field(..., description="幻灯片标题")
    content: List[str] = Field(default_factory=list, description="要点列表")
    needs_image: bool = Field(default=False, description="是否需要配图")
    image_prompt: Optional[str] = Field(None, description="如果需要配图，用于生图模型的提示词")
    image_search_query: Optional[str] = Field(None, description="如果需要配图，用于搜索图片的关键词")
    layout_type: str = Field(default="standard", description="建议的布局类型：standard (文字居中), split (左文右图), title_only (大标题)")
    image_path: Optional[str] = Field(None, description="本地图片路径 (由程序自动填充)")

class SlideDeck(BaseModel):
    slides: List[Slide]
    theme_color: str = Field(default="#000000", description="建议的主题颜色(十六进制)")

# --- Agents ---

class IntentClarifier:
    def __init__(self):
        self.llm = get_llm()
        self.parser = PydanticOutputParser(pydantic_object=IntentCheck)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个意图识别专家。你的任务是判断用户的研究需求是否清晰、明确且具体。如果不清晰，请给出需要补充的信息。"),
            ("human", "判断以下需求是否清晰：\n\n{topic}\n\n{format_instructions}")
        ])

    def run(self, topic: str) -> IntentCheck:
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({
            "topic": topic,
            "format_instructions": self.parser.get_format_instructions()
        })

class Orchestrator:
    def __init__(self):
        self.llm = get_llm()
        self.plan_parser = PydanticOutputParser(pydantic_object=ResearchPlan)
        
        self.plan_prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个资深研究总监。你需要根据用户的研究主题，将其拆分为3-5个具体的子任务，分配给不同的研究员。"),
            ("human", "请规划以下主题的研究方案：\n\n{topic}\n\n{format_instructions}")
        ])
        
        self.synthesize_prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个资深主笔。你需要将多个研究员的子任务结果整合为一份完整的、结构化的深度研究报告。使用Markdown格式，包含标题、摘要、核心观点、详细分析和结论。"),
            ("human", "请整合以下研究成果：\n\n{results}")
        ])

    def plan(self, topic: str) -> ResearchPlan:
        chain = self.plan_prompt | self.llm | self.plan_parser
        return chain.invoke({
            "topic": topic,
            "format_instructions": self.plan_parser.get_format_instructions()
        })

    def synthesize(self, results: str) -> str:
        chain = self.synthesize_prompt | self.llm
        response = chain.invoke({"results": results})
        return response.content

class WorkerAgent:
    def __init__(self, task_name: str):
        self.llm = get_llm()
        self.task_name = task_name
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", f"你是一个专业的{task_name}研究员。请针对分配给你的子任务提供详尽、准确的研究内容。"),
            ("human", "请执行以下研究任务：\n\n{sub_task}")
        ])

    def run(self, sub_task: str) -> str:
        print(f"    [Worker] 正在执行子任务: {sub_task[:50]}...")
        chain = self.prompt | self.llm
        response = chain.invoke({"sub_task": sub_task})
        return f"### 子任务研究：{sub_task}\n{response.content}\n"

class ReviewerAgent:
    def __init__(self):
        self.llm = get_llm()
        self.parser = PydanticOutputParser(pydantic_object=ReviewResult)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", "你是一个严苛的报告评审专家。你需要评估研究报告的深度、逻辑性和完整性。只有非常出色的报告才能通过。"),
            ("human", "请评审以下报告并给出反馈：\n\n{report}\n\n{format_instructions}")
        ])

    def run(self, report: str) -> ReviewResult:
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({
            "report": report,
            "format_instructions": self.parser.get_format_instructions()
        })

class VisualDesigner:
    def __init__(self):
        self.llm = get_llm()
        self.parser = PydanticOutputParser(pydantic_object=SlideDeck)
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """你是一个顶级PPT视觉设计师。
            你的任务是将研究报告转化为一份美观的PPT大纲。
            你需要决定：
            1. 每张幻灯片的标题和内容。
            2. 是否需要配图 (needs_image)。
            3. 如果需要配图，提供生图提示词 (image_prompt) 和 搜索关键词 (image_search_query)。
            4. 建议的布局 (layout_type)。
            5. 整体的主题颜色 (theme_color)。
            
            布局类型说明：
            - standard: 传统上下结构。
            - split: 左侧文字，右侧图片。
            - title_only: 只有大标题，适合过渡页。
            """),
            ("human", "根据报告设计视觉方案：\n\n{report}\n\n{format_instructions}")
        ])

    def design(self, report: str) -> SlideDeck:
        print("[*] VisualDesigner: 正在进行视觉排版规划...")
        chain = self.prompt | self.llm | self.parser
        return chain.invoke({
            "report": report,
            "format_instructions": self.parser.get_format_instructions()
        })

class PPTAgent:
    def __init__(self):
        self.designer = VisualDesigner()

    def run(self, report: str) -> Optional[str]:
        # 1. 设计方案
        deck = self.designer.design(report)
        
        # 2. 处理图像
        for slide in deck.slides:
            if slide.needs_image:
                print(f"[*] PPTAgent: 正在为幻灯片 '{slide.title}' 准备图像...")
                img_path = ""
                # 优先尝试生成
                if slide.image_prompt:
                    img_path = generate_image(slide.image_prompt)
                
                # 生成失败则尝试搜索
                if not img_path and slide.image_search_query:
                    img_url = search_image(slide.image_search_query)
                    if img_url:
                        img_path = download_image(img_url)
                
                slide.image_path = img_path
            else:
                slide.image_path = None

        # 3. 生成 PPT
        return self.create_beautiful_pptx(deck)

    def hex_to_rgb(self, hex_color):
        try:
            hex_color = hex_color.lstrip('#')
            if len(hex_color) != 6:
                return RGBColor(0, 0, 0)
            return RGBColor(int(hex_color[0:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16))
        except:
            return RGBColor(0, 0, 0)

    def create_beautiful_pptx(self, deck: SlideDeck, output_file="beautiful_output.pptx"):
        print(f"[*] PPTAgent: 正在生成美化版PPT文件 {output_file}...")
        prs = Presentation()
        
        # 设置幻灯片大小为 16:9
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
        
        theme_rgb = self.hex_to_rgb(deck.theme_color)

        for slide_info in deck.slides:
            slide_layout = prs.slide_layouts[6] # Blank Layout
            slide = prs.slides.add_slide(slide_layout)
            
            # 添加标题
            left = Inches(0.5)
            top = Inches(0.3)
            width = Inches(12.3)
            height = Inches(1)
            title_box = slide.shapes.add_textbox(left, top, width, height)
            tf = title_box.text_frame
            tf.text = slide_info.title
            p = tf.paragraphs[0]
            p.font.bold = True
            p.font.size = Pt(36)
            p.font.color.rgb = theme_rgb
            
            # 添加内容和图片
            if slide_info.layout_type == "split" and slide_info.image_path and os.path.exists(slide_info.image_path):
                # 左文右图
                # 文字
                left_text = Inches(0.5)
                top_text = Inches(1.5)
                width_text = Inches(6)
                height_text = Inches(5.5)
                content_box = slide.shapes.add_textbox(left_text, top_text, width_text, height_text)
                tf_content = content_box.text_frame
                tf_content.word_wrap = True
                for item in slide_info.content:
                    p = tf_content.add_paragraph()
                    p.text = f"• {item}"
                    p.font.size = Pt(18)
                    p.space_after = Pt(8)
                
                # 图片
                try:
                    left_img = Inches(7)
                    top_img = Inches(1.5)
                    width_img = Inches(5.8)
                    slide.shapes.add_picture(slide_info.image_path, left_img, top_img, width=width_img)
                except Exception as e:
                    print(f"    [PPT] 添加图片失败: {e}")
            
            elif slide_info.layout_type == "title_only":
                # 居中大标题
                title_box.left = Inches(0)
                title_box.top = Inches(3)
                title_box.width = Inches(13.333)
                p.alignment = PP_ALIGN.CENTER
                p.font.size = Pt(54)
            
            else:
                # 标准布局
                left_text = Inches(1)
                top_text = Inches(1.5)
                width_text = Inches(11.3)
                height_text = Inches(5.5)
                content_box = slide.shapes.add_textbox(left_text, top_text, width_text, height_text)
                tf_content = content_box.text_frame
                tf_content.word_wrap = True
                for item in slide_info.content:
                    p = tf_content.add_paragraph()
                    p.text = f"• {item}"
                    p.font.size = Pt(20)
                    p.space_after = Pt(10)
                
                # 如果有图但不是 split，放在角落
                if slide_info.image_path and os.path.exists(slide_info.image_path):
                    try:
                        left_img = Inches(9.5)
                        top_img = Inches(4.5)
                        width_img = Inches(3.3)
                        slide.shapes.add_picture(slide_info.image_path, left_img, top_img, width=width_img)
                    except:
                        pass

        prs.save(output_file)
        return output_file
