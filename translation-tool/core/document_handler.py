"""
Handle PDF, DOCX, and TXT file translation
"""
import logging
import os

logger = logging.getLogger(__name__)


class DocumentHandler:
    """Extract text from various document formats.
    Extractors raise ValueError with a friendly message on failure."""

    @staticmethod
    def extract_from_pdf(file_path: str) -> str:
        try:
            import PyPDF2
        except ImportError:
            raise ValueError("PDF support needs PyPDF2.\nInstall it with: pip install PyPDF2")
        try:
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                if reader.is_encrypted:
                    try:
                        reader.decrypt("")
                    except Exception:
                        raise ValueError("This PDF is password-protected.")
                text = "\n".join((page.extract_text() or "") for page in reader.pages).strip()
        except ValueError:
            raise
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            raise ValueError("This PDF could not be read. It may be damaged.")
        if not text:
            raise ValueError("No selectable text found in this PDF.\nIt may be a scanned document (image only).")
        return text

    @staticmethod
    def extract_from_docx(file_path: str) -> str:
        try:
            from docx import Document
        except ImportError:
            raise ValueError("Word support needs python-docx.\nInstall it with: pip install python-docx")
        try:
            doc = Document(file_path)
            parts = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                for row in table.rows:
                    parts.append("\t".join(c.text for c in row.cells))
            text = "\n".join(parts).strip()
        except Exception as e:
            logger.error(f"DOCX extraction error: {e}")
            raise ValueError("This Word file could not be read. It may be damaged.")
        if not text:
            raise ValueError("This Word document has no text.")
        return text

    @staticmethod
    def extract_from_txt(file_path: str) -> str:
        for enc in ("utf-8-sig", "utf-16", "cp1256", "cp1252", "latin-1"):
            try:
                with open(file_path, "r", encoding=enc) as f:
                    text = f.read().strip()
                if text:
                    return text
                raise ValueError("This text file is empty.")
            except UnicodeError:
                continue
            except ValueError:
                raise
            except Exception as e:
                logger.error(f"TXT extraction error: {e}")
                raise ValueError("This text file could not be read.")
        raise ValueError("Could not detect the text encoding of this file.")

    @staticmethod
    def save_translation_docx(text: str, output_path: str):
        try:
            from docx import Document
            doc = Document()
            doc.add_heading("Translated Document", 0)
            for line in text.split("\n"):
                doc.add_paragraph(line)
            doc.save(output_path)
            return True
        except Exception as e:
            logger.error(f"DOCX save error: {e}")
            return False

    @staticmethod
    def process_file(file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".pdf":
            return DocumentHandler.extract_from_pdf(file_path)
        if ext == ".docx":
            return DocumentHandler.extract_from_docx(file_path)
        if ext == ".txt":
            return DocumentHandler.extract_from_txt(file_path)
        if ext == ".doc":
            raise ValueError("Old .doc files aren't supported.\nPlease save it as .docx and try again.")
        raise ValueError("Unsupported file type. Please choose a PDF, DOCX or TXT file.")
