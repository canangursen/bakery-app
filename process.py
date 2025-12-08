import os
import pdfplumber
import pandas as pd
import re
import json

# --- CONFIGURATION ---
PDF_FOLDER = "pdfs"
CSV_FILE = "products.csv"
JS_FILE = "products.js"

def get_category(name):
    name = name.lower()
    if any(x in name for x in ['bread', 'pan', 'baguette', 'hogaza', 'ciabatta', 'rustico', 'barra', 'mollete']):
        return "Bread 🥖"
    if any(x in name for x in ['croissant', 'brioche', 'muffin', 'dot', 'tulip', 'cookie', 'puff', 'hojaldre', 'palm', 'donut', 'suso']):
        return "Pastry/Sweet 🥐"
    if any(x in name for x in ['pizza', 'empanada', 'burger', 'savory', 'spinach', 'cheese', 'frankfurt']):
        return "Savory 🍕"
    if any(x in name for x in ['tarta', 'cake', 'pastel', 'plancha']):
        return "Cakes 🍰"
    return "Other 📦"

def extract_data():
    if not os.path.exists(PDF_FOLDER):
        os.makedirs(PDF_FOLDER)

    data_list = []
    app_data_list = [] 

    files = [f for f in os.listdir(PDF_FOLDER) if f.lower().endswith(".pdf")]
    print(f"Found {len(files)} PDFs. Processing...")

    for filename in files:
        path = os.path.join(PDF_FOLDER, filename)
        try:
            with pdfplumber.open(path) as pdf:
                full_text = ""
                for page in pdf.pages:
                    full_text += page.extract_text() or ""
                
                # --- 1. REFERENCE ---
                ref_match = re.search(r'(?:Reference|Referencia|Ref)[\s.:]*(\d+)', full_text, re.IGNORECASE)
                if ref_match:
                    reference = ref_match.group(1)
                else:
                    file_match = re.search(r'\b(\d{5})\b', filename)
                    reference = file_match.group(1) if file_match else "No Code"

                # --- 2. NAME ---
                name = ""
                name_match = re.search(r'(?:Denominaci[oó]n\s+comercial|Trade\s+Name)[:\s\.]+(.+)', full_text, re.IGNORECASE)
                if name_match:
                    name = name_match.group(1).strip()
                else:
                    name = filename.replace(".pdf", "").replace("_", " ").title()
                    if reference != "No Code": 
                        name = name.replace(reference, "").strip()
                name = name.replace("08174", "").strip()

                # --- 3. INGREDIENTS ---
                ingredients = "See PDF"
                ing_match = re.search(r'(?:Ingredients|Ingredientes|Ingrédients).*?[:\n](.*?)(?:Nutrition|Nutrición|Valores|Substances|Sustancias)', full_text, re.DOTALL | re.IGNORECASE)
                if ing_match:
                    ingredients = ing_match.group(1).replace("\n", " ").strip()

                # --- 4. OILS ---
                oils = []
                oil_map = {
                    "Palm/Palma": ["palm", "palma", "paliste"],
                    "Sunflower/Girasol": ["sunflower", "girasol"],
                    "Olive/Oliva": ["olive", "oliva"],
                    "Rapeseed/Colza": ["rapeseed", "colza", "nabina"],
                    "Coconut/Coco": ["coconut", "coco"]
                }
                for oil_type, keywords in oil_map.items():
                    if any(k in ingredients.lower() for k in keywords):
                        oils.append(oil_type)
                oils_str = ", ".join(oils) if oils else "None specified"

                # --- 5. ALLERGENS ---
                allergens = []
                allergen_map = {
                    "Gluten": ["wheat", "trigo", "barley", "cebada", "rye", "centeno", "oats", "avena", "gluten"],
                    "Milk": ["milk", "leche", "butter", "mantequilla", "cream", "nata", "cheese", "queso", "whey"],
                    "Egg": ["egg", "huevo", "yolk", "yema"],
                    "Nuts": ["nut", "nuez", "almond", "almendra", "hazelnut", "avellana", "pistachio", "pistacho"],
                    "Soya": ["soya", "soy", "soja"],
                    "Mustard": ["mustard", "mostaza"]
                }
                for alg, keys in allergen_map.items():
                    if any(k in ingredients.lower() for k in keys):
                        allergens.append(alg)
                allergen_str = ", ".join(allergens) if allergens else "None Detected"

                # --- 6. LACTOSE FREE CHECK (Restored!) ---
                # If "Milk" is NOT in the allergens list, we assume it is Lactose Free
                is_lactose_free = "Yes"
                if "Milk" in allergens:
                    is_lactose_free = "No"

                # --- 7. ADDITIVES & SALT ---
                additives = re.findall(r'E-?\s?\d{3,4}[a-z]?', ingredients)
                additives = sorted(list(set([x.replace(" ", "").upper() for x in additives])))
                additives_str = ", ".join(additives) if additives else "None"
                
                salt = "N/A"
                salt_match = re.search(r'(?:Salt|Sal).*?(\d+[.,]\d+)\s*g', full_text, re.IGNORECASE)
                if salt_match:
                    salt = salt_match.group(1).replace(",", ".") + "g"

                # --- 8. SPECIAL FILTERS ---
                has_masa_madre = bool(re.search(r'masa\s+madre', full_text, re.IGNORECASE))
                has_protein = bool(re.search(r'(?:fuente|rico|alto\s+contenido)\s+(?:de|en)\s+prote[íi]nas?', full_text, re.IGNORECASE))
                has_fiber = bool(re.search(r'(?:fuente|rico|alto\s+contenido)\s+(?:de|en)\s+fibra|integral', full_text, re.IGNORECASE))

                # --- SAVE DATA ---
                data_list.append({
                    "Reference": reference,
                    "Name": name,
                    "Category": get_category(name),
                    "Ingredients": ingredients,
                    "Oils": oils_str,
                    "Allergens": allergen_str,
                    "LactoseFree": is_lactose_free, # <--- Restored this key!
                    "Additives": additives_str,
                    "Salt": salt,
                    "Contiene masa madre": "Yes" if has_masa_madre else "No",
                    "Fuente de proteinas": "Yes" if has_protein else "No",
                    "Fuente de fibra": "Yes" if has_fiber else "No",
                    "Filename": filename
                })

                app_data_list.append({
                    "code": reference,
                    "name": name,
                    "ingredients": ingredients,
                    "sourdough": has_masa_madre,
                    "protein": has_protein,
                    "fiber": has_fiber
                })

        except Exception as e:
            print(f"Error reading {filename}: {e}")

    # --- WRITE FILES ---
    df = pd.DataFrame(data_list)
    if not df.empty:
        df['Reference'] = df['Reference'].astype(str)
        df.to_csv(CSV_FILE, index=False)
        print(f"Saved detailed Excel data to {CSV_FILE}")
    else:
        print("No data extracted. Check PDF folder.")
    
    with open(JS_FILE, "w", encoding="utf-8") as js_file:
        json_data = json.dumps(app_data_list, indent=4, ensure_ascii=False)
        js_file.write(f"const products = {json_data};")
    
    print(f"Saved app data to {JS_FILE}")

if __name__ == "__main__":
    extract_data()