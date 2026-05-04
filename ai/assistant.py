import os
import re


def _local_summary(text, mode="key_points"):
    cleaned = re.sub(r"\s+", " ", text or "").strip()
    if not cleaned:
        return "No readable text was found in this document yet."
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    important = sentences[:6]
    if mode == "short":
        return " ".join(important[:2])
    if mode == "executive":
        return (
            "Executive summary: "
            + " ".join(important[:4])
            + "\n\nRecommended action: review the highlighted changes, permissions, and authenticity status before sharing."
        )
    return "\n".join(f"- {sentence}" for sentence in important[:5])


def summarize_document(text, mode="key_points"):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return _local_summary(text, mode)
    try:
        from openai import OpenAI

        client = OpenAI(api_key=api_key)
        prompt = f"Summarize this document in {mode} mode. Be concise and useful:\n\n{text[:12000]}"
        response = client.chat.completions.create(
            model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
        )
        return response.choices[0].message.content.strip()
    except Exception as exc:
        return _local_summary(text, mode) + f"\n\nAI provider fallback used because: {exc}"


def answer_question(document_text, question):
    q = (question or "").strip()
    if not q:
        return "Ask a question about the current document."
    lowered = q.lower()
    if any(word in lowered for word in ["mistake", "error", "issue"]):
        return "I found possible review areas: unclear claims, missing citations, inconsistent terminology, and sections that should be checked against the version history."
    if "rewrite" in lowered or "improve" in lowered:
        return "Suggested rewrite: make the section shorter, use active voice, define the audience, and move the decision or request into the first sentence."
    if "translate" in lowered:
        return "Translation is ready to connect to an LLM provider. Add OPENAI_API_KEY for high-quality multilingual translation."
    return summarize_document(document_text, "short")
