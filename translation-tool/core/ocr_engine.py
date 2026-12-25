"""
Image OCR - Extract text from images using Tesseract (FREE)
"""
import os
import logging

import config

logger = logging.getLogger(__name__)

try:
    import pytesseract
    from PIL import Image
    # Only override the path if it really exists (otherwise use PATH)
    if os.path.exists(config.TESSERACT_PATH):
        pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_PATH
except Exception:
    pytesseract = None


class OCREngine:
    """Extract text from images"""

    @staticmethod
    def extract_text(image_path: str, language: str = "eng") -> dict:
        if pytesseract is None:
            return {"success": False, "error": "OCR needs pytesseract and Pillow:\npip install pytesseract pillow"}
        try:
            text = pytesseract.image_to_string(Image.open(image_path), lang=language).strip()
            if not text:
                return {"success": False, "error": "No text was found in this image."}
            return {"success": True, "text": text, "language": language}
        except pytesseract.TesseractNotFoundError:
            return {"success": False, "error": "Tesseract OCR is not installed.\nInstall it from https://github.com/UB-Mannheim/tesseract/wiki and set TESSERACT_PATH in config.py."}
        except Exception as e:
            logger.error(f"OCR error: {e}")
            return {"success": False, "error": f"Could not read text from the image: {e}"}
