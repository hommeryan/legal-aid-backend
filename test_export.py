from docx import Document
import io

doc = Document()
doc.add_heading("Test", 0)
doc.add_paragraph("This is a test")

file_stream = io.BytesIO()
doc.save(file_stream)
file_stream.seek(0)
data = file_stream.getvalue()
print("Success. Bytes:", len(data))
