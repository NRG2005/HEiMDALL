from flask import Flask, render_template, send_from_directory
import os

# Get the absolute path of the project root
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Configure Flask to find templates and static files in your 'frontend' directory
app = Flask(__name__,
            template_folder=os.path.join(project_root, 'frontend'),
            static_folder=os.path.join(project_root, 'frontend'))

@app.route('/')
def home():
    """
    Serves the profiles.html page as the landing page from the 'frontend' directory.
    """
    return render_template('profiles.html')

@app.route('/index.html')
def index():
    """
    Serves the main index.html page from the 'frontend' directory.
    """
    return render_template('index.html')

@app.route('/profiles.html')
def profiles():
    """
    Serves the profiles.html page from the 'frontend' directory.
    """
    return render_template('profiles.html')

@app.route('/js/<path:filename>')
def serve_js(filename):
    """
    Serves JavaScript files from the 'frontend/js' directory.
    """
    return send_from_directory(os.path.join(project_root, 'frontend', 'js'), filename)

@app.route('/css/<path:filename>')
def serve_css(filename):
    """
    Serves CSS files from the 'frontend/css' directory.
    """
    return send_from_directory(os.path.join(project_root, 'frontend', 'css'), filename)

@app.route('/assets/<path:filename>')
def serve_assets(filename):
    """
    Serves asset files (like logo.png) from the 'frontend/assets' directory.
    """
    return send_from_directory(os.path.join(project_root, 'frontend', 'assets'), filename)

if __name__ == '__main__':
    # We use 0.0.0.0 to make it accessible on your local network
    app.run(host='0.0.0.0', port=5000, debug=True)
