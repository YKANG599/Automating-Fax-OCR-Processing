import os
import pytesseract
from transformers import pipeline, BertTokenizer, BertForSequenceClassification

# Paths
TESSERACT_PATH = r'C:\Users\Kangy\Desktop\20250704_CHSFaxOCRCleanVer\Tools\Packages\Tesseract-OCR\tesseract.exe'
POPPLER_PATH = r"C:\Users\Kangy\Desktop\20250704_CHSFaxOCRCleanVer\Tools\Packages\Release-24.08.0-0\poppler-24.08.0\Library\bin"
MODEL_PATH = r'C:\Users\Kangy\Desktop\20250704_CHSFaxOCRCleanVer\Tools\Model\v2_ClinicalBERT_saved_trained_model'
FOLDER_PATH = PDF_PATH = r'C:\Users\Kangy\Desktop\20250704_CHSFaxOCRCleanVer\Data_IN'
OUTPUT_PATH = r'C:\\Users\\Kangy\\Downloads\\Fax OCR\\Temp Outputs'
NO_RESULTS_PATH = os.path.join(OUTPUT_PATH, 'No Testing Results')
RDNF_PATH = os.path.join(OUTPUT_PATH, 'RDNF')
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
MODEL = BertForSequenceClassification.from_pretrained(MODEL_PATH)
TOKENIZER = BertTokenizer.from_pretrained(MODEL_PATH)
NLP = pipeline("document-question-answering", model="impira/layoutlm-document-qa")

# Paths for disease group classifications    
BUCKET_PATHS = {
    "Heps": os.path.join(OUTPUT_PATH, "Heps"),
    "STI": os.path.join(OUTPUT_PATH, "STI"),
    "Measles": os.path.join(OUTPUT_PATH, "Measles"),
    "Respiratory": os.path.join(OUTPUT_PATH, "Respiratory"),
    "CID": os.path.join(OUTPUT_PATH, "CID"),
    "TB": os.path.join(OUTPUT_PATH, "TB"),
    "Other": os.path.join(OUTPUT_PATH, "Other")
}

# Questions for retrieving the health number
HEALTH_NUMBER_QUESTIONS = [
    "What is the health card number?",
    "What is the health insurance number?",
    "What is the HIN?",
    "What is the HCN?",
    "What is the health insurance #?",
    "What is the health card #?",
    "What is the health number?",
    "What is the health #?"
    
    ### NEW: OINP number
    "What is the OHIP number?",
    "Extract the OHIP number",
    "What is the Ontario Health Card number?",
    "Find the OHIP or health card number",

]

# Questions for retrieving the outbreak number
OUTBREAK_QUESTIONS = [
    "What is the outbreak?",
    "What is the outbreak number?",
    "What is the outbreak #?",
    "What is the OBTK?",
    "What is the OBTK number?",
    "What is the OBTK #?"
]

# Questions for retrieving the date
DATE_QUESTIONS = [
    "What is the date?", 
    "What is the date received?"
    ]

### New: Questions for retrieving the report date from RDNF
RDNF_DATE_QUESTIONS = [
    "What is the report date?",
    "What is the date of notification?",
    "When was the disease reported?",
    "What is the specimen collection date?"
]

### New: Questions for retrieving the disease name from RDNF
RDNF_DISEASE_QUESTIONS = [
    "What disease is being reported?",
    "Which disease is indicated?",
    "What is the name of the disease?"
]

### New: Questions for retrieving the Sample ID
SAMPLE_ID_QUESTIONS = ["What is the sample ID?", "Sample identifier?"]
