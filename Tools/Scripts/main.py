import pytesseract
from pdf2image import convert_from_path
import os
import fitz
import shutil

# Everything from following is made custom for the project
from utils import convert_date, is_numeric_ignore_spaces
from regex_extraction import cid_urgent_extract_lines, pregnancy_extract_lines
from document_classification_utils import (process_rdnf_check, predict, 
                                           classify_results, bucket_classification)
from config import (NLP, TESSERACT_PATH, HEALTH_NUMBER_QUESTIONS, OUTBREAK_QUESTIONS, DATE_QUESTIONS,SAMPLE_ID_QUESTIONS,
                    NO_RESULTS_PATH, RDNF_PATH, BUCKET_PATHS, POPPLER_PATH, OUTPUT_PATH, FOLDER_PATH)

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
import pandas as pd


### New: collect output for CSV summary
results_summary = []

### New: extract sample id
def extract_sample_id_dqa(image_path):
    best = {"answer": None, "score": 0}
    for q in SAMPLE_ID_QUESTIONS:
        res = NLP(image_path, q)
        if res:
            top = max(res, key=lambda x: x['score'])
            if top['score'] > best['score']:
                best = top
    return best['answer'] if best['score'] > 0.8 else None


def process_fax_pdf(pdf_path, poppler_path, output_folder, rdnf_path, no_results_path, bucket_paths, results_summary):
    rdnf_detected, rdnf_type = process_rdnf_check(pdf_path, poppler_path, output_folder, rdnf_path)
    if rdnf_detected:
        return

    images = convert_from_path(pdf_path, poppler_path=poppler_path)

    ### New: Initialize tracking variables
    extracted_texts = []  # OCR text per page
    groups = []  # Holds grouped results (by health number / sample ID)
    last_group = None
    no_testing_pages = [] # Pages with no results
    date_from_page = "No_Date"
    pending_pages = []  # Holds pages before first HIN is found
    found_first_group = False


    for i, image in enumerate(images):
        image_path = os.path.join(output_folder, f'page_{i+1}.png')
        image.save(image_path, 'PNG')
        text = pytesseract.image_to_string(image)
        extracted_texts.append(text)

        # Determine if this is a non-informative page (no test content, HIN, or Sample ID)
        sample_id = extract_sample_id_dqa(image_path)
        sample_id = sample_id or "UnknownSample"
        best_hn = {"answer": None, "score": 0}
        for q in HEALTH_NUMBER_QUESTIONS:
            res = NLP(image_path, q)
            if res:
                best = max(res, key=lambda x: x['score'])
                if best['score'] > best_hn['score']:
                    best_hn = best
        raw_health_answer = best_hn['answer']
        health_score = best_hn['score']
        health_number = raw_health_answer.replace(" ", "") if health_score >= 0.9 and is_numeric_ignore_spaces(raw_health_answer) else None

        test_related = predict(text) == 1
        informative_page = test_related and (health_number or sample_id)

        ### New: Handle non-informative pages
        if not informative_page:
            if not found_first_group:
                pending_pages.append(i)  # first page, hold until we get a valid one
            elif last_group:
                last_group["pages"].append(i)  # later pages, append to last valid group
            continue

        # Extract date
        best_date_result = {"answer": None, "score": 0}
        for q in DATE_QUESTIONS:
            res = NLP(image_path, q)
            best = max(res, key=lambda x: x['score'])
            if best['score'] > best_date_result['score']:
                best_date_result = best
        date_from_page = best_date_result['answer'] if best_date_result['answer'] else "No_Date"


        # Extract outbreak
        best_ob = {"answer": None, "score": 0}
        for q in OUTBREAK_QUESTIONS:
            res = NLP(image_path, q)
            best = max(res, key=lambda x: x['score'])
            if best['score'] > best_ob['score']:
                best_ob = best
        raw_outbreak_answer = best_ob['answer']
        outbreak_score = best_ob['score']
        if outbreak_score >= 0.9999 and raw_outbreak_answer.strip():
            outbreak_number = raw_outbreak_answer.replace(" ", "")
        else:
            outbreak_number = None

        ### New: Print Log
        print(f"[Page {i+1}] Health Number: {health_number} | Sample ID: {sample_id} | Outbreak: {outbreak_number}")

        ### New: Grouping logic
        if not found_first_group:
            if i not in pending_pages:
                 pending_pages.append(i)

        if not last_group:
            start_new_group = True
        elif last_group["health_number"] != health_number:
            start_new_group = True
        elif last_group.get("sample_id") != sample_id:
            start_new_group = True
        else:
            start_new_group = False

        if start_new_group:
            new_group = {
                "health_number": health_number,
                "sample_id": sample_id,
                "pages": list(dict.fromkeys(pending_pages + [i])) if not found_first_group else [i],
                "raw_health_answer": raw_health_answer,
                "health_score": health_score,
                "outbreak_number": outbreak_number,
                "raw_outbreak_answer": raw_outbreak_answer,
                "outbreak_score": outbreak_score
            }
            groups.append(new_group)
            last_group = new_group
            found_first_group = True
            pending_pages = []
        else:
            last_group["pages"].append(i)

    # Save "No Testing" Pages
    if no_testing_pages:
        no_results_pdf = fitz.open()
        pdf_document = fitz.open(pdf_path)
        for p in no_testing_pages:
            no_results_pdf.insert_pdf(pdf_document, from_page=p, to_page=p)
        try:
            date_str = convert_date(date_from_page)
        except Exception:
            date_str = "UnknownDate"
        base_name = os.path.basename(pdf_path).replace(".pdf", "")
        filename = f"{date_str}_{base_name}_No_Testing_Results.pdf"
        os.makedirs(no_results_path, exist_ok=True)
        no_results_pdf.save(os.path.join(no_results_path, filename))
        no_results_pdf.close()

    # Save Each Group
    pdf_document = fitz.open(pdf_path)
    base_name = os.path.basename(pdf_path).replace(".pdf", "")
    for group in groups:
        health_number = group["health_number"]
        pages = group["pages"]
        outbreak = group["outbreak_number"]
        text = "\n".join([extracted_texts[p] for p in pages])
        lines = [line for p in pages for line in extracted_texts[p].split('\n')]
        classified = classify_results(lines)
        bucket = list(bucket_classification(text))[0]
        base_path = bucket_paths[bucket]

        if bucket == "CID":
            urgency = "High Urgency" if cid_urgent_extract_lines(text) else "Low Urgency"
            result = "Negative Results"
            if any(c == "Positive" for _, c in classified):
                result = "Positive Results"
            base_path = os.path.join(base_path, urgency, result)

        elif bucket == "Heps":
            preg = "Pregnant" if pregnancy_extract_lines(text) else "Not Pregnant"
            result = "Negative Results"
            if any(c == "Positive" for _, c in classified):
                result = "Positive Results"
            base_path = os.path.join(base_path, result, preg)

        elif bucket == "Respiratory":
            result = "Negative Results"
            if any(c == "Positive" for _, c in classified):
                result = "Positive Results"
            if outbreak:
                base_path = os.path.join(base_path, "Outbreak Related", result)
            else:
                base_path = os.path.join(base_path, "Non Outbreak Related", result)

        else:
            result = "Negative Results"
            if any(c == "Positive" for _, c in classified):
                result = "Positive Results"
            base_path = os.path.join(base_path, result)

        os.makedirs(base_path, exist_ok=True)
        new_pdf = fitz.open()
        for p in pages:
            new_pdf.insert_pdf(pdf_document, from_page=p, to_page=p)

        page_str = "-".join(str(p+1) for p in pages)
        date_str = convert_date(date_from_page)
        filename = (
            f"{date_str}_OBTK_{outbreak[-5:]}_{base_name}_Pages_{page_str}.pdf"
            if outbreak else f"{date_str}_{base_name}_Pages_{page_str}.pdf"
        )
        out_path = os.path.join(output_folder, filename)
        new_pdf.save(out_path)
        new_pdf.close()

        final_path = os.path.join(base_path, filename)
        shutil.move(out_path, final_path)

        results_summary.append({
            "filename": os.path.basename(pdf_path),
            "page_numbers": page_str,
            "health_number_used": health_number,
            "health_number_raw": group["raw_health_answer"],
            "health_number_score": round(group["health_score"], 4),
            "outbreak_number_used": outbreak if outbreak else "NA",
            "outbreak_number_raw": group["raw_outbreak_answer"],
            "outbreak_number_score": round(group["outbreak_score"], 4),
            "classification": result,
            "bucket": bucket,
            "final_path": final_path
        })

    pdf_document.close()

    for file in os.listdir(output_folder):
        if file.startswith("page_") and file.endswith(".png"):
            os.remove(os.path.join(output_folder, file))

    print(f"Processed: {os.path.basename(pdf_path)}")



#  MAIN LOOP
for file in os.listdir(FOLDER_PATH):
    if file.lower().endswith(".pdf"):
        pdf_path = os.path.join(FOLDER_PATH, file)
        process_fax_pdf(pdf_path, POPPLER_PATH, OUTPUT_PATH, RDNF_PATH, NO_RESULTS_PATH, BUCKET_PATHS, results_summary)  # MODIFIED: pass results_summary

print("All files processed.")

### New: Export CSV
summary_df = pd.DataFrame(results_summary)
csv_path = os.path.join(OUTPUT_PATH, "fax_summary.csv")
summary_df.to_csv(csv_path, index=False)
print(f"CSV summary saved to: {csv_path}")

