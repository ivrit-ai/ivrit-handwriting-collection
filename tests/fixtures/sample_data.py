"""
Sample test data and constants for integration tests
"""
import io

from PIL import Image


def create_test_image(color="red", size=(100, 100), format="JPEG"):
    """Create a test image in memory"""
    img = Image.new("RGB", size, color=color)
    img_bytes = io.BytesIO()
    img.save(img_bytes, format=format)
    img_bytes.seek(0)
    return img_bytes


def create_test_pdf():
    """Create a minimal test PDF in memory"""
    # Minimal PDF structure
    pdf_content = b"""%PDF-1.4
1 0 obj
<<
/Type /Catalog
/Pages 2 0 R
>>
endobj
2 0 obj
<<
/Type /Pages
/Kids [3 0 R]
/Count 1
>>
endobj
3 0 obj
<<
/Type /Page
/Parent 2 0 R
/MediaBox [0 0 612 792]
>>
endobj
xref
0 4
0000000000 65535 f
0000000009 00000 n
0000000058 00000 n
0000000115 00000 n
trailer
<<
/Size 4
/Root 1 0 R
>>
startxref
190
%%EOF"""
    return io.BytesIO(pdf_content)


# Sample valid metadata
VALID_METADATA = {
    "decade_written": "after_2020",
    "writer_age_range": "30_40",
    "writer_gender": "male",
    "native_language": "hebrew",
    "legibility_score": "8",
    "consent_given": "on",
    "additional_notes": "Test submission",
}

# Sample invalid metadata
INVALID_METADATA = {
    "decade_written": "invalid_decade",
    "writer_age_range": "invalid_age",
    "writer_gender": "invalid_gender",
    "native_language": "invalid_language",
    "legibility_score": "20",  # Out of range
    "consent_given": "",  # Missing consent
}
