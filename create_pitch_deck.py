"""
Hackathon Pitch Deck Generator for Pothole Detection System
Creates a comprehensive PowerPoint presentation aligned with evaluation criteria
"""

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
import os

# Alias for convenience
RgbColor = RGBColor

# Color scheme - Professional dark theme
COLORS = {
    'primary': RgbColor(0, 102, 204),      # Blue
    'secondary': RgbColor(255, 153, 0),     # Orange
    'accent': RgbColor(0, 176, 80),         # Green
    'dark': RgbColor(30, 30, 30),           # Dark background
    'light': RgbColor(245, 245, 245),       # Light text
    'white': RgbColor(255, 255, 255),
    'red': RgbColor(220, 53, 69),
    'yellow': RgbColor(255, 193, 7),
    'severity_minor': RgbColor(255, 193, 7),
    'severity_moderate': RgbColor(255, 153, 0),
    'severity_severe': RgbColor(220, 53, 69),
}

def set_shape_fill(shape, color):
    """Set solid fill color for a shape"""
    shape.fill.solid()
    shape.fill.fore_color.rgb = color

def add_title_slide(prs, title, subtitle):
    """Add a title slide with gradient-like effect"""
    slide_layout = prs.slide_layouts[6]  # Blank layout
    slide = prs.slides.add_slide(slide_layout)

    # Background shape
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Accent bar at top
    accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.15))
    set_shape_fill(accent_bar, COLORS['primary'])
    accent_bar.line.fill.background()

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.5), Inches(12.5), Inches(1.5))
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(48)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']
    p.alignment = PP_ALIGN.CENTER

    # Subtitle
    if subtitle:
        sub_box = slide.shapes.add_textbox(Inches(1), Inches(4.2), Inches(11.5), Inches(1))
        tf = sub_box.text_frame
        p = tf.paragraphs[0]
        p.text = subtitle
        p.font.size = Pt(24)
        p.font.color.rgb = COLORS['secondary']
        p.alignment = PP_ALIGN.CENTER

    return slide

def add_section_slide(prs, title, weight=None):
    """Add a section divider slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['primary'])
    bg.line.fill.background()

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.8), Inches(12.5), Inches(1.5))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']
    p.alignment = PP_ALIGN.CENTER

    # Weight badge
    if weight:
        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.5), Inches(4.5), Inches(2.5), Inches(0.6))
        set_shape_fill(badge, COLORS['secondary'])
        badge.line.fill.background()
        badge.text_frame.paragraphs[0].text = f"{weight} Points"
        badge.text_frame.paragraphs[0].font.size = Pt(18)
        badge.text_frame.paragraphs[0].font.bold = True
        badge.text_frame.paragraphs[0].font.color.rgb = COLORS['dark']
        badge.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER

    return slide

def add_content_slide(prs, title, bullets, sub_bullets=None):
    """Add a content slide with bullet points"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header bar
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.2))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12.5), Inches(0.8))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Content
    content_box = slide.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(12), Inches(5.5))
    tf = content_box.text_frame
    tf.word_wrap = True

    for i, bullet in enumerate(bullets):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()

        p.text = f"  {bullet}"
        p.font.size = Pt(22)
        p.font.color.rgb = COLORS['light']
        p.space_before = Pt(12)
        p.level = 0

        # Add sub-bullets if provided
        if sub_bullets and i < len(sub_bullets) and sub_bullets[i]:
            for sub in sub_bullets[i]:
                sp = tf.add_paragraph()
                sp.text = f"      {sub}"
                sp.font.size = Pt(18)
                sp.font.color.rgb = RgbColor(180, 180, 180)
                sp.level = 1

    return slide

def add_two_column_slide(prs, title, left_title, left_items, right_title, right_items):
    """Add a two-column content slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1.2))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(12.5), Inches(0.8))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(32)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Left column title
    left_title_box = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(6), Inches(0.5))
    tf = left_title_box.text_frame
    p = tf.paragraphs[0]
    p.text = left_title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = COLORS['secondary']

    # Left column content
    left_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.1), Inches(6), Inches(4.5))
    tf = left_box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(left_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"  {item}"
        p.font.size = Pt(18)
        p.font.color.rgb = COLORS['light']
        p.space_before = Pt(8)

    # Right column title
    right_title_box = slide.shapes.add_textbox(Inches(7), Inches(1.5), Inches(6), Inches(0.5))
    tf = right_title_box.text_frame
    p = tf.paragraphs[0]
    p.text = right_title
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = COLORS['accent']

    # Right column content
    right_box = slide.shapes.add_textbox(Inches(7), Inches(2.1), Inches(6), Inches(4.5))
    tf = right_box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(right_items):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"  {item}"
        p.font.size = Pt(18)
        p.font.color.rgb = COLORS['light']
        p.space_before = Pt(8)

    return slide

def add_architecture_slide(prs):
    """Add architecture diagram slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "System Architecture - Serverless Pipeline"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Architecture boxes
    components = [
        ("S3 Upload", Inches(0.3), COLORS['secondary']),
        ("EventBridge", Inches(2.4), RgbColor(148, 103, 189)),
        ("Frame Extractor", Inches(4.5), COLORS['accent']),
        ("AI Detector", Inches(6.6), COLORS['accent']),
        ("Complaint Gen", Inches(8.7), COLORS['accent']),
        ("Dispatcher", Inches(10.8), COLORS['accent']),
    ]

    y_pos = Inches(1.8)
    box_height = Inches(0.8)
    box_width = Inches(1.8)

    for name, x_pos, color in components:
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x_pos, y_pos, box_width, box_height)
        set_shape_fill(box, color)
        box.line.fill.background()
        tf = box.text_frame
        tf.paragraphs[0].text = name
        tf.paragraphs[0].font.size = Pt(12)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER
        tf.word_wrap = True

    # Arrows between components
    for i in range(len(components) - 1):
        arrow = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,
                                       components[i][1] + box_width + Inches(0.05),
                                       y_pos + Inches(0.3),
                                       Inches(0.4), Inches(0.2))
        set_shape_fill(arrow, COLORS['white'])
        arrow.line.fill.background()

    # Supporting services row
    support_services = [
        ("DynamoDB", Inches(1.5), RgbColor(66, 133, 244)),
        ("Step Functions", Inches(5.0), RgbColor(255, 111, 0)),
        ("SQS + DLQ", Inches(8.5), RgbColor(255, 82, 82)),
    ]

    y_support = Inches(3.2)
    for name, x_pos, color in support_services:
        box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x_pos, y_support, Inches(2.2), Inches(0.7))
        set_shape_fill(box, color)
        box.line.fill.background()
        tf = box.text_frame
        tf.paragraphs[0].text = name
        tf.paragraphs[0].font.size = Pt(14)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Key features text
    features_box = slide.shapes.add_textbox(Inches(0.5), Inches(4.3), Inches(12.5), Inches(2.5))
    tf = features_box.text_frame
    tf.word_wrap = True

    features = [
        "100% Serverless - Auto-scaling, pay-per-use, zero server management",
        "Event-Driven - S3 upload triggers entire pipeline automatically",
        "Fault-Tolerant - Step Functions orchestration with retry logic",
        "10GB Lambda Memory - Heavy ML workload with YOLOv8 inference",
        "Infrastructure-as-Code - AWS SAM template for reproducible deployments"
    ]

    for i, feat in enumerate(features):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"  {feat}"
        p.font.size = Pt(16)
        p.font.color.rgb = COLORS['light']
        p.space_before = Pt(6)

    return slide

def add_tech_stack_slide(prs):
    """Add technology stack slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Technology Stack"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Tech categories
    categories = [
        ("AI/ML", ["YOLOv8 (ONNX)", "OpenCV", "ONNX Runtime", "NumPy"], COLORS['secondary'], Inches(0.3)),
        ("Cloud (AWS)", ["Lambda (10GB)", "S3", "DynamoDB", "Step Functions", "SQS/SNS"], COLORS['accent'], Inches(3.5)),
        ("Backend", ["Python 3.11", "Jinja2", "WeasyPrint", "FFmpeg"], RgbColor(148, 103, 189), Inches(6.7)),
        ("DevOps", ["AWS SAM", "Docker", "ECR", "CloudWatch"], RgbColor(255, 82, 82), Inches(9.9)),
    ]

    for cat_name, items, color, x_pos in categories:
        # Category header
        cat_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x_pos, Inches(1.3), Inches(2.8), Inches(0.6))
        set_shape_fill(cat_box, color)
        cat_box.line.fill.background()
        tf = cat_box.text_frame
        tf.paragraphs[0].text = cat_name
        tf.paragraphs[0].font.size = Pt(16)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Items
        item_box = slide.shapes.add_textbox(x_pos, Inches(2.1), Inches(2.8), Inches(3))
        tf = item_box.text_frame
        for i, item in enumerate(items):
            if i == 0:
                p = tf.paragraphs[0]
            else:
                p = tf.add_paragraph()
            p.text = f"  {item}"
            p.font.size = Pt(14)
            p.font.color.rgb = COLORS['light']
            p.space_before = Pt(6)

    # Key metrics at bottom
    metrics_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(5.3), Inches(12.5), Inches(1.3))
    set_shape_fill(metrics_box, RgbColor(45, 45, 45))
    metrics_box.line.fill.background()

    metrics_text = slide.shapes.add_textbox(Inches(0.7), Inches(5.5), Inches(12), Inches(1))
    tf = metrics_text.text_frame
    p = tf.paragraphs[0]
    p.text = "Key Technical Highlights"
    p.font.size = Pt(18)
    p.font.bold = True
    p.font.color.rgb = COLORS['secondary']

    highlights = tf.add_paragraph()
    highlights.text = "  YOLOv8 model optimized for serverless (22.6 MB ONNX)  |  Single-table DynamoDB design  |  Containerized Lambda functions  |  Multi-env deployment (dev/staging/prod)"
    highlights.font.size = Pt(14)
    highlights.font.color.rgb = COLORS['light']

    return slide

def add_innovation_slide(prs):
    """Add innovation highlights slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Innovation & Novel Approaches"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    innovations = [
        ("Context-Aware Severity", "Not just size - considers road position, driving lane, dashcam perspective", COLORS['secondary']),
        ("Multi-Source GPS", "4 extraction methods: EXIF, FFprobe, Novatek NMEA, GPX sidecar", COLORS['accent']),
        ("Intelligent Routing", "Auto-routes to correct authority (NHAI/PWD/Municipal) based on road type", RgbColor(148, 103, 189)),
        ("Weighted Scoring Algorithm", "40% size + 35% position + 25% confidence for severity", RgbColor(255, 82, 82)),
        ("Bilingual Output", "English + Hindi complaints for pan-India accessibility", RgbColor(66, 133, 244)),
    ]

    y_start = Inches(1.3)
    for i, (title, desc, color) in enumerate(innovations):
        y_pos = y_start + (i * Inches(1.05))

        # Innovation badge
        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), y_pos, Inches(2.8), Inches(0.5))
        set_shape_fill(badge, color)
        badge.line.fill.background()
        tf = badge.text_frame
        tf.paragraphs[0].text = title
        tf.paragraphs[0].font.size = Pt(14)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Description
        desc_box = slide.shapes.add_textbox(Inches(3.5), y_pos + Inches(0.1), Inches(9), Inches(0.5))
        tf = desc_box.text_frame
        tf.paragraphs[0].text = desc
        tf.paragraphs[0].font.size = Pt(16)
        tf.paragraphs[0].font.color.rgb = COLORS['light']

    # Bottom highlight
    highlight_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(6.3), Inches(12.5), Inches(0.5))
    set_shape_fill(highlight_box, RgbColor(45, 45, 45))
    highlight_box.line.fill.background()

    highlight_text = slide.shapes.add_textbox(Inches(0.7), Inches(6.35), Inches(12), Inches(0.4))
    tf = highlight_text.text_frame
    tf.paragraphs[0].text = "No existing solution combines automated detection + severity classification + authority routing + bilingual complaints"
    tf.paragraphs[0].font.size = Pt(14)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = COLORS['secondary']
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    return slide

def add_severity_slide(prs):
    """Add severity classification slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "AI-Powered Severity Classification"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Formula box
    formula_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(1.3), Inches(12.5), Inches(1))
    set_shape_fill(formula_box, RgbColor(45, 45, 45))
    formula_box.line.fill.background()

    formula_text = slide.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(12), Inches(0.6))
    tf = formula_text.text_frame
    tf.paragraphs[0].text = "Severity Score = (0.4 x Size) + (0.35 x Position) + (0.25 x Confidence)"
    tf.paragraphs[0].font.size = Pt(22)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = COLORS['secondary']
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    # Three severity levels
    levels = [
        ("Stage 1: Minor", "Score < 0.35", "Small, edge of road", COLORS['severity_minor']),
        ("Stage 2: Moderate", "0.35 - 0.65", "Medium, partial lane", COLORS['severity_moderate']),
        ("Stage 3: Severe", "Score > 0.65", "Large, center lane", COLORS['severity_severe']),
    ]

    x_positions = [Inches(0.5), Inches(4.5), Inches(8.5)]
    for i, (level, score, desc, color) in enumerate(levels):
        x = x_positions[i]

        # Level box
        level_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(2.6), Inches(3.5), Inches(2))
        set_shape_fill(level_box, color)
        level_box.line.fill.background()

        # Level title
        tf = level_box.text_frame
        tf.paragraphs[0].text = level
        tf.paragraphs[0].font.size = Pt(20)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['dark']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        p = tf.add_paragraph()
        p.text = score
        p.font.size = Pt(16)
        p.font.color.rgb = COLORS['dark']
        p.alignment = PP_ALIGN.CENTER

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(14)
        p.font.color.rgb = RgbColor(60, 60, 60)
        p.alignment = PP_ALIGN.CENTER

    # Factors explanation
    factors = [
        ("Size Score (40%)", "Normalized bounding box area relative to image (0.5% - 15%)"),
        ("Position Score (35%)", "Distance from road center - center lane = higher danger"),
        ("Confidence Score (25%)", "Model detection confidence from YOLOv8"),
    ]

    y_start = Inches(4.9)
    for i, (factor, explanation) in enumerate(factors):
        factor_box = slide.shapes.add_textbox(Inches(0.5), y_start + (i * Inches(0.55)), Inches(12.5), Inches(0.5))
        tf = factor_box.text_frame
        tf.paragraphs[0].text = f"  {factor}: {explanation}"
        tf.paragraphs[0].font.size = Pt(15)
        tf.paragraphs[0].font.color.rgb = COLORS['light']

    return slide

def add_business_model_slide(prs):
    """Add business model slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Business Model & Scalability"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Revenue streams
    streams = [
        ("B2G (Government)", "Partner with PWD/NHAI for bulk processing", COLORS['accent']),
        ("B2B (Fleet Ops)", "Cab/logistics companies road monitoring", COLORS['secondary']),
        ("B2C (Citizen App)", "Freemium mobile app with premium features", RgbColor(148, 103, 189)),
        ("Data Analytics", "Road condition heat maps for urban planners", RgbColor(66, 133, 244)),
    ]

    y_start = Inches(1.3)
    for i, (stream, desc, color) in enumerate(streams):
        y_pos = y_start + (i * Inches(0.9))

        badge = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), y_pos, Inches(2.5), Inches(0.5))
        set_shape_fill(badge, color)
        badge.line.fill.background()
        tf = badge.text_frame
        tf.paragraphs[0].text = stream
        tf.paragraphs[0].font.size = Pt(14)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        desc_box = slide.shapes.add_textbox(Inches(3.2), y_pos + Inches(0.1), Inches(9.3), Inches(0.4))
        tf = desc_box.text_frame
        tf.paragraphs[0].text = desc
        tf.paragraphs[0].font.size = Pt(16)
        tf.paragraphs[0].font.color.rgb = COLORS['light']

    # Cost analysis
    cost_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.5), Inches(5), Inches(6), Inches(1.6))
    set_shape_fill(cost_box, RgbColor(45, 45, 45))
    cost_box.line.fill.background()

    cost_text = slide.shapes.add_textbox(Inches(0.7), Inches(5.1), Inches(5.5), Inches(1.5))
    tf = cost_text.text_frame
    tf.paragraphs[0].text = "Cost Per Detection"
    tf.paragraphs[0].font.size = Pt(18)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = COLORS['secondary']

    costs = ["Lambda compute: ~$0.02/video", "S3 storage: ~$0.01/video", "DynamoDB: ~$0.001/complaint", "Total: < $0.05 per complaint"]
    for cost in costs:
        p = tf.add_paragraph()
        p.text = f"  {cost}"
        p.font.size = Pt(14)
        p.font.color.rgb = COLORS['light']

    # Scalability
    scale_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7), Inches(5), Inches(5.5), Inches(1.6))
    set_shape_fill(scale_box, RgbColor(45, 45, 45))
    scale_box.line.fill.background()

    scale_text = slide.shapes.add_textbox(Inches(7.2), Inches(5.1), Inches(5), Inches(1.5))
    tf = scale_text.text_frame
    tf.paragraphs[0].text = "Scalability"
    tf.paragraphs[0].font.size = Pt(18)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = COLORS['accent']

    scales = ["Auto-scaling to 1000s of concurrent videos", "No server provisioning needed", "Pay only for actual usage", "Multi-region deployment ready"]
    for scale in scales:
        p = tf.add_paragraph()
        p.text = f"  {scale}"
        p.font.size = Pt(14)
        p.font.color.rgb = COLORS['light']

    return slide

def add_impact_slide(prs):
    """Add impact and usefulness slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Impact & Social Value"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Statistics
    stats = [
        ("11,000+", "Road deaths annually due to potholes in India", COLORS['red']),
        ("33%", "Road accidents caused by poor road conditions", COLORS['secondary']),
        ("$6.5B", "Economic loss from vehicle damage yearly", COLORS['accent']),
    ]

    x_positions = [Inches(0.5), Inches(4.5), Inches(8.5)]
    for i, (stat, desc, color) in enumerate(stats):
        x = x_positions[i]

        stat_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.3), Inches(3.5), Inches(1.5))
        set_shape_fill(stat_box, color)
        stat_box.line.fill.background()

        tf = stat_box.text_frame
        tf.paragraphs[0].text = stat
        tf.paragraphs[0].font.size = Pt(36)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(12)
        p.font.color.rgb = COLORS['light']
        p.alignment = PP_ALIGN.CENTER

    # Impact areas
    impacts = [
        "Saves Lives - Faster pothole reporting = quicker repairs = fewer accidents",
        "Citizen Empowerment - Anyone with dashcam can contribute to road safety",
        "Government Efficiency - Automated routing reduces complaint processing time",
        "Transparent Accountability - Digital trail with reference numbers for follow-up",
        "Data-Driven Planning - Aggregated data helps prioritize road maintenance budgets",
    ]

    impact_box = slide.shapes.add_textbox(Inches(0.5), Inches(3.1), Inches(12.5), Inches(3.5))
    tf = impact_box.text_frame
    tf.word_wrap = True

    for i, impact in enumerate(impacts):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"  {impact}"
        p.font.size = Pt(18)
        p.font.color.rgb = COLORS['light']
        p.space_before = Pt(10)

    return slide

def add_demo_slide(prs):
    """Add demo flow slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Header
    header = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(1))
    set_shape_fill(header, COLORS['primary'])
    header.line.fill.background()

    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(0.2), Inches(12.5), Inches(0.6))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Demo Flow - End to End"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']

    # Demo steps
    steps = [
        ("1", "Upload Video", "Dashcam footage uploaded to S3", COLORS['secondary']),
        ("2", "Frame Extract", "1 FPS extraction + GPS metadata", COLORS['accent']),
        ("3", "AI Detection", "YOLOv8 identifies potholes", RgbColor(148, 103, 189)),
        ("4", "Classification", "Severity scoring algorithm", RgbColor(255, 82, 82)),
        ("5", "Generate PDF", "Bilingual complaint document", RgbColor(66, 133, 244)),
        ("6", "Auto-Submit", "Email to correct authority", COLORS['secondary']),
    ]

    y_row1 = Inches(1.5)
    y_row2 = Inches(4.0)

    for i, (num, title, desc, color) in enumerate(steps):
        if i < 3:
            x = Inches(0.5 + i * 4.2)
            y = y_row1
        else:
            x = Inches(0.5 + (i - 3) * 4.2)
            y = y_row2

        # Step box
        step_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, Inches(3.8), Inches(1.8))
        set_shape_fill(step_box, RgbColor(50, 50, 50))
        step_box.line.color.rgb = color
        step_box.line.width = Pt(3)

        # Number circle
        circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, x + Inches(1.5), y - Inches(0.3), Inches(0.6), Inches(0.6))
        set_shape_fill(circle, color)
        circle.line.fill.background()
        tf = circle.text_frame
        tf.paragraphs[0].text = num
        tf.paragraphs[0].font.size = Pt(18)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = COLORS['white']
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        # Step content
        content_box = slide.shapes.add_textbox(x + Inches(0.2), y + Inches(0.3), Inches(3.4), Inches(1.4))
        tf = content_box.text_frame
        tf.paragraphs[0].text = title
        tf.paragraphs[0].font.size = Pt(18)
        tf.paragraphs[0].font.bold = True
        tf.paragraphs[0].font.color.rgb = color
        tf.paragraphs[0].alignment = PP_ALIGN.CENTER

        p = tf.add_paragraph()
        p.text = desc
        p.font.size = Pt(13)
        p.font.color.rgb = COLORS['light']
        p.alignment = PP_ALIGN.CENTER

    # Time indicator
    time_box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(4.5), Inches(6.2), Inches(4.5), Inches(0.5))
    set_shape_fill(time_box, COLORS['accent'])
    time_box.line.fill.background()
    tf = time_box.text_frame
    tf.paragraphs[0].text = "Total Processing Time: < 2 minutes"
    tf.paragraphs[0].font.size = Pt(16)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = COLORS['white']
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    return slide

def add_closing_slide(prs):
    """Add closing/thank you slide"""
    slide_layout = prs.slide_layouts[6]
    slide = prs.slides.add_slide(slide_layout)

    # Background
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    set_shape_fill(bg, COLORS['dark'])
    bg.line.fill.background()

    # Accent bar
    accent_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(2.5), prs.slide_width, Inches(0.1))
    set_shape_fill(accent_bar, COLORS['primary'])
    accent_bar.line.fill.background()

    # Title
    title_box = slide.shapes.add_textbox(Inches(0.5), Inches(2.8), Inches(12.5), Inches(1))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Thank You"
    p.font.size = Pt(48)
    p.font.bold = True
    p.font.color.rgb = COLORS['white']
    p.alignment = PP_ALIGN.CENTER

    # Tagline
    tagline_box = slide.shapes.add_textbox(Inches(1), Inches(4), Inches(11.5), Inches(0.6))
    tf = tagline_box.text_frame
    p = tf.paragraphs[0]
    p.text = "Making Roads Safer, One Detection at a Time"
    p.font.size = Pt(24)
    p.font.color.rgb = COLORS['secondary']
    p.alignment = PP_ALIGN.CENTER

    # Summary points
    summary_box = slide.shapes.add_textbox(Inches(2), Inches(5), Inches(9.5), Inches(1.5))
    tf = summary_box.text_frame
    tf.word_wrap = True

    summary = [
        "Fully Automated Pothole Detection & Complaint System",
        "AI-Powered with Context-Aware Severity Classification",
        "Intelligent Authority Routing for Pan-India Coverage",
    ]

    for i, point in enumerate(summary):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = f"  {point}"
        p.font.size = Pt(18)
        p.font.color.rgb = COLORS['light']
        p.alignment = PP_ALIGN.CENTER
        p.space_before = Pt(8)

    return slide

def create_presentation():
    """Create the complete hackathon pitch deck"""
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Slide 1: Title
    add_title_slide(prs,
                    "PotholeAI",
                    "Automated Pothole Detection & Civic Complaint System")

    # Slide 2: Problem Understanding Section
    add_section_slide(prs, "Problem Understanding", "15")

    # Slide 3: The Problem
    add_content_slide(prs, "The Problem: India's Road Crisis",
        [
            "11,000+ deaths annually due to potholes in India",
            "33% of road accidents caused by poor road conditions",
            "$6.5 billion economic loss from vehicle damage yearly",
            "Citizens don't know which authority to contact (PWD/NHAI/Municipal)",
            "Manual complaint process is tedious and often ignored",
        ])

    # Slide 4: Current Pain Points
    add_two_column_slide(prs, "Current Pain Points",
        "For Citizens",
        [
            "No easy way to report potholes",
            "Confusion about jurisdiction",
            "No tracking mechanism",
            "Language barriers (English-only portals)",
            "Time-consuming manual process",
        ],
        "For Authorities",
        [
            "Unstructured complaint data",
            "Duplicate reports for same pothole",
            "No severity prioritization",
            "Lack of GPS evidence",
            "Delayed response due to volume",
        ])

    # Slide 5: Solution Design Section
    add_section_slide(prs, "Solution Design & Architecture", "20")

    # Slide 6: Solution Overview
    add_content_slide(prs, "Our Solution: PotholeAI",
        [
            "Fully automated, serverless pothole detection platform",
            "Upload dashcam video => AI detects potholes => Complaint auto-filed",
            "Intelligent routing to correct authority (NHAI/PWD/Municipal)",
            "Bilingual complaints (English + Hindi) with evidence PDFs",
            "Zero manual intervention required",
        ])

    # Slide 7: Architecture
    add_architecture_slide(prs)

    # Slide 8: Tech Stack
    add_tech_stack_slide(prs)

    # Slide 9: Technical Implementation Section
    add_section_slide(prs, "Technical Implementation", "25")

    # Slide 10: AI Model Details
    add_content_slide(prs, "AI/ML Implementation",
        [
            "YOLOv8 Object Detection Model (ONNX format, 22.6 MB)",
            "Optimized for serverless: CPU-only inference via ONNX Runtime",
            "Input: 640x640 normalized RGB frames from video",
            "Output: Bounding boxes + confidence scores for each pothole",
            "Post-processing: NMS (IoU 0.45), confidence threshold 0.25",
        ])

    # Slide 11: Severity Classification
    add_severity_slide(prs)

    # Slide 12: Key Technical Features
    add_two_column_slide(prs, "Key Technical Features",
        "Data Processing",
        [
            "Multi-source GPS extraction (EXIF, FFprobe, NMEA, GPX)",
            "Frame extraction at 1 FPS (max 15 frames)",
            "Reverse geocoding via Nominatim/OpenStreetMap",
            "Automatic road type detection (NH/SH/City)",
            "PDF generation with QR codes for tracking",
        ],
        "Infrastructure",
        [
            "10GB Lambda for heavy ML workloads",
            "Step Functions orchestration with retry logic",
            "Single-table DynamoDB design with GSIs",
            "SQS retry queue with exponential backoff",
            "Infrastructure-as-Code (AWS SAM)",
        ])

    # Slide 13: Innovation Section
    add_section_slide(prs, "Innovation & Novelty", "15")

    # Slide 14: Innovation Details
    add_innovation_slide(prs)

    # Slide 15: What Makes Us Different
    add_content_slide(prs, "What Makes Us Different",
        [
            "First system to combine AI detection + automated authority routing",
            "Context-aware severity (not just size - considers position on road)",
            "Works with ANY dashcam (multi-source GPS extraction)",
            "Bilingual support for pan-India accessibility",
            "Production-grade serverless architecture (not a prototype)",
        ],
        sub_bullets=[
            None,
            ["40% size + 35% position + 25% confidence weighted formula"],
            ["EXIF, FFprobe, Novatek NMEA, GPX sidecar file support"],
            ["Full Hindi translations in PDFs and emails"],
            ["Multi-env deployment, monitoring, retry mechanisms"],
        ])

    # Slide 16: Impact Section
    add_section_slide(prs, "Impact & Usefulness", "15")

    # Slide 17: Impact Details
    add_impact_slide(prs)

    # Slide 18: Target Users
    add_two_column_slide(prs, "Target Users & Use Cases",
        "Primary Users",
        [
            "Daily commuters with dashcams",
            "Cab/taxi drivers (Uber, Ola)",
            "Logistics fleet operators",
            "Road survey contractors",
            "Municipal authorities",
        ],
        "Use Cases",
        [
            "Crowdsourced road monitoring",
            "Fleet safety compliance",
            "Government road audits",
            "Insurance claim evidence",
            "Urban planning data",
        ])

    # Slide 19: Demo Section
    add_section_slide(prs, "Presentation & Demo", "10")

    # Slide 20: Demo Flow
    add_demo_slide(prs)

    # Slide 21: Business Model
    add_business_model_slide(prs)

    # Slide 22: Future Roadmap
    add_content_slide(prs, "Future Roadmap",
        [
            "Mobile App - iOS/Android app with real-time detection",
            "API Platform - Developer API for third-party integrations",
            "Multi-Language - Expand to regional languages (Tamil, Telugu, etc.)",
            "Analytics Dashboard - Heat maps and trend analysis for authorities",
            "IoT Integration - Direct dashcam SDK for OEM partnerships",
        ])

    # Slide 23: Summary
    add_content_slide(prs, "Summary - Why PotholeAI?",
        [
            "PROBLEM: 11,000+ deaths yearly, $6.5B economic loss from potholes",
            "SOLUTION: End-to-end automated detection and complaint system",
            "TECHNOLOGY: YOLOv8 AI + Serverless AWS + Intelligent Routing",
            "INNOVATION: Context-aware severity + Multi-source GPS + Bilingual",
            "IMPACT: Saves lives, empowers citizens, enables data-driven governance",
        ])

    # Slide 24: Thank You
    add_closing_slide(prs)

    # Save presentation
    output_path = os.path.join(os.path.dirname(__file__), "PotholeAI_Hackathon_Pitch.pptx")
    prs.save(output_path)
    print(f"Presentation saved to: {output_path}")
    return output_path

if __name__ == "__main__":
    create_presentation()
