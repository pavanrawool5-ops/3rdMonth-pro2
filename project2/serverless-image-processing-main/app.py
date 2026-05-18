import os
import uuid
from flask import Flask, request, jsonify, render_template, send_from_directory, url_for
from werkzeug.utils import secure_filename
from PIL import Image, ImageDraw, ImageFont
import io

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
PROCESSED_FOLDER = 'processed'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp', 'bmp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROCESSED_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['PROCESSED_FOLDER'] = PROCESSED_FOLDER

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Mock Cloud Function
def simulate_cloud_function(filepath, filename):
    """Simulates what the Serverless Cloud Function does"""
    # 1. Read image
    with Image.open(filepath) as img:
        original_size = os.path.getsize(filepath)
        
        # 2. Resize
        max_width = 1024
        if img.width > max_width:
            ratio = max_width / img.width
            new_size = (max_width, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)
            
        # 3. Watermark
        if img.mode != 'RGB':
            img = img.convert('RGB')
            
        draw = ImageDraw.Draw(img, "RGBA")
        try:
            # Try to load a nicer font if available, fallback to default
            font = ImageFont.truetype("arial.ttf", 36)
        except IOError:
            font = ImageFont.load_default()
            
        watermark_text = "Serverless Processed"
        
        # Calculate text bounding box
        if hasattr(draw, 'textbbox'):
            bbox = draw.textbbox((0, 0), watermark_text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
        else:
            text_width, text_height = draw.textsize(watermark_text, font=font)
        
        margin = 20
        x = img.width - text_width - margin
        y = img.height - text_height - margin
        
        # Draw semi-transparent rectangle background for text
        draw.rectangle(
            [x - 10, y - 10, x + text_width + 10, y + text_height + 10],
            fill=(0, 0, 0, 128)
        )
        # Draw text
        draw.text((x, y), watermark_text, fill=(255, 255, 255, 255), font=font)
        
        # 4. Compress
        output_filename = f"processed_{uuid.uuid4().hex[:8]}_{filename.rsplit('.', 1)[0]}.jpg"
        output_filepath = os.path.join(app.config['PROCESSED_FOLDER'], output_filename)
        
        img.save(output_filepath, "JPEG", quality=75, optimize=True)
        new_size = os.path.getsize(output_filepath)
        
        return output_filename, original_size, new_size

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'image' not in request.files:
        return jsonify({'error': 'No image part'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # Save to simulated 'raw S3 bucket'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Trigger 'Serverless Function' (Event-driven simulation)
        try:
            processed_filename, old_size, new_size = simulate_cloud_function(filepath, filename)
            
            return jsonify({
                'message': 'Image processed successfully by Cloud Function',
                'original_url': url_for('uploaded_file', filename=filename),
                'processed_url': url_for('processed_file', filename=processed_filename),
                'stats': {
                    'original_size_kb': round(old_size / 1024, 2),
                    'new_size_kb': round(new_size / 1024, 2),
                    'reduction_pct': round((1 - (new_size / old_size)) * 100, 2)
                }
            })
        except Exception as e:
            return jsonify({'error': str(e)}), 500
            
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/processed/<filename>')
def processed_file(filename):
    return send_from_directory(app.config['PROCESSED_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True, port=5000)
