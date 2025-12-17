"""
Create sample PDFs for testing the PDF diff platform
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
import fitz  # PyMuPDF
import os


def add_bookmarks_to_pdf(pdf_path, bookmarks):
    """Add bookmarks to an existing PDF"""
    doc = fitz.open(pdf_path)
    
    # Create table of contents - simple format [level, title, page]
    toc = [[level, title, page] for level, title, page in bookmarks]
    
    doc.set_toc(toc)
    doc.save(pdf_path + "_bookmarked.pdf")
    doc.close()
    
    # Replace original with bookmarked version
    os.remove(pdf_path)
    os.rename(pdf_path + "_bookmarked.pdf", pdf_path)


def create_old_pdf():
    """Create old version PDF with automotive documentation"""
    output_path = "sample_old.pdf"
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title = Paragraph("<b>Automotive Safety Manual</b>", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 0.5 * inch))
    
    # Table of Contents
    toc = Paragraph("<b>Table of Contents</b>", styles['Heading1'])
    story.append(toc)
    story.append(Spacer(1, 0.2 * inch))
    
    toc_items = [
        "Chapter 1: Safety Guidelines",
        "Chapter 2: Engine Specifications"
    ]
    for item in toc_items:
        story.append(Paragraph(item, styles['Normal']))
    
    story.append(PageBreak())
    
    # Chapter 1
    ch1_title = Paragraph("<b>Chapter 1: Safety Guidelines</b>", styles['Heading1'])
    story.append(ch1_title)
    story.append(Spacer(1, 0.3 * inch))
    
    ch1_content = [
        "1.1 General Safety",
        "Always wear safety equipment when working on vehicles.",
        "Ensure proper ventilation in the workspace.",
        "Keep fire extinguishers readily accessible.",
        "",
        "1.2 Tool Safety",
        "Inspect tools before each use.",
        "Replace worn or damaged tools immediately.",
        "Store tools properly after use.",
        "",
        "1.3 Vehicle Lifting",
        "Use approved lifting equipment only.",
        "Check weight capacity before lifting.",
        "Ensure vehicle is stable before working underneath.",
    ]
    
    for line in ch1_content:
        if line:
            story.append(Paragraph(line, styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))
        else:
            story.append(Spacer(1, 0.2 * inch))
    
    # Add table
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("<b>Safety Equipment Table</b>", styles['Heading2']))
    story.append(Spacer(1, 0.2 * inch))
    
    table_data = [
        ['Equipment', 'Required', 'Standard'],
        ['Safety Glasses', 'Yes', 'ANSI Z87.1'],
        ['Gloves', 'Yes', 'Cut Resistant'],
        ['Steel-Toe Boots', 'Yes', 'ASTM F2413'],
        ['Hard Hat', 'No', 'ANSI Z89.1']
    ]
    
    t = Table(table_data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(t)
    
    story.append(PageBreak())
    
    # Chapter 2
    ch2_title = Paragraph("<b>Chapter 2: Engine Specifications</b>", styles['Heading1'])
    story.append(ch2_title)
    story.append(Spacer(1, 0.3 * inch))
    
    ch2_content = [
        "2.1 Engine Overview",
        "The standard engine is a 2.0L turbocharged inline-4.",
        "Maximum power: 250 HP at 5500 RPM.",
        "Maximum torque: 280 lb-ft at 3000 RPM.",
    ]
    
    for line in ch2_content:
        story.append(Paragraph(line, styles['Normal']))
        story.append(Spacer(1, 0.1 * inch))
    
    # Build PDF
    doc.build(story)
    
    # Add bookmarks
    bookmarks = [
        (1, "Chapter 1: Safety Guidelines", 2),
        (1, "Chapter 2: Engine Specifications", 3),
    ]
    add_bookmarks_to_pdf(output_path, bookmarks)
    
    print(f"✓ Created {output_path}")


def create_new_pdf():
    """Create new version PDF with changes"""
    output_path = "sample_new.pdf"
    doc = SimpleDocTemplate(output_path, pagesize=A4)
    story = []
    styles = getSampleStyleSheet()
    
    # Title
    title = Paragraph("<b>Automotive Safety Manual</b>", styles['Title'])
    story.append(title)
    story.append(Spacer(1, 0.5 * inch))
    
    # Table of Contents
    toc = Paragraph("<b>Table of Contents</b>", styles['Heading1'])
    story.append(toc)
    story.append(Spacer(1, 0.2 * inch))
    
    toc_items = [
        "Chapter 1: Safety Guidelines",
        "Chapter 2: Engine Specifications"
    ]
    for item in toc_items:
        story.append(Paragraph(item, styles['Normal']))
    
    story.append(PageBreak())
    
    # Chapter 1 - WITH CHANGES
    ch1_title = Paragraph("<b>Chapter 1: Safety Guidelines</b>", styles['Heading1'])
    story.append(ch1_title)
    story.append(Spacer(1, 0.3 * inch))
    
    ch1_content = [
        "1.1 General Safety",
        "Always wear safety equipment when working on vehicles.",
        "Ensure proper ventilation in the workspace.",
        "Keep fire extinguishers readily accessible.",
        "Maintain a clean and organized work area.",  # ADDED LINE
        "",
        "1.2 Tool Safety",
        "Inspect tools before each use.",
        "Replace worn or damaged tools immediately.",
        "Store tools properly after use.",
        "Use tools only for their intended purpose.",  # ADDED LINE
        "",
        "1.3 Vehicle Lifting",
        "Use approved lifting equipment only.",
        "Check weight capacity before lifting.",
        "Ensure vehicle is stable and secure before working underneath.",  # MODIFIED LINE
        "Place wheel chocks to prevent rolling.",  # ADDED LINE
    ]
    
    for line in ch1_content:
        if line:
            story.append(Paragraph(line, styles['Normal']))
            story.append(Spacer(1, 0.1 * inch))
        else:
            story.append(Spacer(1, 0.2 * inch))
    
    # Modified table
    story.append(Spacer(1, 0.3 * inch))
    story.append(Paragraph("<b>Safety Equipment Table</b>", styles['Heading2']))
    story.append(Spacer(1, 0.2 * inch))
    
    table_data = [
        ['Equipment', 'Required', 'Standard'],
        ['Safety Glasses', 'Yes', 'ANSI Z87.1'],
        ['Gloves', 'Yes', 'Cut Resistant'],
        ['Steel-Toe Boots', 'Yes', 'ASTM F2413'],
        ['Hard Hat', 'Yes', 'ANSI Z89.1'],  # CHANGED from No to Yes
        ['Ear Protection', 'Yes', 'NRR 25+']  # ADDED ROW
    ]
    
    t = Table(table_data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(t)
    
    story.append(PageBreak())
    
    # Chapter 2
    ch2_title = Paragraph("<b>Chapter 2: Engine Specifications</b>", styles['Heading1'])
    story.append(ch2_title)
    story.append(Spacer(1, 0.3 * inch))
    
    ch2_content = [
        "2.1 Engine Overview",
        "The standard engine is a 2.0L turbocharged inline-4.",
        "Maximum power: 250 HP at 5500 RPM.",
        "Maximum torque: 280 lb-ft at 3000 RPM.",
    ]
    
    for line in ch2_content:
        story.append(Paragraph(line, styles['Normal']))
        story.append(Spacer(1, 0.1 * inch))
    
    # Build PDF
    doc.build(story)
    
    # Add bookmarks
    bookmarks = [
        (1, "Chapter 1: Safety Guidelines", 2),
        (1, "Chapter 2: Engine Specifications", 3),
    ]
    add_bookmarks_to_pdf(output_path, bookmarks)
    
    print(f"✓ Created {output_path}")


if __name__ == "__main__":
    print("\n🔧 Creating sample PDFs for testing...")
    print("="*50)
    create_old_pdf()
    create_new_pdf()
    print("="*50)
    print("✅ Done! Test files created:")
    print("   • sample_old.pdf (original version)")
    print("   • sample_new.pdf (updated version)")
    print("\n📖 Test with chapter: 'Chapter 1: Safety Guidelines'")
    print()
