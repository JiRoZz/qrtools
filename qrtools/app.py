import os
from flask import Flask, render_template, request, send_file, flash, redirect, url_for
from werkzeug.utils import secure_filename
import qrcode
from io import BytesIO
import barcode
from barcode.writer import ImageWriter
from docx import Document
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
import textwrap
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def convert_text_to_pdf(text, output_path):
    """Convert plain text to PDF using ReportLab"""
    c = canvas.Canvas(output_path, pagesize=letter)
    width, height = letter
    margin = 1 * inch
    y = height - margin
    for line in text.splitlines():
        # Simple text wrapping (approx. 100 chars per line)
        wrapped_lines = textwrap.wrap(line, width=100)
        for wrapped in wrapped_lines:
            c.drawString(margin, y, wrapped)
            y -= 14
            if y < margin:
                c.showPage()
                y = height - margin
    c.save()

def convert_docx_to_pdf(docx_path, pdf_path):
    """Extract text from docx and convert to PDF"""
    doc = Document(docx_path)
    full_text = [para.text for para in doc.paragraphs]
    text = '\n'.join(full_text)
    convert_text_to_pdf(text, pdf_path)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/qr', methods=['GET', 'POST'])
def qr():
    if request.method == 'POST':
        data = request.form['data']
        img = qrcode.make(data)
        buf = BytesIO()
        img.save(buf, 'PNG')
        buf.seek(0)
        return send_file(buf, mimetype='image/png', as_attachment=True, download_name='qrcode.png')
    return render_template('qr.html')

@app.route('/barcode', methods=['GET', 'POST'])
def barcode():
    if request.method == 'POST':
        data = request.form['data']
        barcode_type = request.form.get('type', 'code128')
        # Get barcode class and generate image
        barcode_class = barcode.get_barcode_class(barcode_type)
        bar = barcode_class(data, writer=ImageWriter())
        buf = BytesIO()
        bar.write(buf)
        buf.seek(0)
        return send_file(buf, mimetype='image/png', as_attachment=True, download_name='barcode.png')
    return render_template('barcode.html')

@app.route('/convert', methods=['GET', 'POST'])
def convert():
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file part')
            return redirect(request.url)
        file = request.files['file']
        if file.filename == '':
            flash('No selected file')
            return redirect(request.url)
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)

            pdf_filename = os.path.splitext(filename)[0] + '.pdf'
            pdf_path = os.path.join(app.config['UPLOAD_FOLDER'], pdf_filename)

            try:
                ext = filename.rsplit('.', 1)[1].lower()
                if ext == 'txt':
                    with open(filepath, 'r', encoding='utf-8') as f:
                        text = f.read()
                    convert_text_to_pdf(text, pdf_path)
                elif ext == 'docx':
                    convert_docx_to_pdf(filepath, pdf_path)

                # Return the generated PDF
                return send_file(pdf_path, as_attachment=True, download_name=pdf_filename)
            except Exception as e:
                flash(f'Conversion failed: {str(e)}')
                return redirect(request.url)
            finally:
                # Clean up uploaded files (optional – can be done asynchronously)
                if os.path.exists(filepath):
                    os.remove(filepath)
                if os.path.exists(pdf_path):
                    os.remove(pdf_path)   # PDF is sent, safe to delete now
        else:
            flash('Allowed file types: .txt, .docx')
            return redirect(request.url)

    return render_template('convert.html')

if __name__ == '__main__':
    app.run(debug=True)