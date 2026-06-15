"""Clause-aware chunking for legal documents."""

import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class LegalChunk:
    """Represents a chunk of legal text with metadata."""
    content: str
    chunk_index: int
    metadata: Dict[str, Any]
    chunk_type: str  # clause, section, article, subsection, paragraph


class LegalChunker:
    """Clause-aware chunker for legal documents."""
    
    # Legal document patterns
    SECTION_PATTERNS = [
        r'^\s*Section\s+\d+[A-Za-z]*\.?',  # Section 1, Section 1A
        r'^\s*§\s*\d+[A-Za-z]*\.?',  # § 1, § 1A
        r'^\s*Article\s+\d+[A-Za-z]*\.?',  # Article 1
        r'^\s*Chapter\s+\d+[A-Za-z]*\.?',  # Chapter 1
        r'^\s*Part\s+\d+[A-Za-z]*\.?',  # Part 1
        r'^\s*\d+\.\s+',  # 1. (numbered)
        r'^\s*\([a-z]\)\s+',  # (a) lettered
        r'^\s*\([ivx]+\)\s+',  # (i) roman numeral
    ]
    
    CLAUSE_PATTERNS = [
        r'(?i)\bwhereas\b',  # Whereas clauses
        r'(?i)\bprovided that\b',  # Provided that clauses
        r'(?i)\bnotwithstanding\b',  # Notwithstanding clauses
        r'(?i)\bsubject to\b',  # Subject to clauses
        r'(?i)\bexcept as otherwise provided\b',  # Exception clauses
    ]
    
    def __init__(self, max_chunk_size: int = 512, overlap: int = 50):
        self.max_chunk_size = max_chunk_size
        self.overlap = overlap
    
    def chunk_legal_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[LegalChunk]:
        """
        Chunk legal text using clause-aware splitting.
        
        Priority order:
        1. Clause boundaries
        2. Section boundaries
        3. Article boundaries
        4. Paragraph boundaries
        5. Fixed-size chunking (fallback)
        """
        if metadata is None:
            metadata = {}
        
        # Try clause-aware chunking first
        chunks = self._chunk_by_clauses(text, metadata)
        if chunks:
            return chunks
        
        # Try section-aware chunking
        chunks = self._chunk_by_sections(text, metadata)
        if chunks:
            return chunks
        
        # Fallback to paragraph chunking
        chunks = self._chunk_by_paragraphs(text, metadata)
        if chunks:
            return chunks
        
        # Final fallback to fixed-size chunking
        return self._chunk_fixed_size(text, metadata)
    
    def _chunk_by_clauses(
        self,
        text: str,
        metadata: Dict[str, Any]
    ) -> Optional[List[LegalChunk]]:
        """Chunk by clause boundaries."""
        chunks = []
        
        # Find all clause boundaries
        clause_pattern = '|'.join(self.CLAUSE_PATTERNS)
        matches = list(re.finditer(clause_pattern, text, re.MULTILINE))
        
        if not matches:
            return None
        
        # Split by clause boundaries
        start = 0
        chunk_index = 0
        
        for match in matches:
            clause_text = text[start:match.start()].strip()
            if clause_text:
                chunks.append(LegalChunk(
                    content=clause_text,
                    chunk_index=chunk_index,
                    metadata={**metadata, "chunk_type": "clause"},
                    chunk_type="clause"
                ))
                chunk_index += 1
            start = match.start()
        
        # Add remaining text
        if start < len(text):
            remaining = text[start:].strip()
            if remaining:
                chunks.append(LegalChunk(
                    content=remaining,
                    chunk_index=chunk_index,
                    metadata={**metadata, "chunk_type": "clause"},
                    chunk_type="clause"
                ))
        
        return chunks if chunks else None
    
    def _chunk_by_sections(
        self,
        text: str,
        metadata: Dict[str, Any]
    ) -> Optional[List[LegalChunk]]:
        """Chunk by section boundaries."""
        chunks = []
        
        # Find all section boundaries
        section_pattern = '|'.join(self.SECTION_PATTERNS)
        matches = list(re.finditer(section_pattern, text, re.MULTILINE))
        
        if not matches:
            return None
        
        # Split by section boundaries
        start = 0
        chunk_index = 0
        
        for match in matches:
            section_text = text[start:match.start()].strip()
            if section_text:
                # Extract section number if possible
                section_header = match.group(0).strip()
                chunks.append(LegalChunk(
                    content=section_text,
                    chunk_index=chunk_index,
                    metadata={
                        **metadata,
                        "chunk_type": "section",
                        "section_header": section_header
                    },
                    chunk_type="section"
                ))
                chunk_index += 1
            start = match.start()
        
        # Add remaining text
        if start < len(text):
            remaining = text[start:].strip()
            if remaining:
                chunks.append(LegalChunk(
                    content=remaining,
                    chunk_index=chunk_index,
                    metadata={**metadata, "chunk_type": "section"},
                    chunk_type="section"
                ))
        
        return chunks if chunks else None
    
    def _chunk_by_paragraphs(
        self,
        text: str,
        metadata: Dict[str, Any]
    ) -> Optional[List[LegalChunk]]:
        """Chunk by paragraph boundaries."""
        paragraphs = re.split(r'\n\s*\n', text)
        chunks = []
        
        for i, para in enumerate(paragraphs):
            para = para.strip()
            if para:
                chunks.append(LegalChunk(
                    content=para,
                    chunk_index=i,
                    metadata={**metadata, "chunk_type": "paragraph"},
                    chunk_type="paragraph"
                ))
        
        return chunks if chunks else None
    
    def _chunk_fixed_size(
        self,
        text: str,
        metadata: Dict[str, Any]
    ) -> List[LegalChunk]:
        """Fixed-size chunking as fallback."""
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(text):
            end = start + self.max_chunk_size
            
            # Try to break at word boundary
            if end < len(text) and not text[end].isspace():
                last_space = text.rfind(' ', start, end)
                if last_space > start:
                    end = last_space
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(LegalChunk(
                    content=chunk,
                    chunk_index=chunk_index,
                    metadata={**metadata, "chunk_type": "fixed"},
                    chunk_type="fixed"
                ))
                chunk_index += 1
            
            start = end - self.overlap
        
        return chunks
    
    def extract_legal_metadata(
        self,
        text: str,
        row_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Extract legal metadata from text and row data.
        
        Extracts:
        - act_name
        - section_number
        - jurisdiction
        - court
        - legal_entities
        - keywords
        - year
        - source
        - document_type
        """
        metadata = {}
        
        # Extract from row data if available
        if "act_name" in row_data:
            metadata["act_name"] = row_data["act_name"]
        if "section_number" in row_data:
            metadata["section_number"] = str(row_data["section_number"])
        if "jurisdiction" in row_data:
            metadata["jurisdiction"] = row_data["jurisdiction"]
        if "court" in row_data:
            metadata["court"] = row_data["court"]
        if "year" in row_data:
            metadata["year"] = str(row_data["year"])
        if "source" in row_data:
            metadata["source"] = row_data["source"]
        if "document_type" in row_data:
            metadata["document_type"] = row_data["document_type"]
        
        # Extract section number from text
        section_match = re.search(r'(?:Section|§)\s*(\d+[A-Za-z]*)', text, re.IGNORECASE)
        if section_match:
            metadata["section_number"] = section_match.group(1)
        
        # Extract year from text
        year_match = re.search(r'\b(19|20)\d{2}\b', text)
        if year_match:
            metadata["year"] = year_match.group(0)
        
        # Extract legal entities (simple pattern)
        entity_pattern = r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)+\b'
        entities = re.findall(entity_pattern, text)
        if entities:
            metadata["legal_entities"] = list(set(entities))[:10]  # Limit to 10
        
        # Extract keywords (simple approach)
        legal_keywords = [
            "shall", "must", "may", "will", "provided that", "notwithstanding",
            "subject to", "whereas", "hereby", "herein", "thereof", "therein"
        ]
        found_keywords = [
            kw for kw in legal_keywords
            if re.search(rf'\b{kw}\b', text, re.IGNORECASE)
        ]
        if found_keywords:
            metadata["keywords"] = found_keywords
        
        return metadata
    
    def chunk_parquet_row(
        self,
        row_data: Dict[str, Any],
        text_column: str = "text"
    ) -> List[LegalChunk]:
        """
        Chunk a single parquet row.
        
        Args:
            row_data: Dictionary containing row data
            text_column: Name of the column containing text
        
        Returns:
            List of LegalChunk objects
        """
        text = row_data.get(text_column, "")
        if not text:
            return []
        
        # Extract metadata
        metadata = self.extract_legal_metadata(text, row_data)
        
        # Chunk the text
        chunks = self.chunk_legal_text(text, metadata)
        
        return chunks
