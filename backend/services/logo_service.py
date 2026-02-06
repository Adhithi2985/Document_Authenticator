import cv2
import numpy as np
import os

class LogoVerifier:
    def __init__(self, reference_dir="reference_logos"):
        self.reference_dir = reference_dir
        self.orb = cv2.ORB_create(nfeatures=1000)
        self.matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
        self.references = self._load_references()

    def _load_references(self):
        refs = {}
        if not os.path.exists(self.reference_dir):
            os.makedirs(self.reference_dir, exist_ok=True)
            return refs
            
        for filename in os.listdir(self.reference_dir):
            if filename.endswith((".png", ".jpg", ".jpeg")):
                path = os.path.join(self.reference_dir, filename)
                img = cv2.imread(path, 0)
                if img is not None:
                    kp, des = self.orb.detectAndCompute(img, None)
                    refs[filename] = {"kp": kp, "des": des, "img": img}
        return refs

    def verify_logo(self, document_path, doc_type=None):
        """
        Scans document for logos in the reference database.
        Returns matches with confidence.
        """
        doc_img = cv2.imread(document_path, 0)
        if doc_img is None or not self.references:
            return []
            
        # SPEED OPTIMIZATION: Resize document for logo scanning
        # 600px is more than enough for ORB to find logos and saves 80% CPU time
        max_dim = 600
        h, w = doc_img.shape[:2]
        if max(h, w) > max_dim:
            scale = max_dim / max(h, w)
            doc_img = cv2.resize(doc_img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

        kp_doc, des_doc = self.orb.detectAndCompute(doc_img, None)
        if des_doc is None:
            return []
            
        results = []
        for name, ref_data in self.references.items():
            # SPEED OPTIMIZATION: Filter logos by document type if provided
            logo_key = name.split(".")[0].lower()
            if doc_type and doc_type != "other":
                # Only check logos relevant to the doc type
                # e.g. for 'income_tax', check 'pan' or 'emblem'
                # for 'bank_statement', check 'icici', 'hdfc', etc.
                is_relevant = False
                if doc_type == "pan" and ("pan" in logo_key or "emblem" in logo_key or "income" in logo_key): is_relevant = True
                elif doc_type == "bank_statement" and any(bank in logo_key for bank in ["icici", "hdfc", "sbi", "axis"]): is_relevant = True
                
                if not is_relevant: continue

            matches = self.matcher.match(ref_data["des"], des_doc)
            # Sort matches by distance
            matches = sorted(matches, key=lambda x: x.distance)
            
            # Heuristic: Good matches have small distance
            good_matches = [m for m in matches if m.distance < 50]
            
            if len(good_matches) > 15: # Threshold for a match
                confidence = min(1.0, len(good_matches) / 50.0)
                results.append({
                    "logo": name.split(".")[0],
                    "confidence": confidence,
                    "status": "Verified" if confidence > 0.7 else "Suspicious Match"
                })
                
        return results

# Singleton instance
verifier = LogoVerifier()

def verify_document_logos(image_path: str, doc_type: str = None):
    return verifier.verify_logo(image_path, doc_type=doc_type)
