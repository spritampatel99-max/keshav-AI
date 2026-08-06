"""Keshav Local AI — Ollama (context-aware) → knowledge base"""
import logging
logger = logging.getLogger("Keshav.AI")

KB = {
    "speed of light":"The speed of light is approximately 299,792 kilometres per second.",
    "what is python":"Python is a high-level programming language created by Guido van Rossum in 1991.",
    "what is ai":"Artificial Intelligence is the simulation of human intelligence in machines.",
    "capital of india":"The capital of India is New Delhi.",
    "capital of usa":"The capital of the United States is Washington D.C.",
    "who is einstein":"Albert Einstein was a physicist born in 1879 who developed the theory of relativity.",
}

def _kb_lookup(q):
    q = q.lower().strip()
    for key,val in KB.items():
        if key in q: return val
    return None

def answer(question:str, user_name:str="sir", companion:str="core", on_token=None, context=None) -> str|None:
    kb = _kb_lookup(question)
    if kb: return f"{kb}, {user_name}."
    try:
        from intelligence.ollama_client import ask as ollama_ask, is_available
        if is_available():
            reply = ollama_ask(question, companion=companion, on_token=on_token,
                               user_name=user_name, context=context)
            if reply: return reply
    except Exception as ex:
        logger.warning(f"Ollama answer: {ex}")
    return None

def get_status() -> dict:
    from intelligence.ollama_client import is_available, list_models
    return {"mode":"ollama" if is_available() else "knowledge",
            "ollama":is_available(),"models":list_models(),"kb_entries":len(KB)}
