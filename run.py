import os
import sys
import socket

# 1. Handle paths for executable vs development (Do this BEFORE importing app)
if getattr(sys, 'frozen', False):
    # Running as compiled executable
    basedir = os.path.dirname(sys.executable)
    bundle_dir = getattr(sys, '_MEIPASS', os.path.abspath(os.path.dirname(__file__)))
else:
    # Running in development
    basedir = os.path.abspath(os.path.dirname(__file__))
    bundle_dir = basedir

# 2. Create folders IMMEDIATELY in the correct basedir
os.makedirs(os.path.join(basedir, 'instance'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads', 'sprites'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'instance', 'uploads', 'exports'), exist_ok=True)
os.makedirs(os.path.join(basedir, 'media'), exist_ok=True)

# 3. Copy internal media to external media folder if external is empty
if getattr(sys, 'frozen', False):
    import shutil
    internal_media = os.path.join(bundle_dir, 'media')
    external_media = os.path.join(basedir, 'media')
    if os.path.exists(internal_media):
        # Only copy if Emojis folder doesn't exist externally (don't overwrite user stuff)
        if not os.path.exists(os.path.join(external_media, 'Emojis')):
            try:
                for item in os.listdir(internal_media):
                    s = os.path.join(internal_media, item)
                    d = os.path.join(external_media, item)
                    if os.path.isdir(s):
                        if not os.path.exists(d):
                            shutil.copytree(s, d)
                    else:
                        if not os.path.exists(d):
                            shutil.copy2(s, d)
            except Exception as e:
                print(f"Note: Could not copy default media: {e}")

# 4. Import app after paths are prepared
from app import app, db

if getattr(sys, 'frozen', False):
    app.template_folder = os.path.join(bundle_dir, 'templates')
    app.static_folder = os.path.join(bundle_dir, 'static')
    app.config['UPLOAD_FOLDER'] = os.path.join(basedir, 'instance', 'uploads')
    app.instance_path = os.path.join(basedir, 'instance')
try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.table import Table
    from rich.live import Live
    HAS_RICH = True
except ImportError:
    HAS_RICH = False

def get_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

def start_dashboard():
    console = Console()
    
    # ASCII Art
    raxay_art = """
    ██████╗  █████╗ ██╗  ██╗ █████╗ ██╗   ██╗
    ██╔══██╗██╔══██╗╚██╗██╔╝██╔══██╗╚██╗ ██╔╝
    ██████╔╝███████║ ╚███╔╝ ███████║ ╚████╔╝ 
    ██╔══██╗██╔══██║ ██╔██╗ ██╔══██║  ╚██╔╝  
    ██║  ██║██║  ██║██╔╝ ██╗██║  ██║   ██║   
    ╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝   ╚═╝   
    """
    
    dashboard_text = Text()
    dashboard_text.append(raxay_art, style="bold cyan")
    dashboard_text.append("\n          STUDIO ENGINE v2.0\n", style="bold white")
    
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_row("[bold cyan]URL:[/bold cyan]", f"[link=http://localhost:5000]http://localhost:5000[/link]")
    table.add_row("[bold cyan]Network:[/bold cyan]", f"http://{get_ip()}:5000")
    table.add_row("[bold cyan]Status:[/bold cyan]", "[bold green]Online & Ready[/bold green]")
    table.add_row("[bold cyan]Mode:[/bold cyan]", "[bold yellow]Developer (Debug)[/bold yellow]")
    
    from rich.console import Group
    main_panel = Panel(
        Group(
            dashboard_text,
            Text("\n"),
            table
        ),
        title="[bold white]Raxay Studio Server[/bold white]",
        border_style="cyan",
        padding=(1, 4)
    )
    
    try:
        console.print(main_panel)
        console.print("\n[dim]Press [bold red]Ctrl+C[/bold red] to gracefully shut down the engine.[/dim]\n")
    except UnicodeEncodeError:
        print("Starting Raxay Studio...")
        print("Server available at: http://localhost:5000")

if __name__ == '__main__':
    # Create tables if they don't exist
    with app.app_context():
        db.create_all()
    
    if HAS_RICH:
        start_dashboard()
    else:
        print("Starting Raxay Studio...")
        print("Server available at: http://localhost:5000")
        print("Install 'rich' for a better dashboard: pip install rich")
    
    # Run Flask
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)