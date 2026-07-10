"""
Flask API for NER-Based FAQ System
Integrates Python NER engine with Vue frontend
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
from ner_qa_system_lite import LiteNERQuestionAnswerer, FAQDataset
import json

app = Flask(__name__)
CORS(app)  # Enable CORS for Vue frontend

# Initialize the NER engine
answerer = LiteNERQuestionAnswerer()

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'message': 'Python NER API is running'})

@app.route('/api/faqs', methods=['GET'])
def get_faqs():
    """Get all FAQs"""
    faqs = answerer.dataset.get_all_jobs()
    faq_list = []
    for i, job_key in enumerate(sorted(faqs), 1):
        fact = answerer.dataset.get_fact(job_key)
        if fact:
            faq_list.append({
                'id': i,
                'job': fact['job_title'].lower(),
                'jobTitle': fact['job_title'],
                'salary': fact['salary'],
                'currency': fact['currency'],
                'period': fact['period'],
                'fact': fact['fact'],
                'aliases': fact.get('aliases', [job_key.lower()])
            })
    return jsonify(faq_list)

@app.route('/api/answer', methods=['POST'])
def answer_question():
    """Answer a question using NER"""
    data = request.json
    question = data.get('question', '').strip()

    if not question:
        return jsonify({
            'success': False,
            'answer': 'Please ask a question',
            'alternatives': []
        }), 400

    try:
        # Check if it's a salary question
        is_salary = answerer.is_salary_question(question)

        if not is_salary:
            return jsonify({
                'success': False,
                'answer': '❌ I can only answer questions about salaries. Please ask about salary information.',
                'alternatives': [],
                'job': None
            })

        # Extract entities
        job, keywords = answerer.extract_entities(question)

        if not job:
            available = ', '.join([f.get('jobTitle', 'Unknown') for f in answerer.dataset.facts.values()])
            return jsonify({
                'success': False,
                'answer': f'❌ I didn\'t understand which profession you\'re asking about. Available: {available}',
                'alternatives': [],
                'job': None
            })

        # Get the answer
        answer = answerer.answer_question(question)

        # Get fact details
        faq_fact = answerer.dataset.get_fact(job)
        faq_details = None

        if faq_fact:
            faq_details = {
                'jobTitle': faq_fact['job_title'],
                'salary': faq_fact['salary'],
                'currency': faq_fact['currency'],
                'period': faq_fact['period']
            }

        # Get variations
        variations = answerer.provide_variation_responses(job)

        # Format response for frontend
        response = {
            'success': True,
            'answer': answer,
            'alternatives': variations,
            'job': job
        }

        if faq_details:
            response['faq'] = faq_details

        return jsonify(response)
    except Exception as e:
        return jsonify({
            'success': False,
            'answer': f'Error: {str(e)}',
            'alternatives': [],
            'job': None
        }), 500

@app.route('/api/add-faq', methods=['POST'])
def add_faq():
    """Add a new FAQ"""
    data = request.json

    try:
        job_title = data.get('jobTitle', '').strip()
        salary = data.get('salary', '')
        currency = data.get('currency', 'USD')
        period = data.get('period', 'per month')

        if not job_title or not salary:
            return jsonify({
                'success': False,
                'message': 'Job title and salary are required'
            }), 400

        new_faq = answerer.dataset.facts.get(job_title.lower())
        if new_faq:
            return jsonify({
                'success': False,
                'message': f'FAQ for {job_title} already exists'
            }), 400

        # Add to dataset
        job_key = job_title.lower().replace(' ', '_')
        answerer.dataset.facts[job_key] = {
            'job_title': job_title,
            'salary': str(salary),
            'currency': currency,
            'period': period,
            'fact': f'The salary of a {job_key.replace("_", " ")} is ${salary} {currency} {period}',
            'aliases': [job_key, job_key + 's']
        }

        return jsonify({
            'success': True,
            'message': f'FAQ added for {job_title}',
            'faq': {
                'jobTitle': job_title,
                'salary': str(salary),
                'currency': currency,
                'period': period
            }
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500

@app.route('/api/variations/<job_key>', methods=['GET'])
def get_variations(job_key):
    """Get response variations for a job"""
    fact = answerer.dataset.get_fact(job_key)

    if not fact:
        return jsonify({
            'success': False,
            'message': f'No FAQ found for {job_key}'
        }), 404

    variations = answerer.provide_variation_responses(job_key)

    return jsonify({
        'success': True,
        'variations': variations
    })

@app.route('/api/extract-entities', methods=['POST'])
def extract_entities():
    """Extract entities from text"""
    data = request.json
    text = data.get('text', '').strip()

    if not text:
        return jsonify({
            'success': False,
            'jobs': [],
            'keywords': []
        }), 400

    jobs, keywords = answerer.extract_entities(text)

    return jsonify({
        'success': True,
        'jobs': jobs,
        'keywords': keywords
    })

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Get FAQ statistics"""
    faqs = answerer.dataset.get_all_jobs()
    total_salary = sum(int(answerer.dataset.get_fact(job)['salary']) for job in faqs)
    avg_salary = total_salary // len(faqs) if faqs else 0

    return jsonify({
        'total_faqs': len(faqs),
        'total_salary': total_salary,
        'average_salary': avg_salary
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🐍 Python NER API Server")
    print("="*60)
    print("🚀 Starting on http://localhost:5002/")
    print("📚 API Docs:")
    print("   - GET  /api/health - Health check")
    print("   - GET  /api/faqs - Get all FAQs")
    print("   - POST /api/answer - Answer a question")
    print("   - POST /api/add-faq - Add new FAQ")
    print("   - GET  /api/variations/<job> - Get variations")
    print("   - POST /api/extract-entities - Extract entities")
    print("   - GET  /api/stats - Get statistics")
    print("="*60 + "\n")

    app.run(debug=True, port=5002, use_reloader=False)
