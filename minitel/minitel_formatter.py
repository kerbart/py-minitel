#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MinitelFormatter - Convertit les tags de couleur {fg:color bg:color|texte}
en séquences Minitel valides
"""

import re
from .sequence import Sequence


class MinitelFormatter:
    """Parse et formate du texte avec tags Minitel en séquences valides"""

    # Codes de contrôle Minitel (depuis constants.py)
    ESCAPE = 0x1B
    FG_COLOR_BASE = 0x40  # foreground: ESCAPE + (0x40 + color_code)
    BG_COLOR_BASE = 0x50  # background: ESCAPE + (0x50 + color_code)

    # Mapping des noms de couleur vers codes Minitel (0-7)
    COLOR_MAP = {
        'black': 0x00,
        'red': 0x01,
        'green': 0x02,
        'yellow': 0x03,
        'blue': 0x04,
        'magenta': 0x05,
        'cyan': 0x06,
        'white': 0x07,
    }
    
    # Pattern pour détecter les tags: {fg:color bg:color|texte}
    TAG_PATTERN = re.compile(r'\{([^|]+)\|([^}]+)\}')
    
    def __init__(self, minitel_instance=None):
        """
        Initialise le formatter.
        
        :param minitel_instance: 
            Instance Minitel pour utiliser ses méthodes de couleur.
            Si None, utilise les codes bruts.
        """
        self.minitel = minitel_instance
    
    def parse_attributes(self, attr_str):
        """
        Parse une chaîne d'attributs: "fg:red bg:blue"
        Retourne un dict {fg: 'red', bg: 'blue'}
        """
        attrs = {'fg': None, 'bg': None}
        
        for attr in attr_str.split():
            if ':' in attr:
                key, value = attr.split(':', 1)
                if key in ['fg', 'bg']:
                    attrs[key] = value.lower()
        
        return attrs
    
    def format_text(self, text):
        """
        Formate le texte en remplaçant les tags par des séquences Minitel.

        Exemple:
            Input:  "Bienvenue sur {bg:blue fg:white|Minitel Online}!"
            Output: Sequence avec couleurs appliquées
        """
        result = Sequence()
        last_end = 0

        for match in self.TAG_PATTERN.finditer(text):
            # Ajouter le texte avant le tag (sans couleur)
            if match.start() > last_end:
                result.add(text[last_end:match.start()])

            # Parser les attributs et le texte du tag
            attr_str = match.group(1)  # "fg:red bg:blue"
            content = match.group(2)   # "texte"

            attrs = self.parse_attributes(attr_str)

            # Créer une Sequence avec les codes de couleur Minitel corrects
            colored_seq = self._create_colored_sequence(content, attrs)
            result.add(colored_seq)
            last_end = match.end()

        # Ajouter le texte restant
        if last_end < len(text):
            result.add(text[last_end:])

        return result
    
    def _create_colored_sequence(self, text, attrs):
        """
        Crée une Sequence avec les codes de couleur Minitel corrects.

        Les codes sont:
        - Foreground: ESCAPE (0x1B) + (0x40 + color_code)
        - Background: ESCAPE (0x1B) + (0x50 + color_code)
        """
        seq = Sequence()

        fg = attrs.get('fg')
        bg = attrs.get('bg')

        # Ajouter les codes de couleur foreground
        if fg:
            fg_code = self.COLOR_MAP.get(fg, 0x07)  # Default: white
            seq.add([self.ESCAPE, self.FG_COLOR_BASE + fg_code])

        # Ajouter les codes de couleur background
        if bg:
            bg_code = self.COLOR_MAP.get(bg, 0x00)  # Default: black
            seq.add([self.ESCAPE, self.BG_COLOR_BASE + bg_code])

        # Ajouter le texte
        seq.add(text)

        return seq
    
    def validate(self, text):
        """
        Valide que le texte ne contient que des tags valides.
        Retourne (is_valid, error_message)
        """
        # Chercher les tags mal formés (ceux qui n'ont pas de |)
        broken_tags = re.findall(r'\{[^}|]*\}|\{[^}]*$', text)

        if broken_tags:
            return False, f"Tags mal formés: {broken_tags}"

        # Vérifier que toutes les couleurs sont valides
        colors_used = re.findall(r'(fg|bg):(\w+)', text)
        for color_type, color in colors_used:
            if color not in self.COLOR_MAP:
                return False, f"Couleur inconnue: {color}"

        return True, None
    
    def strip_tags(self, text):
        """Supprime tous les tags de formatage (pour debug/tests)"""
        return self.TAG_PATTERN.sub(r'\2', text)

    def wrap_smart(self, text, width=40):
        """
        Découpe le texte à une largeur donnée sans casser les tags.

        Les tags comme {fg:color|texte} restent intacts sur la même ligne.

        Args:
            text: Texte contenant potentiellement des tags
            width: Largeur maximale

        Returns:
            Liste de lignes découpées intelligemment
        """
        lines = []
        current_line = ""

        # Diviser par espaces mais garder les tags intacts
        tokens = re.split(r'(\s+|{[^}]+})', text)

        for token in tokens:
            if not token:
                continue

            # Vérifier si ajouter ce token dépasse la largeur
            if len(current_line) + len(token) <= width:
                current_line += token
            else:
                # Token dépasse la largeur
                if current_line:
                    lines.append(current_line)
                    current_line = ""

                # Si le token lui-même est plus long que width, l'ajouter quand même
                # (c'est probablement un tag ou un mot long)
                current_line = token

        if current_line:
            lines.append(current_line)

        return lines


# ============================================================================
# EXEMPLE D'UTILISATION DANS UNE API
# ============================================================================

def format_llm_response(llm_response, minitel_instance=None):
    """
    À appeler après avoir reçu la réponse du LLM.
    Convertit les tags en séquences Minitel.
    
    :param llm_response: Texte brut du LLM avec tags {fg:color|texte}
    :param minitel_instance: Instance Minitel (optionnel)
    :return: Sequence Minitel prête à être envoyée
    """
    formatter = MinitelFormatter(minitel_instance)
    
    # Valider
    is_valid, error = formatter.validate(llm_response)
    if not is_valid:
        print(f"⚠️ Erreur de formatting: {error}")
        # Fallback: envoyer le texte sans couleurs
        return Sequence(formatter.strip_tags(llm_response))
    
    # Formatter
    return formatter.format_text(llm_response)


# ============================================================================
# TESTS
# ============================================================================

if __name__ == '__main__':
    print("=" * 70)
    print("MinitelFormatter - Tests")
    print("=" * 70)
    
    formatter = MinitelFormatter()
    
    # Test 1: Parsing simple
    print("\n1. Test simple color tag:")
    text1 = "Bienvenue sur {fg:cyan|Minitel Online}!"
    print(f"   Input:  {text1}")
    print(f"   Strip:  {formatter.strip_tags(text1)}")
    seq1 = formatter.format_text(text1)
    print(f"   Length: {seq1.length} bytes")
    
    # Test 2: Fond et texte
    print("\n2. Test avec fond:")
    text2 = "Cliquez sur {bg:green fg:black|[Démarrer]}"
    print(f"   Input:  {text2}")
    print(f"   Strip:  {formatter.strip_tags(text2)}")
    seq2 = formatter.format_text(text2)
    print(f"   Length: {seq2.length} bytes")
    
    # Test 3: Plusieurs tags
    print("\n3. Test multiple tags:")
    text3 = "{fg:cyan|MENU}\n- {fg:green|Option 1}\n- {fg:yellow|Option 2}"
    print(f"   Input:  {text3}")
    print(f"   Strip:  {formatter.strip_tags(text3)}")
    seq3 = formatter.format_text(text3)
    print(f"   Length: {seq3.length} bytes")
    
    # Test 4: Validation
    print("\n4. Test validation:")
    valid_text = "Texte {fg:blue|normal}"
    invalid_text = "Texte {fg:purple|invalide}"
    print(f"   Valid '{valid_text}': {formatter.validate(valid_text)}")
    print(f"   Invalid '{invalid_text}': {formatter.validate(invalid_text)}")
    
    # Test 5: Texte sans tags
    print("\n5. Test texte sans tags:")
    text5 = "Texte simple sans couleurs"
    print(f"   Input:  {text5}")
    seq5 = formatter.format_text(text5)
    print(f"   Length: {seq5.length} bytes")
    
    print("\n" + "=" * 70)
    print("✓ Tests complétés")
    print("=" * 70)
