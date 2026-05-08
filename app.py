from flask import Flask, render_template, request, jsonify
from PyPDF2 import PdfReader
import os
import sqlite3

app = Flask(__name__)

# Upload folder
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Database connection
conn = sqlite3.connect('research.db', check_same_thread=False)
cursor = conn.cursor()

# Create history table
cursor.execute('''
CREATE TABLE IF NOT EXISTS history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    answer TEXT
)
''')

conn.commit()

# Global variable to store PDF text
pdf_text = ""

# ----------------------------------------
# Extract text from PDF
# ----------------------------------------
def extract_pdf_text(pdf_path):

    text = ""

    reader = PdfReader(pdf_path)

    for page in reader.pages:

        extracted_text = page.extract_text()

        if extracted_text:
            text += extracted_text + "\n"

    return text


# ----------------------------------------
# Home Page
# ----------------------------------------
@app.route('/')
def home():
    return render_template('index.html')


# ----------------------------------------
# Upload PDF
# ----------------------------------------
@app.route('/upload', methods=['POST'])
def upload_pdf():

    global pdf_text

    if 'pdf' not in request.files:
        return jsonify({
            'error': 'No file uploaded'
        })

    file = request.files['pdf']

    if file.filename == '':
        return jsonify({
            'error': 'No selected file'
        })

    # Create uploads folder if not exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    filepath = os.path.join(
        app.config['UPLOAD_FOLDER'],
        file.filename
    )

    file.save(filepath)

    # Extract full PDF text
    pdf_text = extract_pdf_text(filepath)

    return jsonify({
        'message': 'PDF uploaded successfully'
    })


# ----------------------------------------
# Generate Summary
# ----------------------------------------
@app.route('/summary', methods=['GET'])
def generate_summary():

    global pdf_text

    if not pdf_text:
        return jsonify({
            'error': 'Upload PDF first'
        })

    # Split text into sentences
    sentences = pdf_text.split('.')

    # Take first 15 sentences
    summary = '. '.join(sentences[:15])

    return jsonify({
        'summary': summary
    })


# ----------------------------------------
# Ask Questions
# ----------------------------------------
@app.route('/ask', methods=['POST'])
def ask_question():

    global pdf_text

    if not pdf_text:
        return jsonify({
            'error': 'Upload PDF first'
        })

    data = request.get_json()

    question = data.get('question', '').lower()

    # Simple keyword check
    if question in pdf_text.lower():
        answer = "Yes, this topic exists in the PDF."
    else:
        # Return part of PDF text
        answer = pdf_text[:1000]

    # Save history
    cursor.execute(
        "INSERT INTO history(question, answer) VALUES (?, ?)",
        (question, answer)
    )

    conn.commit()

    return jsonify({
        'answer': answer
    })


# ----------------------------------------
# View History
# ----------------------------------------
@app.route('/history')
def history():

    cursor.execute("SELECT * FROM history")

    rows = cursor.fetchall()

    history_data = []

    for row in rows:

        history_data.append({
            'id': row[0],
            'question': row[1],
            'answer': row[2]
        })

    return jsonify(history_data)


# ----------------------------------------
# Run Flask App
# ----------------------------------------
if __name__ == '__main__':

    os.makedirs('uploads', exist_ok=True)

    app.run(debug=True)