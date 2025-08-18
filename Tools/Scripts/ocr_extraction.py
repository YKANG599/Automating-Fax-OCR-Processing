import pytesseract
from pdf2image import convert_from_path
import os
from config import POPPLER_PATH, OUTPUT_PATH, TESSERACT_PATH
pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

def extract_text_from_pdf(pdf_path, poppler_path):
    """
    Extracts text from a PDF by converting pages to images, cropping them, and using OCR.

    Parameters:
    pdf_path (str): Path to the PDF file.
    poppler_path (str): Path to Poppler utilities.

    Returns:
    list of str: Extracted text from each page.
    """
    images = convert_from_path(pdf_path, poppler_path = poppler_path)
    texts = []
    for image in images:
        width, height = image.size
        left = 0
        right = width
        top = (height / 3) - 200
        bottom = height - 100
        cropped_image = image.crop((left, top, right, bottom))
        text = pytesseract.image_to_string(cropped_image)
        texts.append(text)
    return texts

def rdnf_extract_text_from_pdf(pdf_path, poppler_path, output_folder):
    """
    Extracts text from a PDF by converting pages to images, cropping them, and using OCR.
    Saves each page as a temporary image file.

    Parameters:
    pdf_path (str): Path to the PDF file.
    poppler_path (str): Path to Poppler utilities.
    output_folder (str): Path to the folder where temporary images will be saved.

    Returns:
    list of str: Extracted text from each page.
    """
    images = convert_from_path(pdf_path, poppler_path=poppler_path)
    texts = []
    for i, image in enumerate(images):
        image_path = os.path.join(output_folder, f'page_{i+1}.png')
        image.save(image_path, 'PNG')
        
        for angle in [0, 90, 180, 270]:
            rotated_image = image.rotate(angle, expand=True)
            text = pytesseract.image_to_string(rotated_image)
            if 'Reportable Diseases Notification Form' in text:
                break
        texts.append(text)
    return texts