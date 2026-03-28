import cv2
import pytesseract
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
import numpy as np

# Ρύθμιση διαδρομής Tesseract - Βεβαιωθείτε ότι είναι αυτή η διαδρομή
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

app = Flask(__name__)
CORS(app)

def process_logic(text, height):
    results = []
    
    # ΕΝΙΣΧΥΜΕΝΑ PATTERNS: Αναγνωρίζουν Φ, S, 0, O, F, d
    # Για Κύριο Οπλισμό (π.χ. 4Φ20, 4S20, 4020)
    rebar_pattern = r'(\d+)\s*[Φ|φ|d|D|F|f|S|s|0|O|o]\s*(\d+)'
    
    # Για Συνδετήρες (π.χ. Φ8/20, SΦ8/20, 8/20)
    stirrup_pattern = r'[S|s|Φ|φ|d|D|F|f|0|O|o]*\s*(\d+)\s*/\s*(\d+)'

    # 1. Εύρεση Κύριου Οπλισμού
    rebars = re.findall(rebar_pattern, text)
    for i, match in enumerate(rebars):
        pcs = int(match[0])
        dia = int(match[1])
        if dia >= 10: # Κύριος οπλισμός συνήθως > 10mm
            shape = "Ι (Ευθύγραμμο)"
            length = float(height) + 1.50 # Ύψος + Αναμονές
            weight_per_m = (dia**2) * 0.00617
            total_weight = length * pcs * weight_per_m
            
            results.append({
                "id": len(results) + 1,
                "shape": shape,
                "phi": dia,
                "length": round(length, 2),
                "pcs_per_elem": pcs,
                "total_pcs": pcs,
                "weight_per_m": round(weight_per_m, 3),
                "total_weight": round(total_weight, 2)
            })

    # 2. Εύρεση Συνδετήρων
    stirrups = re.findall(stirrup_pattern, text)
    for i, match in enumerate(stirrups):
        dia = int(match[0])
        step = int(match[1])
        if dia <= 12: # Συνδετήρες συνήθως <= 12mm
            shape = "□ (Συνδετήρας)"
            # Υπολογισμός τεμαχίων βάσει βήματος
            pcs = int((float(height) * 100) / step) + 1
            length = 1.20 # Μέσο μήκος συνδετήρα (ενδεικτικό)
            weight_per_m = (dia**2) * 0.00617
            total_weight = length * pcs * weight_per_m
            
            results.append({
                "id": len(results) + 1,
                "shape": shape,
                "phi": dia,
                "length": length,
                "pcs_per_elem": pcs,
                "total_pcs": pcs,
                "weight_per_m": round(weight_per_m, 3),
                "total_weight": round(total_weight, 2)
            })
            
    return results

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'image' not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    
    file = request.files['image']
    height = request.form.get('height', 3.0)
    
    # Μετατροπή εικόνας για επεξεργασία
    img_array = np.frombuffer(file.read(), np.uint8)
    img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
    
    # OCR Ανάλυση με Ελληνικά και Αγγλικά
    text = pytesseract.image_to_string(img, lang='grc+eng')
    print("--- AI DETECTED TEXT ---")
    print(text)
    print("------------------------")
    
    data = process_logic(text, height)
    return jsonify(data)

if __name__ == '__main__':
    print("--- OPLISMOS AI SERVER RUNNING ---")
    app.run(debug=True, port=5000)