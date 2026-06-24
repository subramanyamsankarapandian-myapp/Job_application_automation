import os
import json
from pypdf import PdfReader

pdf_path = r"C:\Users\ssank\Downloads\Subramanyam_Sankarapandian_Resume.pdf"
output_text_path = "resume_text.txt"

print(f"Reading PDF from: {pdf_path}")
if not os.path.exists(pdf_path):
    print("Error: Resume PDF not found at the specified path.")
    exit(1)

reader = PdfReader(pdf_path)
full_text = []

for i, page in enumerate(reader.pages):
    text = page.extract_text()
    full_text.append(f"--- Page {i+1} ---")
    full_text.append(text)

extracted_text = "\n".join(full_text)

with open(output_text_path, "w", encoding="utf-8") as f:
    f.write(extracted_text)

print(f"Successfully extracted text and saved to: {output_text_path}")
print(f"Total pages: {len(reader.pages)}")
print("\n--- Resume Preview (First 500 chars) ---")
print(extracted_text[:500])
