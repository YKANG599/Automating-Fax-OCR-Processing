# Introduction
This project automates faxed medical document processing using OCR and DQA, classifying forms and lab results, organizing them into structured folders, and generating a summary CSV for tracking.

# Development Environment

- **Python version:** 3.9.13  
- **pip version:** 25.0.1  
- All required packages and versions are listed in [`requirements.txt`]

# Feature Overview
## Input Handling & Preprocessing
- The system processes multi-page fax documents in PDF format.

- Each PDF page is converted to a high-resolution image using pdf2image for OCR processing.

- Tesseract OCR is used to extract printed text, with optional image rotation to improve readability.

## NLP-Based Field Extraction

- A fine-tuned ClinicalBERT model with the Hugging Face transformers.pipeline is used for document-question-answering (DQA).

- This extracts key fields such as: Health Insurance Number (HIN) / OHIP; Outbreak Number (OBK); Sample ID; Report Date (normalized with the dateutil library)


## RDNF Detection and Classification
- The system automatically detects whether a document is a Reportable Diseases Notification Form (RDNF) using OCR text pattern matching.

- RDNFs are further classified into two subtypes. The system distinguishes printed from handwritten forms by analyzing Tesseract’s OCR confidence scores. If the form is printed, the system performs additional structured extraction to capture the report date using the DQA model.

## Disease Classification and Bucketing
- Keyword-Based Classifier: 
  Uses curated disease keyword sets to assign documents to clinical buckets according to the AI Inbox Flowchart.
- Page Grouping Logic: 
  - Each page is converted into an image and analyzed independently using OCR and a DQA model to extract: HIN, OBK, Sample ID, Report Date. 
  - A new PDF group is started when a page with a valid HIN or Sample ID is detected.  
  - Subsequent pages with the same HIN and Sample ID are added to the current PDF group.If either value changes, a new group is started. 
  - Pages with no test-related content or missing both HIN and Sample ID are
treated as non-informative and grouped as follows:
    - If the page is the first in the fax, it is held temporarily and later appended
to the first PDF group.
    - If it appears later in the fax, it is appended to the most recent PDF group.

This grouping logic ensures that:
- Pages for the same patient undergoing tests for multiple diseases are separated appropriately.
- Grouping can proceed even if HIN is missing or not detected on some pages.
  
## Console Logs and CSV Output Summary
During PDF processing, the script prints a log line for each page indicating the extracted HIN, Sample ID, and OBK.

In addition to the console log, a CSV summary file is also generated, containing metadata for each grouped PDF, including page numbers, classification result, bucket, and extracted identifiers.

## PDF Naming Convention Examples

- Printed RDNF:
  - 03-12-2025_LifeLabs_RDNF_Printed.pdf
- Handwritten RDNF:
  - LifeLabs_RDNF_Handwritten.pdf
- Non-RDNF Documents (with Outbreak Number)
  - 02-28-2025_OBTK_00421_MyFaxFile_Pages_5.pdf
- Non-RDNF Documents (no Outbreak Number):
  - 02-28-2025_MyFaxFile_Pages_1-2-3.pdf