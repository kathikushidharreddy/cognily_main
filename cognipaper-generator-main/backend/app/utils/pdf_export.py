"""
PDF export utility for generated papers.
"""

import os
import tempfile
from typing import List, Dict, Any

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
    from reportlab.lib.units import inch
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

from ..models import GeneratedPaper


def generate_pdf(paper: GeneratedPaper) -> str:
    """
    Generate a professional PDF file for the given paper with enhanced academic formatting.
    Returns the file path.
    """
    if not PDF_AVAILABLE:
        # Fallback: generate a simple text file that can be converted to PDF
        return _generate_text_fallback(paper, "pdf")

    # Create temporary file
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
        pdf_path = tmp.name

    # Create PDF document
    doc = SimpleDocTemplate(pdf_path, pagesize=letter, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()

    # Custom styles
    title_style = ParagraphStyle(
        'PaperTitle',
        parent=styles['Title'],
        fontSize=16,
        fontName='Helvetica-Bold',
        spaceAfter=20,
        alignment=1  # Center
    )

    section_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontSize=14,
        fontName='Helvetica-Bold',
        spaceBefore=15,
        spaceAfter=10,
        textColor=colors.darkblue
    )

    question_style = ParagraphStyle(
        'Question',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=6,
        leftIndent=0
    )

    meta_style = ParagraphStyle(
        'Metadata',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.gray,
        spaceAfter=12,
        leftIndent=20
    )

    instruction_style = ParagraphStyle(
        'Instructions',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=8,
        bulletIndent=20
    )

    story = []

    # Title
    story.append(Paragraph(paper.title, title_style))
    story.append(Spacer(1, 12))

    # Paper information table
    from reportlab.platypus import Table, TableStyle
    info_data = [
        ["Subject", "Total Marks", "Total Questions"],
        [
            getattr(paper, 'blueprint', {}).get('subject', 'N/A'),
            str(paper.total_marks),
            str(len(paper.selected_questions or []))
        ]
    ]

    info_table = Table(info_data, colWidths=[2*inch, 1.5*inch, 1.5*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(info_table)
    story.append(Spacer(1, 20))

    # Instructions
    story.append(Paragraph("<b>Instructions:</b>", styles['Normal']))
    instructions = [
        "Attempt all questions",
        "Marks are indicated against each question",
        "Write your answers clearly and concisely"
    ]
    for instr in instructions:
        story.append(Paragraph(f"• {instr}", instruction_style))

    story.append(Spacer(1, 15))

    # Group questions by section
    questions = paper.selected_questions or []
    sections = {}

    for q in questions:
        section = q.get("section", "General")
        if section not in sections:
            sections[section] = []
        sections[section].append(q)

    # Bloom's descriptions
    bloom_descriptions = {
        "L1": "Remember", "L2": "Understand", "L3": "Apply",
        "L4": "Analyze", "L5": "Evaluate", "L6": "Create"
    }

    # Add sections
    for section_name, section_questions in sections.items():
        # Section header
        story.append(Paragraph(f"Section {section_name}", section_style))

        # Section info
        section_info = getattr(paper, 'blueprint', {}).get('sections', [])
        section_data = next((s for s in section_info if s.get('name') == section_name), None)
        if section_data:
            section_meta = f"Questions: {len(section_questions)} | Marks per question: {section_data.get('marks_each', 'N/A')}"
            story.append(Paragraph(section_meta, meta_style))
            story.append(Spacer(1, 8))

        for i, q in enumerate(section_questions, 1):
            # Question number and text
            question_text = f"<b>Q{i}.</b> {q['question_text']}"
            story.append(Paragraph(question_text, question_style))

            # Metadata
            meta_parts = []
            bloom_level = q.get("bloom", "")
            difficulty = q.get("difficulty", "")
            marks = q.get("marks", "")

            if bloom_level:
                bloom_desc = bloom_descriptions.get(bloom_level, bloom_level)
                meta_parts.append(f"Bloom: {bloom_level} ({bloom_desc})")
            if difficulty:
                meta_parts.append(f"Difficulty: {difficulty}")
            if marks:
                meta_parts.append(f"Marks: {marks}")

            if meta_parts:
                meta_text = " | ".join(meta_parts)
                story.append(Paragraph(meta_text, meta_style))

            story.append(Spacer(1, 8))

    # Footer
    story.append(Spacer(1, 20))
    footer_text = f"Generated by CogniPaper Generator | {len(questions)} questions"
    story.append(Paragraph(footer_text, ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=8,
        textColor=colors.gray,
        alignment=1
    )))

    # Build PDF
    doc.build(story)
    return pdf_path


def _generate_text_fallback(paper: GeneratedPaper, format_type: str) -> str:
    """
    Generate a formatted text file as fallback when PDF libraries are not available.
    This creates a .txt file that can be converted to PDF using external tools.
    """
    content = []

    # Title
    content.append("=" * 60)
    content.append(f"QUESTION PAPER: {paper.title}")
    content.append("=" * 60)
    content.append("")

    # Paper information
    blueprint = getattr(paper, 'blueprint', {}) or {}
    subject = blueprint.get('subject', 'N/A')
    content.append(f"Subject: {subject}")
    content.append(f"Total Marks: {paper.total_marks}")
    content.append(f"Total Questions: {len(paper.selected_questions or [])}")
    content.append("")

    # Instructions
    content.append("INSTRUCTIONS:")
    content.append("• Attempt all questions")
    content.append("• Marks are indicated against each question")
    content.append("• Write your answers clearly and concisely")
    content.append("")

    # Group questions by section
    questions = paper.selected_questions or []
    sections = {}

    for q in questions:
        section = q.get("section", "General")
        if section not in sections:
            sections[section] = []
        sections[section].append(q)

    # Output sections
    for section_name, section_questions in sections.items():
        content.append(f"SECTION {section_name.upper()}")
        content.append("-" * 40)

        for i, q in enumerate(section_questions, 1):
            question_text = q.get("question_text", "")
            marks = q.get("marks", 0)
            bloom = q.get("bloom", "")
            difficulty = q.get("difficulty", "")

            content.append(f"Q{i}. {question_text}")
            content.append(f"   [{marks} marks] [{bloom}] [{difficulty}]")
            content.append("")

        content.append("")

    # Footer
    content.append("=" * 60)
    content.append("Generated by Cognily Question Paper Generator")
    content.append("=" * 60)

    # Save to temporary file
    suffix = '.txt'
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix, mode='w', encoding='utf-8') as tmp:
        tmp.write('\n'.join(content))
        return tmp.name