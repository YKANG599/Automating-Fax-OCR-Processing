import pytesseract
import torch
from pdf2image import convert_from_path
import os
import re
import shutil
from regex_extraction import rdnf_extract_lines
from config import MODEL, TOKENIZER, TESSERACT_PATH, RDNF_DATE_QUESTIONS,RDNF_DISEASE_QUESTIONS,NLP
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
from utils import convert_date
from kraken import binarization, pageseg, rpred


def classify_results(lines):
    """
    Classifies lines of text based on the presence of specific keywords indicating positive, negative, or neutral results.

    Parameters:
    lines (list of str): The lines of text to be classified.

    Returns:
    list of tuple: Each tuple contains a line of text and its classification ('Positive', 'Negative', or 'Neutral').
    """
    results = []
    for line in lines:
        if re.search(r'(?=.*\bnegative\b)(?=.*\bpositive\b).*', line, re.IGNORECASE):
            results.append((line, "Positive"))
        elif re.search(r'not detected|negative|notdetected|not isolated', line, re.IGNORECASE):
            results.append((line, "Negative"))
        elif re.search(r'detected|positive|reactive|growth|identified', line, re.IGNORECASE):
            results.append((line, "Positive"))
        else:
            results.append((line, "Neutral"))
    return results

def predict(text):
    """
    Predicts the class of the given text using a pre-trained model.

    Parameters:
    text (str): The input text to be classified.

    Returns:
    int: The predicted class index.
    """
    inputs = TOKENIZER(text, return_tensors = "pt", padding = True, truncation = True, max_length = 512)
    outputs = MODEL(**inputs)
    predictions = torch.nn.functional.softmax(outputs.logits, dim=-1)
    predicted_class = torch.argmax(predictions, dim=-1).item()
    return predicted_class



### New: classify the RDNF as handwritten or printed using OCR confidence scores.
def classify_rdnf_style(image):

    try:
        data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
        confidences = [int(conf) for conf in data['conf'] if conf != '-1']
        if not confidences:
            return "unknown"
        avg_conf = sum(confidences) / len(confidences)
        print(avg_conf)

        return "handwritten" if avg_conf < 53 else "printed"
    except Exception as e:
        print(f"[Warning] Failed to classify RDNF style: {e}")
        return "unknown"


### New: Detects RDNF, classifies it, extracts date if printed, and saves it.
def process_rdnf_check(pdf_path, poppler_path, output_folder, rdnf_path):
    images = convert_from_path(pdf_path, poppler_path=poppler_path)

    for i, image in enumerate(images):
        image_path = os.path.join(output_folder, f'page_{i + 1}.png')
        image.save(image_path, 'PNG')

        for angle in [0, 90, 180, 270]:
            rotated_image = image.rotate(angle, expand=True)
            text = pytesseract.image_to_string(rotated_image)

            if 'Reportable Diseases Notification Form' in text or \
               re.search(r"report.*disease.*notification.*form", text, re.IGNORECASE):

                rdnf_type = classify_rdnf_style(rotated_image)
                base_name = os.path.basename(pdf_path).replace(".pdf", "")

                # For printed forms, try to extract the report date
                if rdnf_type == "printed":
                    # Extract report date using DQA
                    best_date = {"answer": None, "score": 0}
                    for q in RDNF_DATE_QUESTIONS:
                        res = NLP(image_path, q)
                        if res:
                            top = max(res, key=lambda x: x['score'])
                            if top['score'] > best_date['score']:
                                best_date = top

                    raw_date = best_date["answer"] if best_date["answer"] else "UnknownDate"
                    formatted_date = convert_date(raw_date)  # uses MM-DD-YYYY converter

                    # Printed name convention
                    filename = f"{formatted_date}_{base_name}_RDNF(printed).pdf".replace(" ", "_")

                else:
                    # Handwritten name convention
                    filename = f"{base_name}_RDNF(handwritten).pdf"

                # Create destination directory for the classified type (printed/handwritten)
                dest_dir = os.path.join(rdnf_path, rdnf_type)
                os.makedirs(dest_dir, exist_ok=True)
                shutil.copy(pdf_path, os.path.join(dest_dir, filename))

                # Print processing result for logging
                print_msg = f"Processed RDNF ({rdnf_type}) | Saved as: {filename}"
                if rdnf_type == "printed":
                    print_msg = f"Processed RDNF ({rdnf_type}) | Date: {formatted_date} | Saved as: {filename}"
                print(print_msg)

                return True, rdnf_type

    return False, None


def bucket_classification(text):
    buckets = {
        "Heps": ["Hepatitis B", "Hepatitis C"],
        "STI": ["Chlamydia", "Gonorrhea", "Syphilis", "HIV", "Ophthamlia Neonatorum", "Chancroid", "Haemophilus Ducreyi", "H. Ducreyi",
                "Chlamydia Trachomatis", "Neisseria Gonorrhoeae", "O. Neonatorum", "Treponema Pallidum", "Human Immunodeficiency Virus"],
        "Measles": ["Measles"],
        "Respiratory": ["Adenovirus", "Coronavirus", "COVID", "COVID 19", "Enterovirus", "Influenza A", "Influenza B", 
                        "Human Metapneumovirus", "Parainfluenza Virus", "Rhinovirus", "RSV"],
        "TB": ["Acid Fast Bacilli", "AFB", "Mycobacterium", "Mycobacterial Culture", "Tuberculosis"],
        "CID": ["Acute Flaccid Paralysis", "Amebiasis", "Anaplasmosis", "Anthrax", "Babesiosis", "Blastomycosis", "Botulism", 
                "Brucellosis", "Candida Auris", "Campylobacter", "Cryptosporidiosis", "Cyclosporiasis", "Diphtheria", "E. Coli", 
                "Encephalitis", "Giardiasis", "Haemophilus", "Haemophilus Influenzae Disease", "Haemophilus Influenzae", 
                "Legionellosis", "Listeriosis", "Lyme Disease", "Meningococcal", "Monkeypox", "Mpox", "Orthopox", "Paratyphoid", 
                "Pertussis", "Plague", "Poliomyelitis", "Q Fever", "Rabies", "Rubella", "Salmonellosis", "Shigellosis", 
                "Tetanus", "Clostridium tetani", "Clostridium tetanis", "Trichinosis", "Tularemia", "Typhoid", "Varicella", 
                "West Nile", "Yersiniosis", "Salmonella enterica ser. Typhi", "Enterovirus D68", "Entamoeba Histolytica", 
                "Anaplasmosis Phagocytophilum", "Bacillus Anthracis", "Babesia", "Blastomyces Dermatitidis", "Blastomyces Gilchristii", 
                "Clostridium Botulinum", "Brucella Species", "Candida Auris", "C. Auris", "Campylobacter Species", "Vibrio Cholerae", 
                "Cryptosporidium", "Cyclospora Cayetanensis", "Corynebacterium Diphtheriae", "Echinococcus Multilocularis", "SFBI", 
                "Giardia Lamblia", "Streptococcus Pyogenes", "Haemophilus Influenzae Disease", "Hantavirus", "Ebola", "Lassa", "Marburg", 
                "Legionella", "Mycobacterium Leprae", "Listeria monocytogenes", "Borrelia burgdorferi", "Neisseria meningitidis", 
                "Gram Negative Diplococci", "Monkeypox Virus", "Orthopox", "Orthopoxvirus", "Poxvirus", "Salmonella Paratyphi A", 
                "Salmonella Paratyphi B", "Salmonella Paratyphi C", "Bordetella Pertussis", "Yersinia Pestis", "Polio", "Powassan Virus", 
                "Coxiella Burnetii", "Shigella Species", "Variola Virus", "Group B Streptococcus", "Streptococcus Pneumoniae", "Clostridium Tetani", 
                "Creutzfeld-Jakob Disease", "CJD", "Trichinella", "Francisella Tularensis", "Salmonella typhi, Salmonella Enterica ser. Typhi", 
                "Varicella-Zoster Virus", "VZV", "Yersinia Species"]

    }
    matched = set()
    t = text.lower()
    for bucket, keywords in buckets.items():
        if any(k.lower() in t for k in keywords):
            matched.add(bucket)
    if not matched:
        matched.add("Other")
    return matched