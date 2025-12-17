"""
Diff Engine Module - Compares PDF content and generates diff reports
"""
from typing import List, Dict, Tuple
import difflib
from dataclasses import dataclass


@dataclass
class Change:
    """Represents a single change in the diff"""
    change_type: str  # 'add', 'delete', 'modify'
    old_line_num: int
    new_line_num: int
    old_text: str
    new_text: str
    page_old: int
    page_new: int


class DiffEngine:
    """Compare two sets of PDF content and generate detailed diff reports"""
    
    def __init__(self):
        self.changes = []
    
    def compare_text_lines(self, old_lines: List[Dict], new_lines: List[Dict]) -> List[Change]:
        """
        Compare two lists of text lines and identify changes
        
        Args:
            old_lines: Lines from old PDF
            new_lines: Lines from new PDF
        
        Returns:
            List of Change objects
        """
        changes = []
        
        # Extract just the text for difflib
        old_texts = [line['text'] for line in old_lines]
        new_texts = [line['text'] for line in new_lines]
        
        # Use SequenceMatcher for intelligent diff
        matcher = difflib.SequenceMatcher(None, old_texts, new_texts)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                # No change
                continue
            
            elif tag == 'delete':
                # Lines deleted from old
                for i in range(i1, i2):
                    changes.append(Change(
                        change_type='delete',
                        old_line_num=old_lines[i]['line_num'],
                        new_line_num=-1,
                        old_text=old_lines[i]['text'],
                        new_text='',
                        page_old=old_lines[i]['page'],
                        page_new=-1
                    ))
            
            elif tag == 'insert':
                # Lines added to new
                for j in range(j1, j2):
                    changes.append(Change(
                        change_type='add',
                        old_line_num=-1,
                        new_line_num=new_lines[j]['line_num'],
                        old_text='',
                        new_text=new_lines[j]['text'],
                        page_old=-1,
                        page_new=new_lines[j]['page']
                    ))
            
            elif tag == 'replace':
                # Lines modified (replaced)
                # Map old to new lines
                for idx, i in enumerate(range(i1, i2)):
                    j = j1 + idx if j1 + idx < j2 else j2 - 1
                    
                    changes.append(Change(
                        change_type='modify',
                        old_line_num=old_lines[i]['line_num'],
                        new_line_num=new_lines[j]['line_num'] if j < len(new_lines) else -1,
                        old_text=old_lines[i]['text'],
                        new_text=new_lines[j]['text'] if j < len(new_lines) else '',
                        page_old=old_lines[i]['page'],
                        page_new=new_lines[j]['page'] if j < len(new_lines) else -1
                    ))
                
                # Handle extra new lines if replacement adds more lines
                if j2 - j1 > i2 - i1:
                    for j in range(j1 + (i2 - i1), j2):
                        changes.append(Change(
                            change_type='add',
                            old_line_num=-1,
                            new_line_num=new_lines[j]['line_num'],
                            old_text='',
                            new_text=new_lines[j]['text'],
                            page_old=-1,
                            page_new=new_lines[j]['page']
                        ))
        
        self.changes = changes
        return changes
    
    def compare_tables(self, old_tables: List[Dict], new_tables: List[Dict]) -> List[Dict]:
        """
        Compare tables between two PDFs
        
        Returns: List of table differences
        """
        table_diffs = []
        table_changes_for_summary = []  # Track changes for summary
        
        # Simple comparison: check if table count changed
        if len(old_tables) != len(new_tables):
            table_diffs.append({
                "type": "table_count_change",
                "old_count": len(old_tables),
                "new_count": len(new_tables),
                "message": f"Table count changed: {len(old_tables)} → {len(new_tables)}"
            })
        
        # Intelligent Table Matching
        # Instead of index-based matching, try to align tables by Header (first row)
        
        # Track used old tables
        used_old_indices = set()
        
        # Process NEW tables
        for new_idx, new_table in enumerate(new_tables):
            new_header = tuple(new_table['table_data'][0]) if new_table['table_data'] else None
            
            # Find best match in unused old tables
            match_idx = -1
            best_score = 0
            
            # Try to find exact header match first
            for old_idx, old_table in enumerate(old_tables):
                if old_idx in used_old_indices:
                    continue
                
                old_header = tuple(old_table['table_data'][0]) if old_table['table_data'] else None
                
                # Header Match
                if new_header and old_header and new_header == old_header:
                    match_idx = old_idx
                    break
                
                # Fallback: Content overlap (Jaccard)
                # This helps if header changed slightly
                # Not implemented for speed, relying on header or index fallback below
            
            # If no header match found, fallback to index if available and reasonable
            if match_idx == -1:
                # Fallback: logical next index if unused
                # This assumes tables are mostly in order
                candidate_idx = new_idx
                if (candidate_idx < len(old_tables) and 
                    candidate_idx not in used_old_indices):
                    match_idx = candidate_idx
            
            if match_idx != -1:
                used_old_indices.add(match_idx)
                old_table = old_tables[match_idx]
                
                # Perform Diff on Matched Table pair
                old_data = old_table['table_data']
                new_data = new_table['table_data']
                
                old_rows = [tuple(str(cell or "").strip() for cell in row) for row in old_data]
                new_rows = [tuple(str(cell or "").strip() for cell in row) for row in new_data]
                
                matcher = difflib.SequenceMatcher(None, old_rows, new_rows)
                cell_changes = []
                
                for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                    if tag == 'equal':
                        continue
                        
                    elif tag == 'delete':
                        for r in range(i1, i2):
                            row_content = " | ".join(old_rows[r])
                            cell_changes.append({
                                "type": "row_delete",
                                "row": r,
                                "content": row_content,
                                "old_value": row_content,
                                "new_value": "(Deleted Row)"
                            })
                            table_changes_for_summary.append(Change(
                                change_type='delete', old_line_num=-1, new_line_num=-1,
                                old_text=f"Table {match_idx+1} Row {r+1} Deleted: {row_content}",
                                new_text="",
                                page_old=old_table.get('page', 0), page_new=new_table.get('page', 0)
                            ))

                    elif tag == 'insert':
                        for r in range(j1, j2):
                            row_content = " | ".join(new_rows[r])
                            cell_changes.append({
                                "type": "row_insert",
                                "row": r,
                                "content": row_content,
                                "old_value": "(New Row)",
                                "new_value": row_content
                            })
                            table_changes_for_summary.append(Change(
                                change_type='add', old_line_num=-1, new_line_num=-1,
                                old_text="",
                                new_text=f"Table {match_idx+1} Row {r+1} Added: {row_content}",
                                page_old=old_table.get('page', 0), page_new=new_table.get('page', 0)
                            ))

                    elif tag == 'replace':
                        for r_offset in range(min(i2-i1, j2-j1)):
                            old_r = i1 + r_offset
                            new_r = j1 + r_offset
                            row_old = old_data[old_r]
                            row_new = new_data[new_r]
                            for c in range(min(len(row_old), len(row_new))):
                                old_cell = str(row_old[c] or "").strip()
                                new_cell = str(row_new[c] or "").strip()
                                if old_cell != new_cell:
                                    cell_changes.append({
                                        "type": "cell_modify",
                                        "row": new_r,
                                        "col": c,
                                        "old_value": old_cell,
                                        "new_value": new_cell
                                    })
                                    table_changes_for_summary.append(Change(
                                        change_type='modify', old_line_num=-1, new_line_num=-1,
                                        old_text=f"Table {match_idx+1} [R{old_r+1}, C{c+1}]: {old_cell}",
                                        new_text=f"Table {match_idx+1} [R{new_r+1}, C{c+1}]: {new_cell}",
                                        page_old=old_table.get('page', 0), page_new=new_table.get('page', 0)
                                    ))
                
                if cell_changes:
                    table_diffs.append({
                        "type": "table_content_change",
                        "table_index": match_idx,
                        "page": new_table.get('page', 0),
                        "changes": cell_changes,
                        "change_count": len(cell_changes),
                        "message": f"Table {match_idx+1} has {len(cell_changes)} changes"
                    })
            else:
                # New Table (No match found) -> Treat as all rows inserted
                new_rows = new_table['table_data']
                cell_changes = []
                for r_idx, row in enumerate(new_rows):
                    row_content = " | ".join([str(c) for c in row])
                    cell_changes.append({
                        "type": "row_insert",
                        "row": r_idx,
                        "content": row_content,
                        "old_value": "(New Table)",
                        "new_value": row_content
                    })
                    table_changes_for_summary.append(Change(
                        change_type='add', old_line_num=-1, new_line_num=-1,
                        old_text="", new_text=f"New Table Added: {row_content}",
                        page_old=-1, page_new=new_table.get('page', 0)
                    ))
                
                table_diffs.append({
                    "type": "table_content_change",
                    "table_index": new_idx,
                    "page": new_table.get('page', 0),
                    "changes": cell_changes,
                    "change_count": len(cell_changes),
                    "message": f"New Table Added at Page {new_table.get('page', 0)}"
                })

        # Process Missing Old Tables (Deleted)
        for old_idx, old_table in enumerate(old_tables):
            if old_idx not in used_old_indices:
                # Table Deleted -> Treat as all rows deleted
                old_rows = old_table['table_data']
                cell_changes = []
                for r_idx, row in enumerate(old_rows):
                    row_content = " | ".join([str(c) for c in row])
                    cell_changes.append({
                        "type": "row_delete",
                        "row": r_idx,
                        "content": row_content,
                        "old_value": row_content,
                        "new_value": "(Deleted Table)"
                    })
                    table_changes_for_summary.append(Change(
                        change_type='delete', old_line_num=-1, new_line_num=-1,
                        old_text=f"Table Deleted: {row_content}", new_text="",
                        page_old=old_table.get('page', 0), page_new=-1
                    ))
                
                table_diffs.append({
                    "type": "table_content_change",
                    "table_index": old_idx,
                    "page": old_table.get('page', 0),
                    "changes": cell_changes,
                    "change_count": len(cell_changes),
                    "message": f"Table Deleted at Page {old_table.get('page', 0)}"
                })
        
        self.changes.extend(table_changes_for_summary)
        return table_diffs
    
    def generate_summary(self, table_diffs: List[Dict] = None) -> Dict:
        """
        Generate a summary of all changes including table changes
        
        Args:
            table_diffs: Optional table differences to include in summary
        
        Returns: Dict with change statistics
        """
        if not self.changes and not table_diffs:
            return {
                "total_changes": 0,
                "additions": 0,
                "deletions": 0,
                "modifications": 0,
                "table_changes": 0
            }
        
        additions = len([c for c in self.changes if c.change_type == 'add'])
        deletions = len([c for c in self.changes if c.change_type == 'delete'])
        modifications = len([c for c in self.changes if c.change_type == 'modify'])
        
        # Count table cell changes
        table_cell_changes = 0
        if table_diffs:
            for diff in table_diffs:
                if diff['type'] == 'table_content_change':
                    table_cell_changes += diff.get('change_count', len(diff.get('changes', [])))
        
        return {
            "total_changes": len(self.changes),
            "additions": additions,
            "deletions": deletions,
            "modifications": modifications,
            "table_changes": table_cell_changes
        }
    
    def get_unified_diff(self, old_lines: List[Dict], new_lines: List[Dict]) -> str:
        """
        Generate a unified diff string (like git diff)
        
        Returns: Unified diff string
        """
        old_texts = [line['text'] for line in old_lines]
        new_texts = [line['text'] for line in new_lines]
        
        diff = difflib.unified_diff(
            old_texts,
            new_texts,
            fromfile='Old PDF',
            tofile='New PDF',
            lineterm=''
        )
        
        return '\n'.join(diff)
