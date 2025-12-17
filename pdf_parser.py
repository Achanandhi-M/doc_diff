"""
PDF Parser Module - Handles PDF text extraction, table detection, and chapter extraction
"""
import fitz  # PyMuPDF
import pdfplumber
from typing import Dict, List, Tuple, Optional
import re
from config import CHAPTER_KEYWORDS, HEADING_FONT_SIZE_THRESHOLD
try:
    import pytesseract
    from PIL import Image
    import io
    OCR_AVAILABLE = True
except ImportError as e:
    OCR_AVAILABLE = False
    print(f"DEBUG: OCR library import failed: {str(e)}")
    print("DEBUG: pytesseract or Pillow not installed, OCR disabled")


class PDFParser:
    """Parse PDF files to extract text, tables, and chapters"""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.fitz_doc = fitz.open(pdf_path)
        self.plumber_pdf = pdfplumber.open(pdf_path)
        
    def __del__(self):
        """Clean up resources"""
        if hasattr(self, 'fitz_doc'):
            self.fitz_doc.close()
        if hasattr(self, 'plumber_pdf'):
            self.plumber_pdf.close()
            
    def get_total_pages(self) -> int:
        """Get total number of pages in PDF"""
        return len(self.fitz_doc)
    
    def _extract_text_ocr(self, page_num: int) -> List[Dict]:
        """
        Extract text from a page using OCR (Tesseract)
        """
        if not OCR_AVAILABLE:
            return []
            
        print(f"DEBUG: Performing OCR on page {page_num}...")
        try:
            page = self.fitz_doc[page_num]
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2)) # 2x zoom for better OCR
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))
            
            # Get data including boxes
            # pytesseract.image_to_data returns dict with 'text', 'line_num', etc.
            data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT)
            
            lines = []
            current_line_num = 0
            current_line_text = []
            
            # Group by block/line numbers from tesseract
            n_boxes = len(data['text'])
            last_line_id = -1
            
            ocr_lines = []
            
            for i in range(n_boxes):
                if int(data['conf'][i]) > 0 and data['text'][i].strip():
                    # Check if new line
                    line_id = (data['block_num'][i], data['line_num'][i])
                    
                    if line_id != last_line_id and current_line_text:
                        # Flush previous line
                        full_text = " ".join(current_line_text)
                        if full_text.strip():
                            ocr_lines.append({
                                "line_num": 0, # Will be set by caller
                                "text": full_text,
                                "page": page_num,
                                "bbox": [0,0,0,0], # Placeholder
                                "source": "ocr"
                            })
                        current_line_text = []
                    
                    current_line_text.append(data['text'][i])
                    last_line_id = line_id
            
            # Flush last line
            if current_line_text:
                full_text = " ".join(current_line_text)
                if full_text.strip():
                    ocr_lines.append({
                        "line_num": 0,
                        "text": full_text,
                        "page": page_num,
                        "bbox": [0,0,0,0],
                        "source": "ocr"
                    })
            
            return ocr_lines
            
        except Exception as e:
            print(f"DEBUG: OCR failed on page {page_num}: {e}")
            return []

    def extract_text_with_lines(self, start_page: int, end_page: int) -> List[Dict]:
        """
        Extract text line by line with position information
        Automatically falls back to OCR if page has no text
        Returns: List of dicts with {line_num, text, page, bbox}
        """
        lines = []
        line_counter = 1
        
        for page_num in range(start_page, end_page + 1):
            page_lines = []
            page = self.fitz_doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            exclude_images = True
            
            has_native_text = False
            for block in blocks:
                if block.get("type") == 0:  # Text block
                    for line in block.get("lines", []):
                        # Concatenate all spans in the line
                        text = " ".join([span.get("text", "") for span in line.get("spans", [])])
                        text = text.strip()
                        
                        if text:  # Only non-empty lines
                            has_native_text = True
                            page_lines.append({
                                "line_num": line_counter,
                                "text": text,
                                "page": page_num,
                                "bbox": line.get("bbox", [0, 0, 0, 0])
                            })
                            # line_counter managed in outer loop
            
            # Check for scanned page
            if not has_native_text or len(page_lines) < 3: # Arbitrary threshold
                print(f"DEBUG: Low text content on page {page_num}, attempting OCR...")
                ocr_result = self._extract_text_ocr(page_num)
                if ocr_result:
                    page_lines = ocr_result
            
            # Add valid lines to main list
            for pl in page_lines:
                pl['line_num'] = line_counter
                lines.append(pl)
                line_counter += 1
        
        return lines
            
    def get_total_pages(self) -> int:
        """Get total number of pages in PDF"""
        return len(self.fitz_doc)
    
    def get_toc(self) -> List[Tuple[int, str, int]]:
        """
        Extract table of contents from PDF bookmarks
        Returns: List of (level, title, page_number)
        """
        toc = self.fitz_doc.get_toc()
        return toc
    
    def find_chapters_by_bookmarks(self) -> Dict[str, Tuple[int, int]]:
        """
        Find chapters using PDF bookmarks/outline
        Returns: Dict of {chapter_name: (start_page, end_page)}
        """
        toc = self.get_toc()
        if not toc:
            return {}
        
        chapters = {}
        total_pages = len(self.fitz_doc)
        
        # Filter for top-level chapters (usually level 1)
        chapter_entries = [entry for entry in toc if entry[0] == 1]
        
        for i, (level, title, page) in enumerate(chapter_entries):
            start_page = page - 1  # Convert to 0-indexed
            
            # End page is the start of next chapter or last page
            if i + 1 < len(chapter_entries):
                end_page = chapter_entries[i + 1][2] - 2  # Exclusive end
            else:
                end_page = total_pages - 1
            
            chapters[title.strip()] = (start_page, end_page)
        
        return chapters
    
    def find_chapters_by_patterns(self) -> Dict[str, Tuple[int, int]]:
        """
        Find chapters by detecting heading patterns (font size, keywords)
        Returns: Dict of {chapter_name: (start_page, end_page)}
        """
        chapters = {}
        total_pages = len(self.fitz_doc)
        chapter_starts = []  # List of (page_num, chapter_name)
        
        # Get average font size across document
        avg_font_size = self._get_average_font_size()
        
        for page_num in range(total_pages):
            page = self.fitz_doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if block.get("type") == 0:  # Text block
                    for line in block.get("lines", []):
                        for span in line.get("spans", []):
                            text = span.get("text", "").strip()
                            font_size = span.get("size", 0)
                            
                            # Check if this looks like a chapter heading
                            if (font_size > avg_font_size + HEADING_FONT_SIZE_THRESHOLD and
                                any(keyword in text for keyword in CHAPTER_KEYWORDS)):
                                chapter_starts.append((page_num, text))
                                break
        
        # Convert to chapter ranges
        for i, (page_num, chapter_name) in enumerate(chapter_starts):
            if i + 1 < len(chapter_starts):
                end_page = chapter_starts[i + 1][0] - 1
            else:
                end_page = total_pages - 1
            
            chapters[chapter_name] = (page_num, end_page)
        
        return chapters
    
    def _get_average_font_size(self) -> float:
        """Calculate average font size in document (sample first 5 pages)"""
        font_sizes = []
        sample_pages = min(5, len(self.fitz_doc))
        
        for page_num in range(sample_pages):
            page = self.fitz_doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if block.get("type") == 0:
                    for line in block.get("lines", []):
                        for span in line.get("spans", []):
                            font_sizes.append(span.get("size", 0))
        
        return sum(font_sizes) / len(font_sizes) if font_sizes else 12.0
    
    def get_chapter_pages(self, chapter_name: str) -> Optional[Tuple[int, int]]:
        """
        Get page range for a specific chapter
        Tries bookmarks first, then pattern matching, then text search
        """
        # Try bookmarks first
        chapters = self.find_chapters_by_bookmarks()
        
        # Exact match
        if chapter_name in chapters:
            return chapters[chapter_name]
        
        # Case-insensitive match
        for name, pages in chapters.items():
            if name.lower() == chapter_name.lower():
                return pages
        
        # Partial/fuzzy match in bookmarks
        for name, pages in chapters.items():
            if chapter_name.lower() in name.lower() or name.lower() in chapter_name.lower():
                return pages
        
        # Try pattern matching
        chapters = self.find_chapters_by_patterns()
        
        if chapter_name in chapters:
            return chapters[chapter_name]
        
        for name, pages in chapters.items():
            if name.lower() == chapter_name.lower():
                return pages
        
        # Last resort: Search for the text anywhere in the PDF
        return self._find_chapter_by_text_search(chapter_name)
    
    def _find_chapter_by_text_search(self, search_text: str) -> Optional[Tuple[int, int]]:
        """
        Search for chapter by scanning all pages for the text
        Returns page range from where text is found to end of document or next major heading
        """
        total_pages = len(self.fitz_doc)
        
        for page_num in range(total_pages):
            page = self.fitz_doc[page_num]
            text = page.get_text()
            
            # Check if chapter name appears in this page (case-insensitive)
            if search_text.lower() in text.lower():
                # Found it! Now determine the end page
                # Look for next large heading or end of document
                start_page = page_num
                end_page = total_pages - 1  # Default to end of document
                
                # Try to find where this section ends by looking for next heading
                avg_font_size = self._get_average_font_size()
                
                for next_page in range(page_num + 1, total_pages):
                    next_page_obj = self.fitz_doc[next_page]
                    blocks = next_page_obj.get_text("dict")["blocks"]
                    
                    for block in blocks:
                        if block.get("type") == 0:
                            for line in block.get("lines", []):
                                for span in line.get("spans", []):
                                    font_size = span.get("size", 0)
                                    text_content = span.get("text", "").strip()
                                    
                                    # If we find another large heading, that's probably the next chapter
                                    if font_size > avg_font_size + HEADING_FONT_SIZE_THRESHOLD and len(text_content) > 10:
                                        end_page = next_page - 1
                                        return (start_page, end_page)
                
                # If no next heading found, go to end of document
                return (start_page, end_page)
        
        return None
    
    def find_all_headings(self) -> Dict[str, Tuple[int, int]]:
        """
        Find ALL large text headings (no keyword filtering)
        Useful for PDFs with non-standard chapter naming
        """
        chapters = {}
        total_pages = len(self.fitz_doc)
        chapter_starts = []
        
        avg_font_size = self._get_average_font_size()
        
        for page_num in range(total_pages):
            page = self.fitz_doc[page_num]
            blocks = page.get_text("dict")["blocks"]
            
            for block in blocks:
                if block.get("type") == 0:
                    for line in block.get("lines", []):
                        for span in line.get("spans", []):
                            text = span.get("text", "").strip()
                            font_size = span.get("size", 0)
                            
                            # Find ANY large text (no keyword requirement)
                            if (font_size > avg_font_size + HEADING_FONT_SIZE_THRESHOLD and 
                                len(text) > 5):  # At least 5 characters
                                # Avoid duplicates on same page
                                if not chapter_starts or chapter_starts[-1][0] != page_num:
                                    chapter_starts.append((page_num, text))
                                    break
        
        # Convert to chapter ranges
        for i, (page_num, chapter_name) in enumerate(chapter_starts):
            if i + 1 < len(chapter_starts):
                end_page = chapter_starts[i + 1][0] - 1
            else:
                end_page = total_pages - 1
            
            chapters[chapter_name] = (page_num, end_page)
        
        return chapters
    

    
    def extract_tables_fitz(self, start_page: int, end_page: int) -> List[Dict]:
        """
        Extract tables using PyMuPDF's built-in find_tables (v1.23+)
        """
        tables = []
        try:
            for page_num in range(start_page, end_page + 1):
                page = self.fitz_doc[page_num]
                
                # Check if find_tables exists (available in newer PyMuPDF)
                if hasattr(page, "find_tables"):
                    tabs = page.find_tables()
                    for i, tab in enumerate(tabs):
                        # Extract table content as list of lists
                        table_data = tab.extract()
                        
                        # Clean data: Replace None with "" and strip whitespace
                        clean_data = []
                        for row in table_data:
                            clean_row = []
                            for cell in row:
                                val = str(cell) if cell is not None else ""
                                clean_row.append(val.strip())
                            clean_data.append(clean_row)
                        
                        if clean_data:
                            # Log first/last row for debugging
                            if len(clean_data) > 0:
                                print(f"DEBUG: TBL P{page_num}: {len(clean_data)} rows. First: {clean_data[0][:2]}...")
                                # Check for specific user data
                                for r_idx, row in enumerate(clean_data):
                                    row_str = " ".join(row).lower()
                                    if "low pressure fuel" in row_str:
                                        print(f"DEBUG: FOUND TARGET ROW at P{page_num} R{r_idx}: {row}")

                            tables.append({
                                "page": page_num,
                                "table_data": clean_data,
                                "row_count": len(clean_data),
                                "col_count": len(clean_data[0]) if clean_data else 0,
                                "source": "fitz"
                            })
        except Exception as e:
            print(f"DEBUG: PyMuPDF table extraction failed: {e}")
            return []
            
        return tables

    def extract_tables(self, start_page: int, end_page: int) -> List[Dict]:
        """
        Extract tables from specified page range and normalize data.
        Strategy: Try PyMuPDF native tables first, fall back to pdfplumber.
        """
        # Strategy 1: PyMuPDF Native (Better for grids)
        fitz_tables = self.extract_tables_fitz(start_page, end_page)
        if fitz_tables:
            print(f"DEBUG: Found {len(fitz_tables)} tables using PyMuPDF")
            return fitz_tables
            
        print("DEBUG: No tables found with PyMuPDF, falling back to pdfplumber")

        # Strategy 2: pdfplumber (Better for some layouts)
        tables = []
        for page_num in range(start_page, end_page + 1):
            try:
                page = self.plumber_pdf.pages[page_num]
                page_tables = page.extract_tables()
                
                for table in page_tables:
                    if table:
                        # Normalize data
                        clean_data = []
                        for row in table:
                            clean_row = []
                            for cell in row:
                                val = str(cell) if cell is not None else ""
                                clean_row.append(val.strip())
                            clean_data.append(clean_row)

                        tables.append({
                            "page": page_num,
                            "table_data": clean_data,
                            "row_count": len(clean_data),
                            "col_count": len(clean_data[0]) if clean_data else 0,
                            "source": "pdfplumber"
                        })
            except Exception as e:
                print(f"DEBUG: pdfplumber failed on page {page_num}: {str(e)}")
                continue
        
        return tables
    
    def get_all_chapters(self) -> Dict[str, Tuple[int, int]]:
        """
        Get all available chapters in the PDF
        Returns: Dict of {chapter_name: (start_page, end_page)}
        """
        # Try bookmarks first
        chapters = self.find_chapters_by_bookmarks()
        
        if chapters:
            return chapters
        
        # Try pattern matching with keywords
        chapters = self.find_chapters_by_patterns()
        
        if chapters:
            return chapters
        
        # Last resort: Find ALL large headings (no keyword requirement)
        return self.find_all_headings()
