from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
import json
import os
from datetime import datetime
import uuid
import subprocess
import tempfile
import base64
from io import BytesIO
from PIL import Image
import sys

from config import Config
from models import db, Project

# Custom error handler for large requests
def handle_request_entity_too_large(e):
    return jsonify({
        'error': 'Request too large. Please reduce the number of frames or their size.',
        'max_size_mb': Config.MAX_CONTENT_LENGTH // (1024 * 1024)
    }), 413

# Utility function to check data size
def check_data_size(data, max_size=Config.MAX_CONTENT_LENGTH):
    """Check if data exceeds maximum allowed size"""
    if isinstance(data, dict):
        data_size = len(json.dumps(data).encode('utf-8'))
    elif isinstance(data, str):
        data_size = len(data.encode('utf-8'))
    else:
        data_size = len(str(data).encode('utf-8'))
    
    if data_size > max_size:
        return False, data_size
    return True, data_size

# Utility function to compress image data
def compress_image_data(image_data, quality=85):
    """Compress image data to reduce size"""
    try:
        # Decode base64 image data
        if image_data.startswith('data:image'):
            header, img_data = image_data.split(',', 1)
        else:
            img_data = image_data
        
        # Convert to image
        img_bytes = base64.b64decode(img_data)
        img = Image.open(BytesIO(img_bytes))
        
        # Compress and re-encode
        compressed_buffer = BytesIO()
        img.save(compressed_buffer, format='JPEG', quality=quality, optimize=True)
        compressed_data = base64.b64encode(compressed_buffer.getvalue()).decode('utf-8')
        
        return f'data:image/jpeg;base64,{compressed_data}'
    except Exception as e:
        print(f"Error compressing image: {e}")
        return image_data  # Return original if compression fails

import zipfile

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config.from_object(Config)

# Determine base directory for data (portable EXE support)
if getattr(sys, 'frozen', False):
    basedir = os.path.dirname(sys.executable)
else:
    basedir = os.path.abspath(os.path.dirname(__file__))

# Media configuration (ensure it's in the basedir, not temp folder)
MEDIA_FOLDER = os.path.join(basedir, 'media')
os.makedirs(MEDIA_FOLDER, exist_ok=True)

# Initialize database
db.init_app(app)

# Register custom error handlers
@app.errorhandler(413)
def request_entity_too_large(e):
    return jsonify({
        'error': 'Request too large. Please reduce the number of frames or their size.',
        'max_size_mb': Config.MAX_CONTENT_LENGTH // (1024 * 1024)
    }), 413

CORS(app)

# Create upload directory and database directory
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'sprites'), exist_ok=True)
os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'exports'), exist_ok=True)
os.makedirs(app.instance_path, exist_ok=True)

# Create database tables and initialize sample data
with app.app_context():
    db.create_all()
    
    # Initialize with some test data if empty
    if Project.query.count() == 0:
        sample_project = Project(
            name="Sample Project",
            data={
                "canvasObjects": [],
                "view": {"x": 0, "y": 0, "zoom": 0.05},
                "aspectRatioLocked": True
            }
        )
        db.session.add(sample_project)
        db.session.commit()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory('static', filename)

@app.route('/api/projects', methods=['GET'])
def get_projects():
    """Get all projects"""
    try:
        # Return all projects sorted by updated_at (newest first)
        projects = Project.query.order_by(Project.updated_at.desc()).all()
        return jsonify([project.to_meta_dict() for project in projects])
    except Exception as e:
        print(f"Error getting projects: {e}")
        return jsonify([])

@app.route('/api/projects/<int:project_id>', methods=['GET'])
def get_project(project_id):
    """Get a specific project"""
    try:
        project = Project.query.get_or_404(project_id)
        return jsonify(project.to_dict())
    except Exception as e:
        print(f"Error getting project: {e}")
        return jsonify({'error': str(e)}), 404

@app.route('/api/projects', methods=['POST'])
def create_project():
    """Create a new project"""
    try:
        data = request.json
        if not data or 'name' not in data:
            return jsonify({'error': 'Project name required'}), 400
        
        # No data size limit - unlimited project sizes allowed
        
        # Create project
        project = Project(
            name=data['name'],
            data=data.get('data', {})
        )
        
        db.session.add(project)
        db.session.commit()
        
        return jsonify(project.to_dict()), 201
    except Exception as e:
        print(f"Error creating project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<int:project_id>', methods=['PUT'])
def update_project(project_id):
    """Update an existing project"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Find project
        project = Project.query.get_or_404(project_id)
        
        # No data size limit - unlimited project sizes allowed
        
        # Update project
        if 'name' in data:
            project.name = data['name']
        if 'data' in data:
            project.data = data['data']
        
        project.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify(project.to_dict())
    except Exception as e:
        print(f"Error updating project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<int:project_id>', methods=['DELETE'])
def delete_project(project_id):
    """Delete a project"""
    try:
        project = Project.query.get_or_404(project_id)
        db.session.delete(project)
        db.session.commit()
        
        return jsonify({'message': 'Project deleted'})
    except Exception as e:
        print(f"Error deleting project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<int:project_id>/rename', methods=['POST'])
def rename_project(project_id):
    """Rename a project"""
    try:
        data = request.json
        if not data or 'name' not in data:
            return jsonify({'error': 'New name required'}), 400
        
        new_name = data['name'].strip()
        if not new_name:
            return jsonify({'error': 'Project name cannot be empty'}), 400
        
        # Check for duplicate names (excluding current project)
        duplicate = Project.query.filter(
            Project.name == new_name, 
            Project.id != project_id
        ).first()
        
        if duplicate:
            return jsonify({'error': 'Project name already exists'}), 400
        
        # Find and update project
        project = Project.query.get_or_404(project_id)
        project.name = new_name
        project.updated_at = datetime.utcnow()
        db.session.commit()
        
        return jsonify(project.to_dict())
    except Exception as e:
        print(f"Error renaming project: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/projects/<int:project_id>/chunked-save', methods=['POST'])
def chunked_save_project(project_id):
    """Save a project in chunks to handle large data"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Get chunk information
        chunk_data = data.get('chunk', {})
        chunk_index = data.get('chunkIndex', 0)
        total_chunks = data.get('totalChunks', 1)
        
        # Find project
        project = Project.query.get_or_404(project_id)
        
        # Optimization: if there's only one chunk, save immediately
        if total_chunks == 1:
            # Directly save the chunk data as the project data
            project.data = chunk_data
            project.updated_at = datetime.utcnow()
            db.session.commit()
            
            return jsonify({
                'message': 'Project saved successfully',
                'project': project.to_dict()
            })
        
        # Initialize or get existing chunked data
        if not hasattr(project, '_chunked_data'):
            project._chunked_data = {}
        
        # Store chunk
        project._chunked_data[str(chunk_index)] = chunk_data
        
        # If all chunks received, assemble and save
        if len(project._chunked_data) >= total_chunks:
            # Assemble all chunks
            assembled_data = {}
            for i in range(total_chunks):
                chunk = project._chunked_data.get(str(i), {})
                assembled_data.update(chunk)
            
            # Save to project
            project.data = assembled_data
            project.updated_at = datetime.utcnow()
            db.session.commit()
            
            # Clean up temporary chunked data
            if hasattr(project, '_chunked_data'):
                delattr(project, '_chunked_data')
            
            return jsonify({
                'message': 'Project saved successfully',
                'project': project.to_dict()
            })
        else:
            # Acknowledge chunk receipt
            return jsonify({
                'message': f'Chunk {chunk_index + 1}/{total_chunks} saved',
                'chunksReceived': len(project._chunked_data),
                'totalChunks': total_chunks
            })
    except Exception as e:
        print(f"Error in chunked save: {e}")
        return jsonify({'error': str(e)}), 500

def get_project_media_dir(project_name):
    """Helper to get or create project-specific media directory"""
    if not project_name:
        path = os.path.join(MEDIA_FOLDER, 'uploads')
    else:
        # Sanitize project name for folder
        folder_name = "".join(x for x in project_name if x.isalnum() or x in " -_")
        path = os.path.join(MEDIA_FOLDER, folder_name)
    
    os.makedirs(path, exist_ok=True)
    return path, os.path.basename(path)

@app.route('/api/upload-image', methods=['POST'])
def upload_image():
    """Upload an image file"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        project_name = request.form.get('projectName')
        save_dir, folder_name = get_project_media_dir(project_name)
        
        # Generate unique filename
        filename = f"{uuid.uuid4().hex[:8]}_{file.filename}"
        filepath = os.path.join(save_dir, filename)
        file.save(filepath)
        
        return jsonify({
            'url': f'/media/{folder_name}/{filename}',
            'filename': filename
        })
    except Exception as e:
        print(f"Error uploading image: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/save-pasted-image', methods=['POST'])
def save_pasted_image():
    """Save a pasted/base64 image as a file"""
    try:
        data = request.json
        if not data or 'image' not in data:
            return jsonify({'error': 'No image data provided'}), 400
        
        project_name = data.get('projectName')
        image_data = data['image']
        original_name = data.get('filename', 'pasted_sprite.png')
        
        save_dir, folder_name = get_project_media_dir(project_name)
        
        # Decode base64
        if ',' in image_data:
            header, encoded = image_data.split(',', 1)
        else:
            encoded = image_data
            
        img_bytes = base64.b64decode(encoded)
        
        # Generate unique filename
        ext = os.path.splitext(original_name)[1] or '.png'
        if ext.lower() not in ['.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg']:
            ext = '.png'
            
        filename = f"{uuid.uuid4().hex[:8]}_{os.path.splitext(original_name)[0]}{ext}"
        filepath = os.path.join(save_dir, filename)
        
        with open(filepath, 'wb') as f:
            f.write(img_bytes)
            
        return jsonify({
            'url': f'/media/{folder_name}/{filename}',
            'filename': filename
        })
    except Exception as e:
        print(f"Error saving pasted image: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/uploads/sprites/<filename>')
def serve_sprite(filename):
    """Serve uploaded sprite images"""
    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], 'sprites'), filename)

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'ok', 'projects_count': Project.query.count()})


@app.route('/api/export/mp4', methods=['POST'])
def export_mp4():
    """Export frames to MP4 video using FFmpeg"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        frames = data.get('frames', [])
        filename = data.get('filename', 'animation.mp4')
        fps = data.get('fps', 12)
        quality = data.get('quality', 1080)
        
        if not frames:
            return jsonify({'error': 'No frames provided'}), 400
        
        # No frame count limit - unlimited frames allowed
        
        # No data size limit - unlimited frame data allowed
        
        # Sanitize filename
        filename = filename.replace(' ', '_')
        if not filename.endswith('.mp4'):
            filename += '.mp4'
        
        # Create temporary directory for frames
        with tempfile.TemporaryDirectory() as temp_dir:
            # Save frames as PNG files
            frame_files = []
            for i, frame_data in enumerate(frames):
                # Decode base64 data
                if frame_data.startswith('data:image/png;base64,'):
                    frame_data = frame_data.split(',')[1]
                
                img_data = base64.b64decode(frame_data)
                frame_path = os.path.join(temp_dir, f'frame_{i:04d}.png')
                with open(frame_path, 'wb') as f:
                    f.write(img_data)
                frame_files.append(frame_path)
            
            # Output path for MP4
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'exports', filename)
            
            # Ensure exports directory exists
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            
            # No quality reduction based on frame count - maintain quality for all exports
            crf_value = '23'  # Default quality
            preset = 'medium'
            
            # Detect FFmpeg path
            ffmpeg_exe = 'C:\\ffmpeg\\ffmpeg.exe'
            # If not in C:\ffmpeg, check the application directory (useful for portable EXE)
            if not os.path.exists(ffmpeg_exe):
                exe_dir = os.path.dirname(os.path.abspath(sys.executable))
                ffmpeg_exe = os.path.join(exe_dir, 'ffmpeg.exe')
            # Fallback to system PATH
            if not os.path.exists(ffmpeg_exe):
                ffmpeg_exe = 'ffmpeg'
            
            ffmpeg_cmd = [
                ffmpeg_exe,
                '-y',  # Overwrite output files
                '-framerate', str(fps),  # Set framerate
                '-i', os.path.join(temp_dir, 'frame_%04d.png'),  # Input frames
                '-c:v', 'libx264',  # Video codec
                '-preset', preset,  # Encoding preset (optimized based on frame count)
                '-crf', crf_value,  # Constant Rate Factor (quality, lower = better)
                '-vf', f'scale=-2:{quality}',  # Scale to desired height
                '-pix_fmt', 'yuv420p',  # Pixel format for compatibility
                '-maxrate', '5M',  # Maximum bitrate
                '-bufsize', '10M',  # Buffer size
                output_path  # Output file
            ]
            
            # Run FFmpeg
            result = subprocess.run(
                ffmpeg_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
                # No timeout - unlimited time for exports
            )
            
            if result.returncode != 0:
                print(f'FFmpeg error: {result.stderr}')
                return jsonify({'error': 'Failed to create MP4 video'}), 500
            
            # Return download URL
            download_url = f'/uploads/exports/{filename}'
            return jsonify({
                'url': download_url,
                'filename': filename,
                'status': 'success'
            })
            
    except subprocess.TimeoutExpired:
        print('FFmpeg export timed out')
        return jsonify({'error': 'Export timed out. Please try reducing the number of frames or their resolution.'}), 500
    except Exception as e:
        print(f'Error exporting MP4: {e}')
        return jsonify({'error': str(e)}), 500


@app.route('/api/export/zip', methods=['POST'])
def export_zip():
    """Export frames to a ZIP archive"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        frames = data.get('frames', [])
        filename = data.get('filename', 'sequence.zip')
        
        if not frames:
            return jsonify({'error': 'No frames provided'}), 400
        
        # Sanitize filename
        filename = filename.replace(' ', '_')
        if not filename.endswith('.zip'):
            filename += '.zip'
        
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], 'exports', filename)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with zipfile.ZipFile(output_path, 'w') as zipf:
            for i, frame_data in enumerate(frames):
                if frame_data.startswith('data:image/png;base64,'):
                    frame_data = frame_data.split(',')[1]
                
                img_data = base64.b64decode(frame_data)
                zipf.writestr(f'frame_{i+1:03d}.png', img_data)
        
        return jsonify({
            'url': f'/uploads/exports/{filename}',
            'filename': filename,
            'status': 'success'
        })
    except Exception as e:
        print(f'Error exporting ZIP: {e}')
        return jsonify({'error': str(e)}), 500


@app.route('/uploads/exports/<filename>')
def serve_export(filename):
    """Serve exported files"""
    return send_from_directory(os.path.join(app.config['UPLOAD_FOLDER'], 'exports'), filename)

# Media Management API

@app.route('/api/media/categories', methods=['GET'])
def get_media_categories():
    """Get all media categories (folders)"""
    try:
        categories = []
        # Filter out unwanted default categories
        ignored = {'emoji', 'background', 'emoi', 'backgrounds'}
        
        if os.path.exists(MEDIA_FOLDER):
            for item in os.listdir(MEDIA_FOLDER):
                if os.path.isdir(os.path.join(MEDIA_FOLDER, item)):
                    if item.lower() not in ignored:
                        categories.append(item)
        return jsonify(categories)
    except Exception as e:
        print(f"Error getting media categories: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/media/categories/<category_name>/images', methods=['GET'])
def get_category_images(category_name):
    """Get images in a category"""
    try:
        category_path = os.path.join(MEDIA_FOLDER, category_name)
        if not os.path.exists(category_path) or not os.path.isdir(category_path):
            return jsonify({'error': 'Category not found'}), 404
            
        images = []
        valid_extensions = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg'}
        
        for filename in os.listdir(category_path):
            ext = os.path.splitext(filename)[1].lower()
            if ext in valid_extensions:
                images.append({
                    'filename': filename,
                    'url': f'/media/{category_name}/{filename}'
                })
                
        return jsonify(images)
    except Exception as e:
        print(f"Error getting category images: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/settings', methods=['GET'])
def get_settings():
    """Get application settings from settings.json"""
    settings_path = os.path.join(basedir, 'settings.json')
    if os.path.exists(settings_path):
        try:
            with open(settings_path, 'r') as f:
                return jsonify(json.load(f))
        except Exception as e:
            print(f"Error reading settings: {e}")
    return jsonify({})

@app.route('/api/settings', methods=['POST'])
def save_settings():
    """Save application settings to settings.json"""
    try:
        data = request.json
        settings_path = os.path.join(basedir, 'settings.json')
        with open(settings_path, 'w') as f:
            json.dump(data, f, indent=4)
        return jsonify({'message': 'Settings saved successfully'})
    except Exception as e:
        print(f"Error saving settings: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/media/<category_name>/<path:filename>')
def serve_media_file(category_name, filename):
    """Serve a file from a media category"""
    return send_from_directory(os.path.join(MEDIA_FOLDER, category_name), filename)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)