# Quick Start Guide - PDF Diff Platform

## 🚀 Getting Started in 3 Steps

### Step 1: Install Dependencies
```bash
cd /Users/achanandhi/Documents/pdf-diff
pip3 install -r requirements.txt
```

### Step 2: Start the Server
```bash
python3 -m uvicorn main:app --reload --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Application startup complete.
```

### Step 3: Open Web Interface
Open your browser and navigate to:
```
http://localhost:8000
```

---

## 📝 Usage Example

### Using the Web Interface

1. **Upload Old PDF**: Drag and drop your original PDF into the first upload zone
2. **Upload New PDF**: Drag and drop your updated PDF into the second upload zone  
3. **Enter Chapter Name**: Type the exact chapter name (e.g., "Chapter 1: Safety Guidelines")
   - Case-insensitive matching
   - Works with bookmarks or pattern detection
4. **Click Compare**: Wait 5-30 seconds for processing
5. **View Results**: See statistics dashboard with:
   - Total changes
   - Additions (green)
   - Deletions (red)
   - Modifications (yellow)
6. **Download Report**: Click download to get annotated PDF

### Using the API

```bash
# Compare PDFs
curl -X POST "http://localhost:8000/api/compare" \
  -F "old_pdf=@path/to/old.pdf" \
  -F "new_pdf=@path/to/new.pdf" \
  -F "chapter_name=Chapter 1"

# Response
{
  "job_id": "uuid",
  "status": "completed",
  "summary": {
    "total_changes": 10,
    "additions": 5,
    "deletions": 2,
    "modifications": 3
  },
  "download_url": "/api/download/uuid"
}

# Download result
curl "http://localhost:8000/api/download/uuid" -o diff_report.pdf
```

---

## 🧪 Test with Sample Files

Sample PDFs are included for testing:

```bash
cd /Users/achanandhi/Documents/pdf-diff

# Generate fresh samples
python3 create_samples.py

# Test via API
curl -X POST "http://localhost:8000/api/compare" \
  -F "old_pdf=@sample_old.pdf" \
  -F "new_pdf=@sample_new.pdf" \
  -F "chapter_name=Chapter 1: Safety Guidelines"
```

**Expected result:** 8 changes detected (6 additions, 2 modifications)

---

## ❓ Troubleshooting

### Chapter Not Found

**Error:**
```json
{"detail": "Chapter 'X' not found. Available chapters: ['A', 'B']"}
```

**Solutions:**
1. Check the exact chapter name spelling
2. Try names from the "Available chapters" list
3. Verify PDFs have bookmarks (or rely on pattern matching)
4. Use case-insensitive matching

### No Changes Detected

**If you expect changes but see 0:**
1. Verify you're comparing different PDFs
2. Check that chapter exists in both files
3. Ensure chapter ranges are correct
4. Look for encoding differences

### Server Won't Start

**Common issues:**
- Port 8000 already in use: `lsof -ti:8000 | xargs kill -9`
- Missing dependencies: `pip3 install -r requirements.txt`
- Python version: Requires Python 3.8+

---

## 📚 Documentation

- **Full Documentation**: [README.md](file:///Users/achanandhi/Documents/pdf-diff/README.md)
- **Implementation Details**: [walkthrough.md](file:///Users/achanandhi/.gemini/antigravity/brain/628dcd9c-38a5-4017-9271-c582285b177b/walkthrough.md)
- **API Endpoints**: See README.md

---

## 🎯 Common Use Cases

### Monthly Update Reports
```bash
# Compare monthly automotive manual updates
curl -X POST "http://localhost:8000/api/compare" \
  -F "old_pdf=@manual_v1.0.pdf" \
  -F "new_pdf=@manual_v1.1.pdf" \
  -F "chapter_name=Safety Guidelines"
```

### Batch Processing
```bash
# Compare multiple chapters (loop)
for chapter in "Chapter 1" "Chapter 2" "Chapter 3"; do
  curl -X POST "http://localhost:8000/api/compare" \
    -F "old_pdf=@old.pdf" \
    -F "new_pdf=@new.pdf" \
    -F "chapter_name=$chapter"
done
```

---

## 💡 Tips

1. **Chapter Names**: Use exact names from your PDF's table of contents
2. **File Size**: Keep chapters under 100 pages for best performance
3. **Format**: Works best with text-based PDFs (not scanned images)
4. **Tables**: Complex merged cells may show as separate changes
5. **Bookmarks**: Adding bookmarks to PDFs improves chapter detection

---

## 🔧 Configuration

Edit `config.py` to customize:
- Max file size limit
- Upload/output directories
- Diff highlight colors
- Chapter detection keywords


---

**Happy diffing!** 🎉
