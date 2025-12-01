import os
import requests
from typing import List

HF_API_KEY = os.getenv("HF_API_KEY")
API_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-mnli"

def classify_with_rules(text: str) -> str:
    """Clasifica un mensaje usando un conjunto de reglas predefinidas."""
    text_lower = text.lower()
    if any(keyword in text_lower for keyword in ["reclamo", "problema", "no funciona", "error"]):
        return "URGENTE"
    if any(keyword in text_lower for keyword in ["precio", "consulta", "horarios", "información", "pregunta"]):
        return "INFORMACIÓN"
    return "GENERAL"

def classify_with_huggingface(text: str) -> str:
    """Clasifica un mensaje usando la API de Zero-Shot Classification de Hugging Face."""
    headers = {"Authorization": f"Bearer {HF_API_KEY}"}
    candidate_labels: List[str] = ["URGENTE", "INFORMACIÓN", "GENERAL"]
    
    payload = {
        "inputs": text,
        "parameters": {"candidate_labels": candidate_labels},
    }

    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=10)
        response.raise_for_status()
        result = response.json()
        
        # Devuelve la etiqueta con la puntuación más alta
        if result and 'labels' in result and 'scores' in result:
            best_score_index = result['scores'].index(max(result['scores']))
            return result['labels'][best_score_index]
            
    except requests.RequestException as e:
        print(f"Error en la API de Hugging Face: {e}. Usando fallback de reglas.")
        return classify_with_rules(text)
    
    # Fallback si la respuesta de la API no es la esperada
    return classify_with_rules(text)

def classify_message(text: str) -> str:
    """
    Clasifica un mensaje. Usa Hugging Face si la API key está disponible,
    de lo contrario, usa un sistema de clasificación basado en reglas.
    """
    if HF_API_KEY:
        return classify_with_huggingface(text)
    else:
        return classify_with_rules(text)
