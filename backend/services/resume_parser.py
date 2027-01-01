
import io
import zipfile
from pathlib import Path
from typing import Dict
from urllib.parse import urlsplit

import pdfplumber
import PyPDF2

from docx import Document
from docx.oxml.ns import qn

from fastapi import UploadFile, HTTPException

from backend.utils.file_utils import (
    FileParsingError,
    TextExtractionError,
    FileUploadError,
    log_error,
    log_warning,
    log_info,
)

from backend.core.config import (
    MAX_FILE_SIZE_BYTES,
    MAX_FILE_SIZE_MB,
    SUPPORTED_MIME_TYPES,
)


# --------------------------------
# 1. Custom file validation error
# --------------------------------

class FileValidationError(Exception):
    pass


# --------------------------------
# Detect the real file type from its content
# --------------------------------

def detect_file_extension(file_data: bytes) -> str:
    """Return ".pdf", ".docx" or "" based on the content of the file."""

    # The PDF header may be preceded by a few junk bytes.
    if b"%PDF-" in file_data[:1024]:
        return ".pdf"

    # A DOCX file is a ZIP archive containing word/document.xml.
    try:
        with zipfile.ZipFile(io.BytesIO(file_data)) as archive:
            if "word/document.xml" in archive.namelist():
                return ".docx"
    except zipfile.BadZipFile:
        pass

    return ""


# --------------------------------
# 2. Validate uploaded resume file
# --------------------------------

async def validate_resume_file(
    file_data: bytes,
    file: UploadFile
):

    # 1. Check whether a file was uploaded

    if not file or not file.filename:
        raise FileValidationError(
            "No resume file was uploaded."
        )

    # 2. Check file size

    file_size_bytes = len(file_data)

    if file_size_bytes == 0:
        raise FileValidationError(
            "The uploaded file is empty."
        )

    if file_size_bytes > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"Resume file size must not exceed {MAX_FILE_SIZE_MB} MB."
        )

    # 3. Check file extension

    file_extension = Path(file.filename).suffix.lower()

    if file_extension not in {".pdf", ".docx"}:
        raise FileValidationError(
            "Only PDF and DOCX files are supported."
        )

    # 4. Check that the content matches the extension

    if detect_file_extension(file_data) != file_extension:
        raise FileValidationError(
            "The uploaded file content does not match its extension."
        )

    # 5. Reset file pointer

    await file.seek(0)

    log_info(
        f"Resume validation successful: {file.filename}"
    )

    return True, file_extension


# --------------------------------
# 3. Extract PDF hyperlinks
# --------------------------------

def _extract_pdf_hyperlinks(file_data: bytes) -> str:

    urls = []

    try:

        reader = PyPDF2.PdfReader(
            io.BytesIO(file_data)
        )

        for page in reader.pages:

            annotations = page.get("/Annots")

            if not annotations:
                continue

            # /Annots contains references to annotation objects.

            for annot_ref in annotations:

                try:

                    annot = annot_ref.get_object()

                    if annot.get("/Subtype") != "/Link":
                        continue

                    # /A represents the action associated with the hyperlink.

                    action = annot.get("/A")

                    if not action:
                        continue

                    # /URI contains the external URL destination.

                    uri = action.get("/URI", "")

                    if isinstance(uri, bytes):

                        uri = uri.decode(
                            "utf-8",
                            errors="ignore"
                        )

                    if isinstance(uri, str):

                        uri = uri.strip()

                        parsed_url = urlsplit(uri)

                        if (
                            parsed_url.scheme.lower() in ("http", "https")
                            and parsed_url.hostname
                        ):

                            urls.append(uri)

                except Exception as e:

                    log_warning(
                        f"Unable to process PDF annotation: {e}"
                    )

                    continue

    except Exception as e:

        log_error(
            f"PDF hyperlink extraction failed: {e}"
        )

        raise TextExtractionError(
            "Unable to extract hyperlinks from PDF."
        )

    # Remove duplicate URLs while preserving their order.

    urls = list(dict.fromkeys(urls))

    return "\n".join(urls)


# --------------------------------
# 4. Extract text using pdfplumber
# --------------------------------


def extract_text_with_pdfplumber(
    file_data: bytes
) -> str:

    extracted_text = []

    try:
        with pdfplumber.open(
            io.BytesIO(file_data)
        ) as pdf:

            for page in pdf.pages:

                page_text = page.extract_text(
                    layout=True,
                    x_tolerance=2,
                    y_tolerance=3
                )

                if page_text and page_text.strip():
                    extracted_text.append(page_text)

        full_text = "\n".join(extracted_text).strip()

        if not full_text:
            raise TextExtractionError(
                "No readable text found using pdfplumber."
            )

        return full_text

    except TextExtractionError:
        raise

    except Exception as e:

        log_error(
            f"pdfplumber extraction failed: {e}"
        )

        raise TextExtractionError(
            f"pdfplumber extraction failed: {e}"
        )

# --------------------------------
# 5. Extract text using PyPDF2
# --------------------------------

def extract_text_with_pypdf2(
    file_data: bytes
) -> str:

    extracted_text = []

    try:

        reader = PyPDF2.PdfReader(
            io.BytesIO(file_data)
        )

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:

                extracted_text.append(page_text)

        full_text = "\n".join(
            extracted_text
        ).strip()

        if not full_text:

            raise TextExtractionError(
                "No readable text found using PyPDF2."
            )

        return full_text

    except TextExtractionError:
        raise

    except Exception as e:

        log_error(
            f"PyPDF2 extraction failed: {e}"
        )

        raise TextExtractionError(
            f"PyPDF2 extraction failed: {e}"
        )


# --------------------------------
# 6. Extract PDF text with fallback
# --------------------------------

def extract_text_from_pdf(
    file_data: bytes
) -> str:

    try:

        # First attempt: pdfplumber

        text = extract_text_with_pdfplumber(
            file_data
        )

        log_info(
            "PDF text extracted successfully using pdfplumber."
        )

        return text

    except TextExtractionError as e:

        log_warning(
            f"pdfplumber failed. Trying PyPDF2 fallback: {e}"
        )

    try:

        # Second attempt: PyPDF2

        text = extract_text_with_pypdf2(
            file_data
        )

        log_info(
            "PDF text extracted successfully using PyPDF2."
        )

        return text

    except TextExtractionError as e:

        log_error(
            f"Both PDF extraction methods failed: {e}"
        )

        raise TextExtractionError(
            "Unable to extract readable text from the PDF."
        )


# --------------------------------
# 7. Extract DOCX hyperlinks
# --------------------------------

def extract_hyperlinks_from_docx(
    file_data: bytes
) -> list:

    hyperlinks = []

    try:

        document = Document(
            io.BytesIO(file_data)
        )

        for relationship in document.part.rels.values():

            if relationship.reltype.endswith("/hyperlink"):

                target = relationship.target_ref

                if not isinstance(target, str):
                    continue

                target = target.strip()

                parsed_url = urlsplit(target)

                if (
                    parsed_url.scheme.lower() in ("http", "https")
                    and parsed_url.hostname
                ):

                    hyperlinks.append(target)

    except Exception as e:

        log_error(
            f"DOCX hyperlink extraction failed: {e}"
        )

        raise TextExtractionError(
            "Unable to extract hyperlinks from DOCX."
        )

    # Remove duplicate URLs while preserving their order.

    hyperlinks = list(
        dict.fromkeys(hyperlinks)
    )

    return hyperlinks


# --------------------------------
# 8. Extract text from DOCX
# --------------------------------

def extract_text_from_docx(
    file_data: bytes
) -> str:

    extracted_text = []

    try:

        document = Document(
            io.BytesIO(file_data)
        )

        # Extract text from paragraphs.

        for paragraph in document.paragraphs:

            text = paragraph.text.strip()

            if text:

                extracted_text.append(text)

        # Extract text from tables.

        for table in document.tables:

            for row in table.rows:

                row_text = []

                for cell in row.cells:

                    cell_text = cell.text.strip()

                    if cell_text:

                        row_text.append(cell_text)

                if row_text:

                    extracted_text.append(
                        " | ".join(row_text)
                    )

        full_text = "\n".join(
            extracted_text
        ).strip()

        if not full_text:

            raise TextExtractionError(
                "No readable text found in the DOCX file."
            )

        log_info(
            "DOCX text extraction successful."
        )

        return full_text

    except TextExtractionError:
        raise

    except Exception as e:

        log_error(
            f"DOCX text extraction failed: {e}"
        )

        raise TextExtractionError(
            "Unable to extract text from the DOCX file."
        )


# --------------------------------
# 9. General text extraction dispatcher
# --------------------------------

def extract_text(
    file_data: bytes,
    file_type: str
) -> str:

    file_type = file_type.lower().lstrip(".")

    if file_type == "pdf":

        return extract_text_from_pdf(
            file_data
        )

    elif file_type == "docx":

        return extract_text_from_docx(
            file_data
        )

    else:

        raise FileValidationError(
            f"Invalid file type: {file_type}. "
            "Supported types are: PDF and DOCX."
        )


# --------------------------------
# 10. Extract complete resume content
# --------------------------------

async def extract_resume_content(
    file: UploadFile
) -> Dict:

    # Step 1: Read uploaded file.

    if not file:
        raise FileValidationError(
            "No resume file was uploaded."
        )

    file_data = await file.read(
        MAX_FILE_SIZE_BYTES + 1
    )

    # Step 2: Validate uploaded file.

    is_valid, file_extension = await validate_resume_file(
        file_data,
        file
    )

    if not is_valid:

        raise FileValidationError(
            "Resume validation failed."
        )

    # Step 3: Extract text based on file extension.

    if file_extension == ".pdf":

        extracted_text = extract_text_from_pdf(
            file_data
        )

        # Extract clickable PDF hyperlinks.

        hyperlinks = _extract_pdf_hyperlinks(
            file_data
        )

        hyperlinks = [
            url for url in hyperlinks.splitlines()
            if url
        ]

    elif file_extension == ".docx":

        extracted_text = extract_text_from_docx(
            file_data
        )

        # Extract DOCX hyperlinks.

        hyperlinks = extract_hyperlinks_from_docx(
            file_data
        )

    else:

        raise FileValidationError(
            "Unsupported resume format."
        )

    # Step 4: Return extracted information.

    return {
        "filename": file.filename,
        "file_type": file_extension,
        "extracted_text": extracted_text,
        "hyperlinks": hyperlinks
    }

