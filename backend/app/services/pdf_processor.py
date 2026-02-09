import os
import hashlib
import json
import pdfplumber
from typing import List, Dict, Optional
from pathlib import Path
import re

# Backend root: app/services/pdf_processor.py -> backend/
_BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent


class PDFProcessor:
    def __init__(self):
        self.manuscripts_dir = str(_BACKEND_ROOT / "manuscripts")
        self.uploads_dir = str(_BACKEND_ROOT / "uploads")
        os.makedirs(self.manuscripts_dir, exist_ok=True)
        os.makedirs(self.uploads_dir, exist_ok=True)
    
    def _generate_id(self, filename: str) -> str:
        """Generate a unique ID for the manuscript"""
        return hashlib.md5(filename.encode()).hexdigest()[:12]
    
    def _extract_sections(self, text: str) -> List[Dict[str, str]]:
        """Extract sections from manuscript text"""
        sections = []
        
        # Common section patterns
        section_patterns = [
            r'^(ABSTRACT|Abstract)\s*$',
            r'^(INTRODUCTION|Introduction)\s*$',
            r'^(METHODS|Methods|METHODOLOGY|Methodology)\s*$',
            r'^(RESULTS|Results)\s*$',
            r'^(DISCUSSION|Discussion)\s*$',
            r'^(CONCLUSION|Conclusions?|CONCLUSIONS)\s*$',
            r'^(REFERENCES|References)\s*$',
        ]
        
        lines = text.split('\n')
        current_section = "Preamble"
        current_content = []
        
        for line in lines:
            line_stripped = line.strip()
            section_found = False
            
            for pattern in section_patterns:
                if re.match(pattern, line_stripped, re.IGNORECASE):
                    if current_content:
                        sections.append({
                            "section": current_section,
                            "content": '\n'.join(current_content),
                            "text": '\n'.join(current_content)
                        })
                    current_section = line_stripped
                    current_content = []
                    section_found = True
                    break
            
            if not section_found:
                current_content.append(line)
        
        # Add remaining content
        if current_content:
            sections.append({
                "section": current_section,
                "content": '\n'.join(current_content),
                "text": '\n'.join(current_content)
            })
        
        return sections
    
    def _extract_tables_figures(self, text: str) -> Dict[str, List[str]]:
        """Extract references to tables and figures"""
        tables = re.findall(r'Table\s+(\d+)', text, re.IGNORECASE)
        figures = re.findall(r'Figure\s+(\d+)', text, re.IGNORECASE)
        
        return {
            "tables": list(set(tables)),
            "figures": list(set(figures))
        }
    
    async def process_pdf(self, file_path: str, filename: str, manuscript_id: Optional[str] = None) -> str:
        """Process PDF and extract text chunks. If manuscript_id is provided, use it; else generate from filename."""
        try:
            if manuscript_id is None:
                manuscript_id = self._generate_id(filename)
            manuscript_dir = os.path.join(self.manuscripts_dir, manuscript_id)
            os.makedirs(manuscript_dir, exist_ok=True)
            
            # Extract text from PDF with error handling
            full_text = ""
            page_count = 0
            try:
                with pdfplumber.open(file_path) as pdf:
                    page_count = len(pdf.pages)
                    if page_count == 0:
                        raise ValueError("PDF has no pages")
                    
                    for i, page in enumerate(pdf.pages):
                        try:
                            page_text = page.extract_text()
                            if page_text:
                                full_text += page_text + "\n"
                        except Exception as page_error:
                            # Continue processing other pages if one fails
                            print(f"Warning: Could not extract text from page {i+1}: {str(page_error)}")
                            continue
            except Exception as pdf_error:
                raise ValueError(f"Failed to read PDF file: {str(pdf_error)}")
            
            if not full_text or len(full_text.strip()) == 0:
                raise ValueError("PDF file contains no extractable text. The file may be image-based or corrupted.")
            
            # Extract sections
            sections = self._extract_sections(full_text)
            
            if not sections:
                # If no sections found, create a single section with all content
                sections = [{
                    "section": "Full Document",
                    "content": full_text,
                    "text": full_text
                }]
            
            # Extract tables/figures
            tables_figures = self._extract_tables_figures(full_text)
            
            # Create chunks (by section, with metadata)
            chunks = []
            for i, section in enumerate(sections):
                # Limit chunk size to avoid memory issues
                content = section.get("content", section.get("text", ""))
                if len(content) > 10000:  # Limit to 10k chars per chunk
                    content = content[:10000] + "... [truncated]"
                
                chunk = {
                    "chunk_id": f"{manuscript_id}_chunk_{i}",
                    "section": section.get("section", "Unknown"),
                    "content": content,
                    "text": content,
                    "chunk_index": i,
                    "manuscript_id": manuscript_id
                }
                chunks.append(chunk)
            
            if not chunks:
                raise ValueError("No content could be extracted from the PDF")
            
            # Save chunks
            chunks_file = os.path.join(manuscript_dir, "chunks.json")
            with open(chunks_file, 'w', encoding='utf-8') as f:
                json.dump({
                    "manuscript_id": manuscript_id,
                    "filename": filename,
                    "chunks": chunks,
                    "tables": tables_figures["tables"],
                    "figures": tables_figures["figures"],
                    "full_text": full_text[:5000] if len(full_text) > 5000 else full_text,  # Store first 5000 chars for context
                    "page_count": page_count,
                    "total_chars": len(full_text)
                }, f, indent=2, ensure_ascii=False)
            
            return manuscript_id
        except Exception as e:
            raise Exception(f"PDF processing failed: {str(e)}")
    
    def get_chunks(self, manuscript_id: str) -> List[Dict]:
        """Get chunks for a manuscript"""
        manuscript_dir = os.path.join(self.manuscripts_dir, manuscript_id)
        chunks_file = os.path.join(manuscript_dir, "chunks.json")
        
        if not os.path.exists(chunks_file):
            return []
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get("chunks", [])
    
    def get_metadata(self, manuscript_id: str) -> Optional[Dict]:
        """Get metadata for a manuscript"""
        manuscript_dir = os.path.join(self.manuscripts_dir, manuscript_id)
        chunks_file = os.path.join(manuscript_dir, "chunks.json")
        
        if not os.path.exists(chunks_file):
            return None
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return {
                "manuscript_id": manuscript_id,
                "filename": data.get("filename"),
                "tables": data.get("tables", []),
                "figures": data.get("figures", []),
                "chunk_count": len(data.get("chunks", []))
            }
    
    def list_manuscripts(self) -> List[Dict]:
        """List all processed manuscripts"""
        manuscripts = []
        if not os.path.exists(self.manuscripts_dir):
            return manuscripts
        
        for name in os.listdir(self.manuscripts_dir):
            path = os.path.join(self.manuscripts_dir, name)
            if not os.path.isdir(path):
                continue
            metadata = self.get_metadata(name)
            if metadata:
                manuscripts.append(metadata)
        
        return manuscripts
