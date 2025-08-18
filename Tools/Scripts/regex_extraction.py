import re

def extract_lines(text):
    """
    Extracts lines from text that contain specific keywords related to detection and results.

    Parameters:
    text (str): The input text from which lines are to be extracted.

    Returns:
    list of str: Lines containing keywords/ phrases.
    """
    pattern = re.compile(r'.*(detected|not detected|detection|positive|negative|reactive|isolated|growth|identified).*', re.IGNORECASE)
    lines = [line.strip() for line in text.split('\n') if pattern.search(line)]
    return lines

def rdnf_extract_lines(text):
    """
    Extracts lines from text that contain specific keywords related to detection and results.

    Parameters:
    text (str): The input text from which lines are to be extracted.

    Returns:
    list of str: Lines containing keywords/ phrases.
    """
    pattern = re.compile(r'.*(Reportable Diseases|Notification Form|Reportable Diseases Notification Form|(Reportable Diseases) Notification Form).*', re.IGNORECASE)
    lines = [line.strip() for line in text.split('\n') if pattern.search(line)]
    return lines

def cid_urgent_extract_lines(text):
    """
    Extracts lines from text that contain specific keywords related to high priority CID diseases.

    Parameters:
    text (str): The input text from which lines are to be extracted.

    Returns:
    list of str: Lines containing keywords/phrases.
    """
    
    pattern = re.compile(
        r'.*('
        r'Enterovirus D68|Bacillus Anthracis|Clostridium Botulinum|Brucella Species|Candida Auris|C. Auris|'
        r'Vibrio Cholerae|Corynebacterium Diphtheriae|SFBI|Streptococcus Pyogenes|'
        r'Haemophilus Influenzae Disease|Hantavirus|Ebola|Lassa|Marburg|'
        r'Orthopox|Orthopoxvirus|Poxvirus|Legionella|Listeria Monocytogenes|'
        r'Neisseria Meningitidis|Gram Negative Diplococci|Monkeypox Virus|Orthopox|Orthopoxvirus|Poxvirus|'
        r'Salmonella Paratyphi A|Salmonella Paratyphi B|Salmonella Paratyphi C|Bordetella Pertussis|'
        r'Shigella Species|Variola Virus|Clostridium Tetani|Creutzfeld-Jakob Disease|CJD|'
        r'Francisella Tularensis|Salmonella Typhi|Salmonella Enterica ser. Typhi|'
        r'Acute Flaccid Paralysis|Anthrax|Botulism|Brucellosis|Candida Auris|Cholera|'
        r'Diphtheria|Escherichia Coli|E.Coli|Verotoxin Producing E.Coli|Food Poisoning|'
        r'Group A Streptococca|Streptococcal Group A|Hantavirus Pulmonary Syndrome|'
        r'Haemophilus Influenzae|Hemorrhagic Fevers|Hepatitis A|Avian Influenza|Legionellosis|'
        r'Listeriosis|Monkeypox|Mpox|Orthopox|Orthopoxvirus|Poxvirus|Meningococcal Disease|'
        r'Mumps|Paralytic Shellfish Poisoning|PSP|Paratyphoid Fever|Pertussis|Whooping Cough|'
        r'Plague|Poliomyelitis Acute|Q Fever|Rabies|Human|Rubella|Congenital Syndrome|'
        r'Shigellosis|Smallpox|Tetanus|Transmissible Spongiform Encephalopathy|Clostridium tetanis|'
        r'TSE|Tularemia|Typhoid Fever|Salmonella enterica ser. Typhi|Yersinia Pestis|Polio|Coxiella Burnetii'
        r').*',
        re.IGNORECASE
    )
    lines = [line.strip() for line in text.split('\n') if pattern.search(line)]
    return lines

def pregnancy_extract_lines(text):
    """
    Extracts lines from text that contain specific keywords related to pregnancy.

    Parameters:
    text (str): The input text from which lines are to be extracted.

    Returns:
    list of str: Lines containing keywords/ phrases.
    """
    pattern = re.compile(r'.*(Prenatal|Perinatal|Gestational|Pregnancy|Antenatal|Pregnant).*', re.IGNORECASE)
    lines = [line.strip() for line in text.split('\n') if pattern.search(line)]
    return lines