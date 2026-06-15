"""Tesseract OCR adapter for text extraction from images."""

import subprocess
from pathlib import Path
from typing import Optional
import tempfile
import os


class TesseractOCRAdapter:
    """Tesseract OCR implementation for text extraction."""
    
    def __init__(self, tesseract_path: Optional[str] = None, language: str = "eng"):
        self.tesseract_path = tesseract_path
        self.language = language
        self._available = None
    
    def _check_availability(self) -> bool:
        """Check if Tesseract is available."""
        if self._available is not None:
            return self._available
        
        try:
            cmd = [self.tesseract_path] if self.tesseract_path else ["tesseract"]
            cmd.append("--version")
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
            self._available = result.returncode == 0
            return self._available
        except Exception:
            self._available = False
            return False
    
    async def extract_text_from_image(
        self,
        image_path: str,
        output_format: str = "text"
    ) -> str:
        """Extract text from image using Tesseract OCR.
        
        Args:
            image_path: Path to the image file
            output_format: Output format ('text' or 'hocr')
            
        Returns:
            Extracted text
        """
        if not self._check_availability():
            raise RuntimeError("Tesseract OCR is not available. Please install Tesseract.")
        
        image_path = Path(image_path)
        if not image_path.exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Build Tesseract command
        cmd = [self.tesseract_path] if self.tesseract_path else ["tesseract"]
        cmd.append(str(image_path))
        
        # Create temporary file for output
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            cmd.append(temp_path)
            cmd.append("-l")
            cmd.append(self.language)
            
            if output_format == "hocr":
                cmd.append("hocr")
            
            # Run Tesseract
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                raise RuntimeError(f"Tesseract OCR failed: {result.stderr}")
            
            # Read output file
            output_file = temp_path + ".hocr" if output_format == "hocr" else temp_path + ".txt"
            
            with open(output_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            return text
        
        finally:
            # Clean up temporary files
            for ext in ['.txt', '.hocr']:
                temp_file_path = temp_path + ext
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
    
    async def health_check(self) -> bool:
        """Check Tesseract OCR health."""
        return self._check_availability()
