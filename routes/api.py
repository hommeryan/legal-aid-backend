from fastapi import APIRouter, HTTPException, Depends, Header, UploadFile, File
from models.schemas import StyleLearningRequest, DraftingRequest
from pydantic import BaseModel
from services.ai_service import extract_style_guidelines, perform_legal_research, draft_project
from services.document_service import extract_text_from_url, extract_text_from_file
from database import supabase, SUPABASE_URL, SUPABASE_KEY
from supabase import create_client, ClientOptions
import json

router = APIRouter()

class URLRequest(BaseModel):
    url: str

class RenameProjectRequest(BaseModel):
    title: str

class RewriteRequest(BaseModel):
    project_id: str
    original_text: str

def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Unauthorized")
    token = authorization.split(" ")[1]
    
    try:
        user_resp = supabase.auth.get_user(token)
        if not user_resp or not user_resp.user:
            raise HTTPException(status_code=401, detail="Invalid token")
            
        # Create an authenticated client for this specific request
        auth_client = create_client(
            SUPABASE_URL, 
            SUPABASE_KEY, 
            options=ClientOptions(headers={'Authorization': f'Bearer {token}'})
        )
        return {"user": user_resp.user, "client": auth_client}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))

@router.post("/projects/learn-style")
async def learn_style(req: StyleLearningRequest, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        if len(req.texts) < 2:
            raise HTTPException(status_code=400, detail="Minimum two articles are required for style learning.")
        
        style_guide = extract_style_guidelines(req.texts)
        
        resp = db.table("projects").insert({
            "user_id": user.id,
            "title": "New Document",
            "style_guide": json.dumps(style_guide)
        }).execute()
        
        if not resp.data or len(resp.data) == 0:
            raise HTTPException(status_code=500, detail="Failed to save to database. Check RLS policies.")
            
        new_project_id = resp.data[0]["id"]
        
        return {
            "message": "I have successfully learnt the language style and am ready to start the project.", 
            "style_guide": style_guide,
            "project_id": new_project_id
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/draft")
async def generate_draft(req: DraftingRequest, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").select("*").eq("id", req.project_id).eq("user_id", user.id).execute()
        
        if not resp.data or len(resp.data) == 0:
            raise HTTPException(status_code=404, detail="Project or style guide not found.")
            
        project = resp.data[0]
        style_guide = json.loads(project["style_guide"]) if project.get("style_guide") else {}
        
        research_facts = perform_legal_research(req.title)
        
        draft = draft_project(req.title, research_facts, style_guide)
        
        db.table("projects").update({
            "title": req.title,
            "draft": draft
        }).eq("id", req.project_id).execute()
        
        return {"message": "Draft generated successfully", "draft": draft}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
        
@router.get("/projects/history")
async def get_history(auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").select("id, title, created_at").eq("user_id", user.id).order("created_at", desc=True).execute()
        return {"projects": resp.data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
@router.get("/projects/{project_id}")
async def get_project(project_id: str, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").select("*").eq("id", project_id).eq("user_id", user.id).execute()
        if not resp.data or len(resp.data) == 0:
            raise HTTPException(status_code=404, detail="Project not found")
        return {"project": resp.data[0]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract/url")
async def extract_url(req: URLRequest, auth_data = Depends(get_current_user)):
    try:
        text = extract_text_from_url(req.url)
        return {"text": text}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/extract/file")
async def extract_file(file: UploadFile = File(...), auth_data = Depends(get_current_user)):
    try:
        content = await file.read()
        text = extract_text_from_file(content, file.filename)
        return {"text": text}
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/projects/{project_id}")
async def delete_project(project_id: str, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").delete().eq("id", project_id).eq("user_id", user.id).execute()
        return {"message": "Project deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.put("/projects/{project_id}")
async def rename_project(project_id: str, req: RenameProjectRequest, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").update({"title": req.title}).eq("id", project_id).eq("user_id", user.id).execute()
        return {"message": "Project renamed successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/projects/rewrite")
async def rewrite_existing_document(req: RewriteRequest, auth_data = Depends(get_current_user)):
    user = auth_data["user"]
    db = auth_data["client"]
    try:
        resp = db.table("projects").select("*").eq("id", req.project_id).eq("user_id", user.id).execute()
        if not resp.data or len(resp.data) == 0:
            raise HTTPException(status_code=404, detail="Project or style guide not found.")
            
        project = resp.data[0]
        style_guide = json.loads(project["style_guide"]) if project.get("style_guide") else {}
        
        from services.ai_service import rewrite_document
        rewritten_draft = rewrite_document(req.original_text, style_guide)
        
        db.table("projects").update({
            "draft": rewritten_draft
        }).eq("id", req.project_id).execute()
        
        return {"message": "Document rewritten successfully", "draft": rewritten_draft}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

class ExportRequest(BaseModel):
    title: str
    draft: str

from fastapi.responses import Response
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
import io
import re

@router.post("/projects/export/docx")
async def export_docx(req: ExportRequest, auth_data = Depends(get_current_user)):
    try:
        doc = Document()
        
        style = doc.styles['Normal']
        font = style.font
        font.name = 'Times New Roman'
        font.size = Pt(12)
        style.paragraph_format.line_spacing = 2.0
        
        title_p = doc.add_heading(req.title, 0)
        title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        token_pattern = re.compile(r'(\*\*.*?\*\*|\*.*?\*|\[\d+\])')
        
        for line in req.draft.split('\n'):
            line = line.strip()
            if not line:
                continue
                
            if line.startswith('#'):
                level = len(line) - len(line.lstrip('#'))
                heading_text = line.lstrip('#').strip()
                doc.add_heading(heading_text, level=min(level, 9))
                continue
                
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            
            if line.lower() == 'references' or (line.startswith('[') and ']' in line[1:5]):
                p.paragraph_format.first_line_indent = Inches(0)
            else:
                p.paragraph_format.first_line_indent = Inches(0.5)
                
            parts = token_pattern.split(line)
            for part in parts:
                if not part:
                    continue
                if part.startswith('**') and part.endswith('**'):
                    run = p.add_run(part[2:-2])
                    run.bold = True
                elif part.startswith('*') and part.endswith('*'):
                    run = p.add_run(part[1:-1])
                    run.italic = True
                elif re.match(r'^\[\d+\]$', part):
                    run = p.add_run(part)
                    run.font.superscript = True
                else:
                    p.add_run(part)
                
        file_stream = io.BytesIO()
        doc.save(file_stream)
        
        return Response(
            content=file_stream.getvalue(), 
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{req.title.replace(" ", "_")}.docx"'}
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
