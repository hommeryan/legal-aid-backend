import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from tavily import TavilyClient

load_dotenv()

# Explicitly pass the key in case environment variables aren't picked up automatically
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def extract_style_guidelines(texts: list[str]) -> str:
    prompt = "Analyze the following legal texts and extract a comprehensive 'Style and Voice Guideline'. Focus on vocabulary, sentence structure, tone, and standard phrasing used. Provide a bulleted list of rules to follow to write exactly like this.\n\nTexts:\n"
    for idx, text in enumerate(texts):
        prompt += f"--- Text {idx+1} ---\n{text}\n\n"
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text

def perform_legal_research(title: str) -> str:
    tavily_key = os.getenv("TAVILY_API_KEY")
    tavily_context = ""
    
    if tavily_key and tavily_key != "YOUR_TAVILY_API_KEY_HERE":
        try:
            tavily_client = TavilyClient(api_key=tavily_key)
            search_result = tavily_client.search(
                query=f"legal research statutes case examples international instruments for: {title}",
                search_depth="advanced",
                max_results=5
            )
            results = [f"Source: {res['url']}\nContent: {res['content']}" for res in search_result.get('results', [])]
            tavily_context = "Live Open-Web Research Findings:\n" + "\n\n".join(results) + "\n\n"
        except Exception as e:
            print(f"Tavily search failed (possibly out of credits or network error): {e}")
            print("Falling back to Gemini's internal knowledge base.")
            tavily_context = ""
            
    prompt = f"Perform detailed legal research on the topic: '{title}'. Provide statutes, case examples, and international instruments if applicable. Summarize the facts in a comprehensive brief.\n\n"
    if tavily_context:
        prompt += f"Incorporate the following live web search findings into your brief:\n{tavily_context}"
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text

def draft_project(title: str, research_facts: str, style_guide: str) -> str:
    prompt = f"""
    You are an expert legal drafter. Write a comprehensive legal project/proposal based on the provided research facts.
    
    CRITICAL INSTRUCTIONS:
    1. You MUST strictly adhere to the following Style and Voice Guidelines:
    {style_guide}
    
    2. You MUST use OSCOLA referencing format for all citations.
    3. You MUST use Endnotes, not footnotes. In the text, place numbers like [1], [2]. At the absolute end of the document, provide a "References" section listing the OSCOLA endnotes.
    4. Use basic markdown for formatting: **bold**, *italic*, and # for headings.
    
    Topic: {title}
    
    Research Facts:
    {research_facts}
    
    Begin drafting the project now:
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text

def rewrite_document(original_text: str, style_guide: str) -> str:
    prompt = f"""
    You are an expert legal editor. Your task is to rewrite the provided document to match the exact Style and Voice Guidelines provided, WITHOUT changing any of the core facts, arguments, or overall structure.
    
    CRITICAL INSTRUCTIONS:
    1. STRICTLY adhere to the following Style and Voice Guidelines:
    {style_guide}
    
    2. DO NOT hallucinate, add, or remove any core facts, arguments, or legal citations. Only change the vocabulary, sentence structure, flow, and tone to match the style guide.
    3. You MUST use OSCOLA referencing format for all citations. Use Endnotes (numbers like [1], [2] in text, and a "References" section at the end).
    4. Use basic markdown for formatting: **bold**, *italic*, and # for headings.
    
    Original Document:
    {original_text}
    
    Begin rewriting the document now:
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text
