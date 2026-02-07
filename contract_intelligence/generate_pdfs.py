"""
Generate sample PDF contracts from text files using reportlab.
Run this once to create the sample_contracts/ directory with PDF files.
"""

from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer


# Mapping of text files to PDF output names
CONTRACTS = {
    "contracts/windfarm_alpha_ppa.txt": "sample_contracts/WindFarm_Alpha_PPA.pdf",
    "contracts/solar_ridge_lgia.txt": "sample_contracts/Solar_Ridge_LGIA.pdf",
    "contracts/coastal_land_lease.txt": "sample_contracts/Coastal_Land_Lease.pdf",
    "contracts/turbineset_warranty.txt": "sample_contracts/TurbineSet_Warranty.pdf",
}


def create_pdf(text_path: str, pdf_path: str) -> None:
    """Convert a plain text contract to a formatted PDF."""
    base_dir = Path(__file__).parent
    text_file = base_dir / text_path
    out_file = base_dir / pdf_path

    out_file.parent.mkdir(parents=True, exist_ok=True)

    with open(text_file, "r", encoding="utf-8") as f:
        content = f.read()

    doc = SimpleDocTemplate(
        str(out_file),
        pagesize=letter,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        leftMargin=1 * inch,
        rightMargin=1 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ContractTitle",
        parent=styles["Heading1"],
        fontSize=14,
        spaceAfter=6,
        spaceBefore=10,
    )
    section_style = ParagraphStyle(
        "SectionHead",
        parent=styles["Heading2"],
        fontSize=11,
        spaceAfter=4,
        spaceBefore=8,
        fontName="Helvetica-Bold",
    )
    body_style = ParagraphStyle(
        "ContractBody",
        parent=styles["Normal"],
        fontSize=10,
        spaceAfter=3,
        spaceBefore=1,
        leading=13,
    )
    indent_style = ParagraphStyle(
        "IndentBody",
        parent=body_style,
        leftIndent=24,
    )

    story = []

    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped:
            story.append(Spacer(1, 6))
            continue

        # Escape XML special characters for reportlab
        safe = (
            stripped.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

        if stripped.isupper() and 3 < len(stripped) < 80:
            story.append(Paragraph(safe, title_style))
        elif stripped.startswith("Section ") or stripped.startswith("ARTICLE "):
            story.append(Paragraph(safe, section_style))
        elif stripped.startswith("(") and len(stripped) > 2 and stripped[1].isalpha():
            story.append(Paragraph(safe, indent_style))
        else:
            story.append(Paragraph(safe, body_style))

    doc.build(story)
    print(f"  Created: {out_file}")


def main():
    print("Generating sample contract PDFs...")
    for text_path, pdf_path in CONTRACTS.items():
        create_pdf(text_path, pdf_path)
    print(f"\nDone! {len(CONTRACTS)} PDFs generated in sample_contracts/")


if __name__ == "__main__":
    main()
