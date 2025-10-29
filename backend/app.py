from flask import Flask, render_template, send_from_directory, request, jsonify, redirect, session
import os
from models.user import User
import dotenv

# Load environment variables from .env file
dotenv.load_dotenv()

# Get the absolute path of the project root
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

# Configure Flask to find templates and static files in your 'frontend' directory
app = Flask(__name__,
            template_folder=os.path.join(project_root, 'frontend'),
            static_folder=os.path.join(project_root, 'frontend'))

# Set a secret key for session management
app.secret_key = os.getenv('FLASK_SECRET_KEY')  # Change this to a secure secret key in production

# Initialize the User model
user_model = User()

@app.route('/')
def home():
    """
    Redirects to login page if not logged in, otherwise to profiles page
    """
    if 'username' not in session:
        return redirect('/login.html')
    return redirect('/profiles.html')

@app.route('/login.html')
def login_page():
    """
    Serves the login page
    """
    return render_template('login.html')

@app.route('/signup.html')
def signup_page():
    """
    Serves the signup page
    """
    return render_template('signup.html')

@app.route('/api/login', methods=['POST'])
def login():
    """
    Handles login API requests
    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if user_model.validate_login(username, password):
        session['username'] = username
        return jsonify({'message': 'Login successful'}), 200
    return jsonify({'message': 'Invalid credentials'}), 401

@app.route('/api/signup', methods=['POST'])
def signup():
    """
    Handles signup API requests
    """
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    success, message = user_model.create_user(username, password)
    if success:
        session['username'] = username
        return jsonify({'message': message}), 200
    return jsonify({'message': message}), 400

@app.route('/api/logout')
def logout():
    """
    Handles logout requests
    """
    session.pop('username', None)
    return redirect('/login.html')

@app.route('/api/current-user')
def current_user():
    """
    Returns the current logged-in user's information
    """
    if 'username' in session:
        return jsonify({'username': session['username']}), 200
    return jsonify({'message': 'Not logged in'}), 401

@app.route('/profiles.html')
def profiles():
    """
    Serves the profiles page if logged in
    """
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('profiles.html')

@app.route('/index.html')
def index():
    """
    Serves the main index page if logged in
    """
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('index.html')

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
