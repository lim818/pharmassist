import json
from datetime import datetime
from pathlib import Path

class InferenceEngine:
    def __init__(self):
        self.kb = self.load_kb()
        
    def load_kb(self):
        """Load knowledge base from JSON file"""
        with Path(__file__).with_name('knowledge_base.json').open(encoding='utf-8') as file:
            return json.load(file)
    
    def calculate_match_score(self, rule, symptoms_reported):
        """Calculate how well symptoms match a rule"""
        if not rule["symptoms"]:
            return 0
        matched = sum(1 for symptom in rule["symptoms"] if symptom in symptoms_reported)
        return matched / len(rule["symptoms"])
    
    def check_contraindications(self, rule, patient_data):
        """Check all contraindications and return detailed warnings"""
        warnings = []
        safe = True
        
        # Age check
        age_group = "adult" if patient_data["age"] >= 18 else "child"
        if rule["age_group"] != "any" and rule["age_group"] != age_group:
            warnings.append(f"Not suitable for {age_group}s")
            safe = False
        
        # Gender check
        if rule["gender"] != "any" and rule["gender"] != patient_data["gender"]:
            warnings.append(f"Only suitable for {rule['gender']} patients")
            safe = False
        
        # Pregnancy check
        if patient_data["is_pregnant"]:
            if rule["pregnancy"] == "contraindicated":
                warnings.append("CONTRAINDICATED in pregnancy")
                safe = False
            elif rule["pregnancy"] == "caution":
                warnings.append("Use with caution during pregnancy - consult physician")
            elif rule["pregnancy"] == "consult":
                warnings.append("Requires physician consultation for pregnancy use")
        elif rule["pregnancy"] == "required":
            warnings.append("Only for pregnant patients")
            safe = False
        
        # Allergy check
        if rule["allergy"] != ["none"]:
            for allergy in rule["allergy"]:
                if allergy.lower() in [a.lower().strip() for a in patient_data["allergies"]]:
                    warnings.append(f"CONTRAINDICATED - Patient allergic to {allergy}")
                    safe = False
        
        # Gastric condition check
        if patient_data["has_gastric"] and rule["gastric"] == "contraindicated":
            warnings.append("CONTRAINDICATED with gastric conditions")
            safe = False
        elif patient_data["has_gastric"] and rule["gastric"] == "caution":
            warnings.append("Use with caution - patient has gastric issues")
        
        # Check drug interactions
        if patient_data.get("current_medications"):
            interactions = self.check_drug_interactions(
                rule["treatment"]["medicine"], 
                patient_data["current_medications"]
            )
            if interactions:
                warnings.extend(interactions)
                safe = False
        
        return safe, warnings
    
    def check_drug_interactions(self, new_drug, current_medications):
        """Check for drug interactions"""
        interactions = []
        # This would ideally connect to a drug interaction database
        # For now, some common interactions
        interaction_map = {
            "Warfarin": ["Aspirin", "Ibuprofen", "Metformin"],
            "Metformin": ["Alcohol", "Contrast dye"],
            "Amlodipine": ["Simvastatin", "Grapefruit"],
        }
        
        for current_drug in current_medications:
            if new_drug in interaction_map:
                if current_drug in interaction_map[new_drug]:
                    interactions.append(f"INTERACTION WARNING: {new_drug} with {current_drug}")
        
        return interactions
    
    def find_alternatives(self, condition, contraindicated_drugs):
        """Find alternative treatments for a condition"""
        alternatives = []
        for rule in self.kb["rules"]:
            if (rule["condition"] == condition and 
                rule["treatment"]["medicine"] not in contraindicated_drugs):
                alternatives.append(rule["treatment"]["medicine"])
        return alternatives
    
    def diagnose(self, patient_data):
        """Enhanced diagnosis with scoring and safety checks"""
        symptoms_reported = patient_data["symptoms"]
        results = []
        contraindicated_drugs = []
        
        for rule in self.kb["rules"]:
            # Calculate symptom match score
            match_score = self.calculate_match_score(rule, symptoms_reported)
            
            if match_score > 0:  # At least one symptom matches
                # Check all contraindications
                safe, warnings = self.check_contraindications(rule, patient_data)
                
                if not safe:
                    contraindicated_drugs.append(rule["treatment"]["medicine"])
                
                # Find alternatives if needed
                alternatives = []
                if not safe:
                    alternatives = self.find_alternatives(
                        rule["condition"], 
                        contraindicated_drugs
                    )
                
                result = {
                    "condition": rule["condition"],
                    "match_score": match_score,
                    "matched_symptoms": [s for s in rule["symptoms"] if s in symptoms_reported],
                    "is_safe": safe,
                    "warnings": warnings,
                    "treatment": rule["treatment"] if safe else None,
                    "alternatives": alternatives,
                    "severity": rule.get("severity", "moderate"),
                    "urgency": rule.get("urgency", "routine")
                }
                results.append(result)
        
        # Sort by match score (best matches first)
        results.sort(key=lambda x: x["match_score"], reverse=True)
        
        # If no matches found
        if not results:
            results.append({
                "condition": "No specific condition identified",
                "match_score": 0,
                "matched_symptoms": [],
                "is_safe": False,
                "warnings": ["Symptoms do not match any known conditions in the system"],
                "treatment": None,
                "alternatives": [],
                "severity": "unknown",
                "urgency": "consult physician",
                "recommendation": "Please consult a healthcare professional for proper evaluation"
            })
        
        return results
    
    def generate_report(self, diagnosis_results, patient_data):
        """Generate a professional medical report"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "patient_profile": {
                "age": patient_data["age"],
                "gender": patient_data["gender"],
                "pregnant": patient_data["is_pregnant"],
                "allergies": patient_data["allergies"],
                "gastric_condition": patient_data["has_gastric"],
                "current_medications": patient_data.get("current_medications", [])
            },
            "chief_complaints": patient_data["symptoms"],
            "differential_diagnosis": [],
            "recommendations": [],
            "warnings": [],
            "follow_up": "Recommended within 48-72 hours if symptoms persist"
        }
        
        for result in diagnosis_results[:3]:  # Top 3 matches
            diagnosis = {
                "condition": result["condition"],
                "confidence": f"{result['match_score']*100:.0f}%",
                "treatment": result["treatment"] if result["is_safe"] else "Contraindicated",
                "warnings": result["warnings"]
            }
            report["differential_diagnosis"].append(diagnosis)
            
            if result["is_safe"] and result["treatment"]:
                report["recommendations"].append({
                    "medicine": result["treatment"]["medicine"],
                    "dosage": result["treatment"]["dosage"],
                    "duration": result["treatment"].get("duration", "As directed"),
                    "advice": result["treatment"]["advice"]
                })
            
            report["warnings"].extend(result["warnings"])
        
        return report
