import io
import requests
from bs4 import BeautifulSoup
import PyPDF2
from docx import Document

def extract_text_from_url(url: str) -> str:
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.extract()
            
        text = soup.get_text(separator=' ', strip=True)
        return text
    except Exception as e:
        raise ValueError(f"Failed to extract text from URL: {str(e)}")

def extract_text_from_file(file_bytes: bytes, filename: str) -> str:
    ext = filename.split('.')[-1].lower()
    
    if ext == 'pdf':
        try:
            reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            raise ValueError(f"Failed to parse PDF: {str(e)}")
            
    elif ext in ['doc', 'docx']:
        try:
            doc = Document(io.BytesIO(file_bytes))
            text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
            return text
        except Exception as e:
            raise ValueError(f"Failed to parse Word document: {str(e)}")
            
    elif ext == 'txt':
        return file_bytes.decode('utf-8')
        
    else:
        raise ValueError(f"Unsupported file type: .{ext}. Supported types: PDF, DOCX, TXT.")
