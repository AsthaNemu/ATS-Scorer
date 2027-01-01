
import logging
from io import BytesIO

from backend.services.report_generator import generate_html_reports


logger = logging.getLogger("ats_resume_scorer")


class PDFUnavailableError(RuntimeError):
    """WeasyPrint's native libraries (Pango) are not installed."""


def _load_weasyprint():
    # Imported on first use so that a missing native library disables only the
    # PDF export instead of stopping the whole API from starting. On Windows,
    # WeasyPrint searches the folders in WEASYPRINT_DLL_DIRECTORIES.
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        raise PDFUnavailableError(
            "PDF export is unavailable: WeasyPrint's native libraries "
            "(Pango) are not installed on the server."
        ) from exc

    return HTML


def generate_pdf_report(analysis_data: dict) -> bytes:
    """
    Generate one combined PDF containing all four HTML reports.

    Returns:
        bytes: Generated PDF file content.
    """

    HTML = _load_weasyprint()

    try:
        # Generate the four HTML reports
        reports = generate_html_reports(analysis_data)

        # Define the order of sections
        section_order = [
            "summary",
            "skill_report",
            "jd_report",
            "recommendations"
        ]

        # Combine all HTML sections
        combined_html = ""

        for section in section_order:

            html_content = reports.get(section)

            if not html_content:
                logger.warning(
                    "Missing report section: %s",
                    section
                )
                continue

            combined_html += f"""
                <section class="report-section">
                    {html_content}
                </section>
            """

        if not combined_html:
            raise ValueError("No report sections were generated.")

        # Create complete HTML document
        final_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">

            <style>
                @page {{
                    size: A4;
                    margin: 20mm;
                }}

                body {{
                    font-family: Arial, sans-serif;
                    color: #1f2937;
                    line-height: 1.5;
                }}

                .report-section {{
                    page-break-after: always;
                }}

                .report-section:last-child {{
                    page-break-after: auto;
                }}
            </style>
        </head>

        <body>
            {combined_html}
        </body>
        </html>
        """

        # Convert HTML into PDF
        pdf_buffer = BytesIO()

        HTML(
            string=final_html,
            base_url="."
        ).write_pdf(pdf_buffer)

        pdf_buffer.seek(0)

        logger.info("Combined PDF report generated successfully.")

        return pdf_buffer.getvalue()

    except Exception as exc:

        logger.exception(
            "Error generating PDF report: %s",
            exc
        )

        raise
