from flask import Flask, render_template, request, jsonify, session
from flask_cors import CORS
from inference_engine import InferenceEngine
from datetime import datetime
import os
from pathlib import Path
from secrets import token_hex

from dotenv import load_dotenv

app = Flask(__name__)
load_dotenv(Path(__file__).with_name('.env'))
app.secret_key = os.getenv('FLASK_SECRET_KEY') or token_hex(32)
CORS(app)

# Initialize inference engine
engine = InferenceEngine()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/diagnose', methods=['POST'])
def api_diagnose():
    """API endpoint for diagnosis"""
    try:
        data = request.json
        
        # Validate required fields
        required_fields = ['age', 'gender', 'symptoms']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Prepare patient data
        patient_data = {
            'age': int(data['age']),
            'gender': data['gender'],
            'is_pregnant': data.get('is_pregnant', False),
            'allergies': data.get('allergies', []),
            'has_gastric': data.get('has_gastric', False),
            'current_medications': data.get('current_medications', []),
            'symptoms': data['symptoms']
        }
        
        # Check for emergency symptoms
        emergency_symptoms = engine.kb.get('emergency_symptoms', [])
        urgent_symptoms = [s for s in patient_data['symptoms'] if s in emergency_symptoms]
        
        if urgent_symptoms:
            return jsonify({
                'emergency': True,
                'urgent_symptoms': urgent_symptoms,
                'message': 'SEEK IMMEDIATE MEDICAL ATTENTION'
            })
        
        # Perform diagnosis
        results = engine.diagnose(patient_data)
        
        # Generate report
        report = engine.generate_report(results, patient_data)
        
        # Store in session for PDF generation
        session['last_diagnosis'] = report
        
        return jsonify({
            'success': True,
            'diagnosis': results[:5],  # Top 5 matches
            'report': report
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/symptoms', methods=['GET'])
def get_symptoms():
    """Get all available symptoms"""
    symptoms = set()
    for rule in engine.kb['rules']:
        symptoms.update(rule['symptoms'])
    
    # Categorize symptoms
    categorized = {
        'respiratory': [],
        'cardiovascular': [],
        'gastrointestinal': [],
        'neurological': [],
        'general': [],
        'other': []
    }
    
    # Simple categorization based on keywords
    for symptom in symptoms:
        if any(word in symptom for word in ['cough', 'breath', 'wheez']):
            categorized['respiratory'].append(symptom)
        elif any(word in symptom for word in ['heart', 'blood pressure', 'chest pain']):
            categorized['cardiovascular'].append(symptom)
        elif any(word in symptom for word in ['abdominal', 'nausea', 'vomit', 'gastric']):
            categorized['gastrointestinal'].append(symptom)
        elif any(word in symptom for word in ['headache', 'dizz', 'nerv']):
            categorized['neurological'].append(symptom)
        elif any(word in symptom for word in ['fever', 'fatigue', 'pain']):
            categorized['general'].append(symptom)
        else:
            categorized['other'].append(symptom)
    
    return jsonify(categorized)

@app.route('/api/validate', methods=['POST'])
def validate_patient():
    """Validate patient data before diagnosis"""
    data = request.json
    errors = []
    
    # Age validation
    age = data.get('age')
    if not age or int(age) < 0 or int(age) > 150:
        errors.append('Invalid age')
    
    # Gender validation
    if data.get('gender') not in ['male', 'female', 'other']:
        errors.append('Invalid gender')
    
    # Pregnancy validation
    if data.get('gender') == 'male' and data.get('is_pregnant'):
        errors.append('Invalid pregnancy status for male patient')
    
    # Symptoms validation
    if not data.get('symptoms') or len(data['symptoms']) == 0:
        errors.append('At least one symptom must be selected')
    
    return jsonify({
        'valid': len(errors) == 0,
        'errors': errors
    })

@app.route('/api/export', methods=['GET'])
def export_report():
    """Export diagnosis report as JSON"""
    report = session.get('last_diagnosis')
    if not report:
        return jsonify({'error': 'No diagnosis found'}), 404
    
    # Add export metadata
    report['exported_at'] = datetime.now().isoformat()
    report['disclaimer'] = 'This report is for educational purposes only. Consult a healthcare professional.'
    
    return jsonify(report)

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    """Get system statistics"""
    stats = {
        'total_conditions': len(engine.kb['rules']),
        'total_symptoms': len(set(s for rule in engine.kb['rules'] for s in rule['symptoms'])),
        'conditions_by_severity': {},
        'age_group_coverage': {'child': 0, 'adult': 0, 'any': 0}
    }
    
    for rule in engine.kb['rules']:
        # Count by severity
        severity = rule.get('severity', 'unknown')
        stats['conditions_by_severity'][severity] = stats['conditions_by_severity'].get(severity, 0) + 1
        
        # Count by age group
        age_group = rule.get('age_group', 'any')
        stats['age_group_coverage'][age_group] = stats['age_group_coverage'].get(age_group, 0) + 1
    
    return jsonify(stats)

@app.route('/patient', methods=['GET', 'POST'])
def patient_data():
    """Legacy route for compatibility"""
    if request.method == 'POST':
        # Convert form data to API format
        patient_data = {
            'age': int(request.form.get('age')),
            'gender': request.form.get('gender'),
            'is_pregnant': request.form.get('pregnant') == 'yes',
            'allergies': request.form.get('allergies', '').split(',') if request.form.get('allergies') else [],
            'has_gastric': request.form.get('gastric') == 'yes',
            'symptoms': request.form.getlist('symptoms')
        }
        
        # Perform diagnosis
        results = engine.diagnose(patient_data)
        
        return render_template('results.html', diagnoses=results, patient_data=patient_data)
    
    return render_template('patient_data.html')

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(port=5000)
