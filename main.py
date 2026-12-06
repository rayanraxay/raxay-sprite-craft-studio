import sys
import os
import signal
from app import app

# Handle paths for executable vs development
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    # Use the directory where the executable is located
    basedir = os.path.dirname(sys.executable)
    template_folder = os.path.join(sys._MEIPASS, 'templates')
    static_folder = os.path.join(sys._MEIPASS, 'static')
    app.template_folder = template_folder
    app.static_folder = static_folder
else:
    # Running in development
    basedir = os.path.abspath(os.path.dirname(__file__))

# Update app configuration with correct paths
app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'instance', 'uploads')
app.instance_path = os.path.join(basedir, 'instance')

# Ensure directories exist
os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads', 'sprites'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads', 'exports'), exist_ok=True)

def signal_handler(sig, frame):
    print('\nShutting down gracefully...')
    sys.exit(0)

if __name__ == '__main__':
    # Register signal handler for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("Starting Raxay Studio...")
    print("Server will be available at: http://localhost:5000")
    print("Press Ctrl+C to stop the server")
    print(f"Data will be stored in: {os.path.join(os.path.dirname(os.path.abspath(sys.executable)), 'instance')}")
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=False)
    except KeyboardInterrupt:
        print('\nServer stopped by user.')
    except Exception as e:
        print(f'\nServer error: {e}')
    finally:
        print('Raxay Studio server shutdown complete.')