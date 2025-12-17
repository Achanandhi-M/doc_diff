# PDF Diff Platform

A comprehensive platform for comparing PDF documents and tracking changes in automotive industry documentation. The system detects additions, deletions, and modifications at the line level within specific chapters.

## Features

- ✅ **Dual PDF Upload**: Compare old and new versions of PDF documents
- ✅ **Chapter-Specific Comparison**: Focus on specific chapters for targeted analysis
- ✅ **Intelligent Chapter Detection**: Automatic detection via bookmarks or pattern matching
- ✅ **Text & Table Support**: Handles both text content and table structures
- ✅ **Line-Level Diff**: Precise tracking with line numbers
- ✅ **Color-Coded Output**: Visual PDF report with green (additions), red (deletions), and yellow (modifications)
- ✅ **Modern Web Interface**: Drag-and-drop file upload with responsive design
- ✅ **FastAPI Backend**: Fast, async Python backend
- ✅ **RESTful API**: Clean API for integration

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Setup

1. **Clone or navigate to the project directory**:
   ```bash
   cd /Users/achanandhi/Documents/pdf-diff
   ```

2. **Create a virtual environment** (recommended):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### Starting the Server

Run the FastAPI server:

```bash
uvicorn main:app --reload --port 8000
```

The application will be available at `http://localhost:8000`

### Using the Web Interface

1. **Open your browser** and navigate to `http://localhost:8000`

2. **Upload PDFs**:
   - Drag and drop or browse for the **Original PDF** (old version)
   - Drag and drop or browse for the **Updated PDF** (new version)

3. **Enter Chapter Name**:
   - Type the chapter name exactly as it appears in the PDF
   - The system will use case-insensitive matching

4. **Compare**:
   - Click the "Compare Documents" button
   - Wait for processing (usually 5-30 seconds depending on PDF size)

5. **Download Results**:
   - View the summary statistics
   - Download the annotated PDF report with highlighted changes

### API Endpoints

#### Compare PDFs
```http
POST /api/compare
Content-Type: multipart/form-data

Parameters:
  - old_pdf: PDF file (old version)
  - new_pdf: PDF file (new version)
  - chapter_name: string (chapter to compare)

Response:
{
  "job_id": "uuid",
  "status": "completed",
  "summary": {
    "total_changes": 15,
    "additions": 6,
    "deletions": 3,
    "modifications": 6
  },
  "download_url": "/api/download/{job_id}"
}
```

#### Download Result
```http
GET /api/download/{job_id}

Response: PDF file
```

#### Get Job Status
```http
GET /api/status/{job_id}

Response:
{
  "status": "completed",
  "chapter_name": "Chapter 1",
  "summary": {...}
}
```

## How It Works

### 1. Chapter Detection

The system uses multiple strategies to detect chapters:

- **Primary**: PDF bookmarks/table of contents (most reliable)
- **Secondary**: Pattern matching based on font size and keywords
- **Fallback**: User can specify page ranges manually (future enhancement)

### 2. Content Extraction

- **Text**: Extracted line-by-line with position information using PyMuPDF
- **Tables**: Detected and extracted using pdfplumber
- Preserves line numbers and page references

### 3. Diff Algorithm

- Uses Python's `difflib.SequenceMatcher` for intelligent comparison
- Identifies:
  - **Additions**: Lines present in new PDF but not in old
  - **Deletions**: Lines present in old PDF but not in new
  - **Modifications**: Lines that changed between versions
- Tables are compared structurally and cell-by-cell

### 4. Output Generation

- Creates annotated PDF using ReportLab
- Includes:
  - Summary page with statistics
  - Detailed change list with line numbers
  - Color-coded highlights
  - Table change report

## Project Structure

```
pdf-diff/
├── main.py              # FastAPI application
├── pdf_parser.py        # PDF parsing and chapter extraction
├── diff_engine.py       # Comparison logic
├── pdf_generator.py     # Output PDF generation
├── config.py            # Configuration settings
├── requirements.txt     # Python dependencies
├── README.md           # This file
├── static/             # Frontend files
│   ├── index.html      # Web interface
│   ├── styles.css      # Styling
│   └── script.js       # Frontend logic
├── uploads/            # Temporary uploaded PDFs
└── outputs/            # Generated diff PDFs
```

## Configuration

Edit `config.py` to customize:

- **File size limits**: Default 50 MB
- **Upload/output directories**: Customize storage locations
- **Diff colors**: Adjust highlight colors
- **Chapter keywords**: Add industry-specific terms
- **Font size thresholds**: Tune heading detection

## Troubleshooting

### Chapter Not Found

If the system can't find a chapter:

1. Check the exact chapter name in the PDF
2. Try variations (with/without numbers, punctuation)
3. Verify the PDF has bookmarks (check in PDF reader)
4. Look at the error message for available chapter names

### No Changes Detected

Possible causes:

- Chapter content is identical in both PDFs
- Different chapter ranges in old vs new PDF
- Text encoding issues

### Large File Processing

For very large PDFs (100+ pages):

- Increase the file size limit in `config.py`
- Consider splitting into smaller chapters
- Allow more processing time (up to 2 minutes)

## Performance

- **Small PDFs** (< 10 pages): ~2-5 seconds
- **Medium PDFs** (10-50 pages): ~5-15 seconds
- **Large PDFs** (50-200 pages): ~15-60 seconds

Performance depends on:
- PDF complexity (images, graphics)
- Number of tables
- Chapter size

## Future Enhancements

- [ ] OCR support for scanned PDFs (Tesseract integration)
- [ ] Batch comparison (multiple chapters at once)
- [ ] Side-by-side visual diff viewer
- [ ] Export to Word/HTML formats
- [ ] Database storage for comparison history
- [ ] User authentication and team collaboration
- [ ] API rate limiting and quotas
- [ ] Docker containerization

## Technology Stack

- **Backend**: FastAPI (Python)
- **PDF Parsing**: PyMuPDF (fitz), pdfplumber
- **Diff Algorithm**: difflib (Python standard library)
- **PDF Generation**: ReportLab
- **Frontend**: HTML5, CSS3, Vanilla JavaScript
- **Server**: Uvicorn (ASGI)


---

**Built with ❤️ for automotive documentation management**
