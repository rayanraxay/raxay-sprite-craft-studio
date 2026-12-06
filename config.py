import os
import sys

# Handle paths for executable vs development
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    # Use the directory where the executable is located
    basedir = os.path.dirname(sys.executable)
else:
    # Running in development
    basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'instance', 'app.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    MAX_CONTENT_LENGTH = 1024 * 1024 * 1024  # 1GB max file size (practically unlimited for most use cases)
    CHUNK_SIZE = 10 * 1024 * 1024  # 10MB chunks for large data transfers
    UPLOAD_FOLDER = os.path.join(basedir, 'instance', 'uploads')
    PROJECTS_PER_PAGE = 50