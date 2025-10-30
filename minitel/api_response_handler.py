#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gestion de la réponse de l'API /ask
Intègre le parsing des couleurs avec MinitelFormatter
"""

from .minitel_formatter import MinitelFormatter
from .sequence import Sequence
import json


def handle_llm_response(api_response_json, minitel_instance=None):
    """
    Traite la réponse de l'API POST /ask
    
    Flux:
    1. Récupère le JSON {"content": "..."}
    2. Nettoie les accents (déjà fait avant)
    3. Parse les tags de couleur {fg:color|texte}
    4. Retourne une Sequence prête pour le Minitel
    
    Args:
        api_response_json: Dict avec clé "content" (réponse de /ask)
        minitel_instance: Instance Minitel (optionnel)
    
    Returns:
        Sequence: Séquence Minitel prête à envoyer
    """
    
    # 1. Extraire le texte de la réponse API
    if isinstance(api_response_json, str):
        response_data = json.loads(api_response_json)
    else:
        response_data = api_response_json
    
    text_with_tags = response_data.get('content', '')
    
    # 2. Créer le formatter
    formatter = MinitelFormatter(minitel_instance)
    
    # 3. Valider la syntaxe
    is_valid, error = formatter.validate(text_with_tags)
    if not is_valid:
        print(f"⚠️  Erreur de formatage: {error}")
        # Fallback: envoyer le texte sans couleurs
        clean_text = formatter.strip_tags(text_with_tags)
        return Sequence(clean_text)
    
    # 4. Parser et retourner la Sequence formatée
    minitel_sequence = formatter.format_text(text_with_tags)
    return minitel_sequence


def process_api_response(api_response_json):
    """
    Version simple si tu n'as pas d'instance Minitel
    """
    formatter = MinitelFormatter()
    text_with_tags = api_response_json.get('content', '')
    
    # Valider
    is_valid, error = formatter.validate(text_with_tags)
    if not is_valid:
        print(f"⚠️  Erreur: {error}")
        return Sequence(formatter.strip_tags(text_with_tags))
    
    # Formatter
    return formatter.format_text(text_with_tags)


# ============================================================================
# EXEMPLE D'UTILISATION
# ============================================================================

if __name__ == '__main__':
    print("=" * 80)
    print("EXEMPLE: Traitement d'une réponse API")
    print("=" * 80)
    
    # Exemple de réponse de l'API
    api_response = {
        "content": """À Paris, vous avez plusieurs options pour trouver des fruits frais.

Les marchés de quartier sont idéaux pour découvrir une variété de fruits de saison. 
Par exemple, le {fg:green|Marché Bastille} et le {fg:green|Marché d'Aligre} offrent 
une large sélection de produits frais.

Les supermarchés comme {fg:blue|Monoprix} et {fg:blue|Carrefour} proposent également 
des fruits, souvent locaux et bio.

Pour une expérience plus raffinée, visitez les épiceries fines comme 
{fg:yellow|La Grande Épicerie}.

Enfin, les {fg:cyan|AMAPs} (Associations pour le Maintien d'une Agriculture Paysanne) 
permettent de s'abonner à des paniers de fruits et légumes directement des producteurs locaux.

Profitez des diverses options pour allier fraîcheur et qualité!"""
    }
    
    print("\n1️⃣  Réponse brute de l'API:")
    print("-" * 80)
    print(api_response['content'][:200] + "...")
    
    print("\n2️⃣  Traitement avec MinitelFormatter:")
    print("-" * 80)
    minitel_seq = process_api_response(api_response)
    
    print(f"✓ Séquence créée: {minitel_seq}")
    print(f"✓ Taille: {minitel_seq.length} bytes")
    
    print("\n3️⃣  Prêt à être envoyé au Minitel!")
    print("-" * 80)
    print("send_to_minitel(minitel_seq)")
    
    # Afficher le texte propre
    formatter = MinitelFormatter()
    clean = formatter.strip_tags(api_response['content'])
    print("\n4️⃣  Texte propre (sans tags):")
    print("-" * 80)
    print(clean[:150] + "...")
    
    print("\n" + "=" * 80)
    print("✅ Exemple réussi!")
    print("=" * 80)
