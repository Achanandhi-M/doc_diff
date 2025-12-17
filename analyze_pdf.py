#!/usr/bin/env python3
"""
Diagnostic tool to analyze PDF chapters
Usage: python3 analyze_pdf.py your_file.pdf
"""
import sys
from pdf_parser import PDFParser

def analyze_pdf(pdf_path):
    print(f"\n📄 Analyzing: {pdf_path}")
    print("=" * 60)
    
    parser = PDFParser(pdf_path)
    
    # 1. Check bookmarks
    print("\n1️⃣ PDF Bookmarks/TOC:")
    print("-" * 60)
    toc = parser.get_toc()
    if toc:
        for level, title, page in toc[:20]:  # Show first 20
            indent = "  " * (level - 1)
            print(f"  {indent}[Page {page}] {title}")
        if len(toc) > 20:
            print(f"  ... and {len(toc) - 20} more")
    else:
        print("  ❌ No bookmarks found")
    
    # 2. Chapter detection via bookmarks
    print("\n2️⃣ Chapters from Bookmarks:")
    print("-" * 60)
    bookmark_chapters = parser.find_chapters_by_bookmarks()
    if bookmark_chapters:
        for name, (start, end) in bookmark_chapters.items():
            print(f"  📖 '{name}' (pages {start+1}-{end+1})")
    else:
        print("  ❌ No chapters detected from bookmarks")
    
    # 3. Pattern-based detection
    print("\n3️⃣ Chapters from Pattern Matching (with keywords):")
    print("-" * 60)
    pattern_chapters = parser.find_chapters_by_patterns()
    if pattern_chapters:
        for name, (start, end) in pattern_chapters.items():
            print(f"  📖 '{name}' (pages {start+1}-{end+1})")
    else:
        print("  ❌ No chapters detected via patterns")
    
    # 4. All headings (no keyword filter)
    print("\n4️⃣ All Large Headings (no keyword filter):")
    print("-" * 60)
    all_headings = parser.find_all_headings()
    if all_headings:
        for name, (start, end) in list(all_headings.items())[:20]:
            # Truncate long names
            display_name = name if len(name) <= 60 else name[:57] + "..."
            print(f"  📖 '{display_name}' (pages {start+1}-{end+1})")
        if len(all_headings) > 20:
            print(f"  ... and {len(all_headings) - 20} more headings")
    else:
        print("  ❌ No large headings detected")
    
    # 5. Test specific chapter search
    print("\n5️⃣ Search for Specific Chapter:")
    print("-" * 60)
    test_name = input("  Enter chapter name to search (or press Enter to skip): ").strip()
    if test_name:
        result = parser.get_chapter_pages(test_name)
        if result:
            start, end = result
            print(f"  ✅ Found: pages {start+1} to {end+1}")
            
            # Show first few lines
            lines = parser.extract_text_with_lines(start, min(start + 1, end))
            print(f"\n  First few lines:")
            for line in lines[:10]:
                print(f"    {line['line_num']}: {line['text'][:80]}")
        else:
            print(f"  ❌ Chapter '{test_name}' not found")
    
    print("\n" + "=" * 60)
    print("✅ Analysis complete!\n")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 analyze_pdf.py your_file.pdf")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    analyze_pdf(pdf_path)
