"""
PDF Generator Module - Creates annotated PDF output with diff highlights
"""
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.units import inch
from reportlab.lib.colors import Color, black, white
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from typing import List, Dict
import fitz  # PyMuPDF for reading original PDF
from diff_engine import Change
from config import DIFF_COLORS


class PDFGenerator:
    """Generate annotated PDF output showing differences"""
    
    def __init__(self, output_path: str):
        self.output_path = output_path
        self.doc = SimpleDocTemplate(output_path, pagesize=A4)
        self.styles = getSampleStyleSheet()
        self.story = []
        
        # Custom styles
        self._create_custom_styles()
    
    def _create_custom_styles(self):
        """Create custom paragraph styles for diff output"""
        self.styles.add(ParagraphStyle(
            name='Added',
            parent=self.styles['Normal'],
            backColor=Color(*DIFF_COLORS['added']),
            leftIndent=20,
            rightIndent=20,
            spaceBefore=6,
            spaceAfter=6
        ))
        
        self.styles.add(ParagraphStyle(
            name='Deleted',
            parent=self.styles['Normal'],
            backColor=Color(*DIFF_COLORS['deleted']),
            leftIndent=20,
            rightIndent=20,
            spaceBefore=6,
            spaceAfter=6
        ))
        
        self.styles.add(ParagraphStyle(
            name='Modified',
            parent=self.styles['Normal'],
            backColor=Color(*DIFF_COLORS['modified']),
            leftIndent=20,
            rightIndent=20,
            spaceBefore=6,
            spaceAfter=6
        ))
        
        self.styles.add(ParagraphStyle(
            name='ChapterTitle',
            parent=self.styles['Heading1'],
            fontSize=18,
            textColor=Color(0.2, 0.2, 0.6),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
    
    def create_summary_page(self, chapter_name: str, summary: Dict, 
                          old_pdf_name: str, new_pdf_name: str):
        """
        Create a summary page at the beginning
        
        Args:
            chapter_name: Name of the chapter compared
            summary: Summary dict from DiffEngine
            old_pdf_name: Original PDF filename
            new_pdf_name: New PDF filename
        """
        # Title
        title = Paragraph(f"<b>PDF Diff Report: {chapter_name}</b>", 
                         self.styles['ChapterTitle'])
        self.story.append(title)
        self.story.append(Spacer(1, 0.3 * inch))
        
        # Comparison info
        info_text = f"""
        <b>Old PDF:</b> {old_pdf_name}<br/>
        <b>New PDF:</b> {new_pdf_name}<br/>
        <b>Chapter:</b> {chapter_name}<br/>
        """
        info = Paragraph(info_text, self.styles['Normal'])
        self.story.append(info)
        self.story.append(Spacer(1, 0.3 * inch))
        
        # Statistics table
        stats_data = [
            ['Change Type', 'Count'],
            ['Total Changes', str(summary['total_changes'])],
            ['Additions', str(summary['additions'])],
            ['Deletions', str(summary['deletions'])],
            ['Modifications', str(summary['modifications'])],
            ['Table Cell Changes', str(summary.get('table_changes', 0))]
        ]
        
        stats_table = Table(stats_data, colWidths=[3 * inch, 2 * inch])
        stats_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), Color(0.7, 0.7, 0.9)),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), Color(0.95, 0.95, 0.95)),
            ('GRID', (0, 0), (-1, -1), 1, black),
            # Highlight table changes row
            ('BACKGROUND', (0, 5), (-1, 5), Color(0.9, 0.85, 1.0))
        ]))
        
        self.story.append(stats_table)
        self.story.append(Spacer(1, 0.3 * inch))
        
        # Legend
        legend_text = """
        <b>Color Legend:</b><br/>
        <font backColor='#ccffcc'>Green Background</font> - Added lines<br/>
        <font backColor='#ffcccc'>Red Background</font> - Deleted lines<br/>
        <font backColor='#ffffcc'>Yellow Background</font> - Modified lines<br/>
        """
        legend = Paragraph(legend_text, self.styles['Normal'])
        self.story.append(legend)
        
        self.story.append(PageBreak())
    
    def add_changes_detail(self, changes: List[Change]):
        """
        Add detailed list of all changes
        
        Args:
            changes: List of Change objects
        """
        # Filter out table changes (marked with line_num -1)
        text_changes = [c for c in changes if c.old_line_num != -1 and c.new_line_num != -1]
        
        if not text_changes:
            no_changes = Paragraph("<b>No text changes detected in this chapter.</b>", 
                                  self.styles['Normal'])
            self.story.append(no_changes)
            
            # If we have other changes (table changes), mention them
            if changes and not text_changes:
                 para = Paragraph("(See Table Changes section below)", self.styles['Normal'])
                 self.story.append(para)
            return
        
        # Section title
        title = Paragraph("<b>Detailed Text Changes</b>", self.styles['Heading2'])
        self.story.append(title)
        self.story.append(Spacer(1, 0.2 * inch))
        
        # Group changes by type
        for change in text_changes:
            if change.change_type == 'add':
                line_info = f"<b>Line {change.new_line_num} (Page {change.page_new})</b> - ADDED"
                text_content = f"{self._escape_html(change.new_text)}"
                
                self.story.append(Paragraph(line_info, self.styles['Normal']))
                self.story.append(Paragraph(text_content, self.styles['Added']))
                
            elif change.change_type == 'delete':
                line_info = f"<b>Line {change.old_line_num} (Page {change.page_old})</b> - DELETED"
                text_content = f"{self._escape_html(change.old_text)}"
                
                self.story.append(Paragraph(line_info, self.styles['Normal']))
                self.story.append(Paragraph(text_content, self.styles['Deleted']))
                
            elif change.change_type == 'modify':
                line_info = f"<b>Line {change.old_line_num} (Page {change.page_old})</b> - MODIFIED"
                old_text = f"<b>Old:</b> {self._escape_html(change.old_text)}"
                new_text = f"<b>New:</b> {self._escape_html(change.new_text)}"
                
                self.story.append(Paragraph(line_info, self.styles['Normal']))
                self.story.append(Paragraph(old_text, self.styles['Deleted']))
                self.story.append(Paragraph(new_text, self.styles['Added']))
            
            self.story.append(Spacer(1, 0.1 * inch))
    
    def add_table_changes(self, table_diffs: List[Dict]):
        """
        Add table change information
        
        Args:
            table_diffs: List of table difference dicts
        """
        if not table_diffs:
            return
        
        # Section title
        title = Paragraph("<b>Table Changes</b>", self.styles['Heading2'])
        self.story.append(title)
        self.story.append(Spacer(1, 0.2 * inch))
        
        for diff in table_diffs:
            msg = Paragraph(f"• {diff['message']}", self.styles['Normal'])
            self.story.append(msg)
            
            if diff['type'] == 'table_content_change':
                # Create a mini table to show changes
                change_data = [['Change Type', 'Details / Old Value', 'New Value']]
                
                for change in diff['changes']:
                    if change.get('type') == 'row_insert':
                        change_data.append([
                            f"Row {change['row']+1} ADDED",
                            "(New Row)",
                            str(change['content'])[:50]
                        ])
                    elif change.get('type') == 'row_delete':
                        change_data.append([
                            f"Row {change['row']+1} DELETED",
                            str(change['content'])[:50],
                            "(Deleted Row)"
                        ])
                    else: # cell_modify or legacy format
                        row = change.get('row', 0)
                        col = change.get('col', 0)
                        change_data.append([
                            f"Row {row+1}, Col {col+1}",
                            str(change['old_value'])[:50],
                            str(change['new_value'])[:50]
                        ])
                
                # Limit size
                display_data = change_data[:16]
                if len(change_data) > 16:
                    display_data.append(["...", f"... and {len(change_data)-16} more changes", "..."])

                t = Table(display_data, colWidths=[1.5*inch, 2*inch, 2*inch])
                
                # Base styles
                table_styles = [
                    ('BACKGROUND', (0, 0), (-1, 0), Color(0.9, 0.9, 0.9)),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('GRID', (0, 0), (-1, -1), 0.25, black),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                ]
                
                # Colored rows
                for idx, row_data in enumerate(display_data[1:], 1):
                    row_type = row_data[0]
                    if "ADDED" in row_type:
                        table_styles.append(('TEXTCOLOR', (0, idx), (-1, idx), Color(0, 0.5, 0)))
                        table_styles.append(('BACKGROUND', (0, idx), (-1, idx), Color(0.95, 1, 0.95)))
                    elif "DELETED" in row_type:
                        table_styles.append(('TEXTCOLOR', (0, idx), (-1, idx), Color(0.6, 0, 0)))
                        table_styles.append(('BACKGROUND', (0, idx), (-1, idx), Color(1, 0.95, 0.95)))
                    else:
                        table_styles.append(('TEXTCOLOR', (1, idx), (1, idx), Color(0.6, 0, 0)))
                        table_styles.append(('TEXTCOLOR', (2, idx), (2, idx), Color(0, 0.5, 0)))
                
                t.setStyle(TableStyle(table_styles))
                self.story.append(t)
            
            self.story.append(Spacer(1, 0.2 * inch))
    
    def _escape_html(self, text: str) -> str:
        """Escape HTML special characters"""
        return (text.replace('&', '&amp;')
                   .replace('<', '&lt;')
                   .replace('>', '&gt;')
                   .replace('"', '&quot;'))
    
    def build(self):
        """Build the final PDF"""
        self.doc.build(self.story)
    
    def generate_diff_pdf(self, chapter_name: str, changes: List[Change], 
                         table_diffs: List[Dict], summary: Dict,
                         old_pdf_name: str, new_pdf_name: str):
        """
        Main method to generate complete diff PDF
        
        Args:
            chapter_name: Name of compared chapter
            changes: List of text changes
            table_diffs: List of table differences
            summary: Summary statistics
            old_pdf_name: Original PDF filename
            new_pdf_name: New PDF filename
        """
        # Create summary page
        self.create_summary_page(chapter_name, summary, old_pdf_name, new_pdf_name)
        
        # Add detailed changes
        self.add_changes_detail(changes)
        
        # Add table changes if any
        if table_diffs:
            self.story.append(PageBreak())
            self.add_table_changes(table_diffs)
        
        # Build PDF
        self.build()
