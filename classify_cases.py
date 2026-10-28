import json
import os
import re
import argparse
from pathlib import Path
from collections import defaultdict

def classify_case(json_path):
    with open(json_path, 'r', encoding='utf-8') as f:
        try:
            paragraphs = json.load(f)
        except json.JSONDecodeError:
            return None

    if not paragraphs:
        return None

    # Extract all text and statutes for substantive matching
    all_text = " ".join([p.get("text", "") for p in paragraphs]).lower()
    statutes = []
    for p in paragraphs:
        statutes.extend(p.get("statutes", []))
    statutes_str = " ".join(statutes).lower()

    confidence = 0.0
    reason = []
    categories = []

    # REGEX PATTERNS FOR NEW CATEGORIES
    TAX_KW = r"income tax act|customs act|central excise|sales tax act|finance act|value added tax|goods and services tax|gst act"
    CORP_KW = r"companies act|arbitration and conciliation|negotiable instruments|insolvency and bankruptcy|contract act|sebi act|competition act|foreign exchange management"
    CONST_KW = r"constitution of india|article (?:14|19|21|32|226|136)|fundamental right|writ of (?:mandamus|habeas corpus|certiorari|quo warranto|prohibition)|representation of the people act"

    # TAXATION MATCHING
    if re.search(TAX_KW, statutes_str + " " + all_text):
        categories.append("taxation")
        confidence += 0.85
        reason.append("Matched Taxation keywords/statutes.")

    # CORPORATE / ARBITRATION MATCHING
    if re.search(CORP_KW, statutes_str + " " + all_text):
        categories.append("corporate")
        confidence += 0.85
        reason.append("Matched Corporate/Arbitration keywords/statutes.")

    # CONSTITUTIONAL MATCHING
    if re.search(CONST_KW, statutes_str + " " + all_text):
        categories.append("constitutional")
        confidence += 0.85
        reason.append("Matched Constitutional keywords/statutes.")

    year = paragraphs[0].get("year")
    if not year:
        match = re.match(r"(\d{4})_", Path(json_path).stem)
        year = match.group(1) if match else "unknown"

    return {
        "case_id": paragraphs[0].get("case_id", Path(json_path).stem),
        "year": str(year),
        "pdf_path": f"sc_2000_2025/{year}/{Path(json_path).stem}.pdf",
        "json_path": str(json_path).replace("\\", "/"),
        "categories": categories,
        "confidence": round(min(confidence, 1.0), 2),
        "reason": " ".join(reason) if reason else "No matching signals."
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=str, default="normalized_2000_2025_cleaned/cases")
    parser.add_argument("--output-dir", type=str, default="sc_filtered")
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    
    # Clean up old manifests (civil, criminal, consumer)
    print("Cleaning up old civil/criminal manifests...")
    for old_file in Path(args.output_dir).glob("manifest_*.json"):
        os.remove(old_file)
    
    all_files = list(Path(args.input_dir).glob("*.json"))
    print(f"Classifying {len(all_files)} cases into Taxation, Corporate, and Constitutional. This may take a few minutes...")
    
    manifests = defaultdict(list)
    unknown_cases = []

    for idx, f in enumerate(all_files):
        if idx > 0 and idx % 3000 == 0:
            print(f"Processed {idx}/{len(all_files)} cases...")
            
        result = classify_case(f)
        if not result:
            continue
            
        cats = result["categories"]
        if not cats:
            result["categories"] = ["unknown"]
            unknown_cases.append(result)
            continue
            
        # Add to corresponding manifests
        if "taxation" in cats:
            manifests["taxation"].append(result)
        if "corporate" in cats:
            manifests["corporate"].append(result)
        if "constitutional" in cats:
            manifests["constitutional"].append(result)

    print(f"\nWriting manifests to {args.output_dir}...")
    
    for category, items in manifests.items():
        out_path = os.path.join(args.output_dir, f"manifest_{category}.json")
        with open(out_path, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2)
        print(f" - {category.capitalize()}: {len(items)} cases -> {out_path}")

    # Write unknowns
    unknown_path = os.path.join(args.output_dir, "manifest_unknown.json")
    with open(unknown_path, 'w', encoding='utf-8') as f:
        json.dump(unknown_cases, f, indent=2)
    print(f" - Unknown/Other: {len(unknown_cases)} cases -> {unknown_path}")

    print("\nClassification complete!")

if __name__ == "__main__":
    main()
