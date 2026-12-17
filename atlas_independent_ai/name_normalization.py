import unicodedata

def normalize_name(value: str) -> str:
    if not isinstance(value, str):
        raise TypeError("Input must be a string")
    
    # Normalize to NFKD form to separate characters and combining marks
    nfkd_form = unicodedata.normalize('NFKD', value)
    
    # Remove combining marks
    no_marks = ''.join(c for c in nfkd_form if not unicodedata.combining(c))
    
    # Casefold to handle case insensitivity
    casefolded = no_marks.casefold()
    
    # Collapse all whitespace
    collapsed_whitespace = ' '.join(casefolded.split())
    
    return collapsed_whitespace
