# backend/app.py
from flask import Flask, render_template, send_from_directory, request, jsonify, redirect, session, abort
import os
import requests
import dotenv
import json

dotenv.load_dotenv()

project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FRONTEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
WATCHLIST_FILE = os.path.join(os.path.dirname(__file__), 'models', 'watchlist.json')

def load_watchlist():
    """Load watchlist data from JSON file"""
    try:
        with open(WATCHLIST_FILE, 'r') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save_watchlist(data):
    """Save watchlist data to JSON file"""
    with open(WATCHLIST_FILE, 'w') as f:
        json.dump(data, f, indent=2)

app = Flask(__name__,
            template_folder=FRONTEND_DIR,
            static_folder=None)

# Secret keys
app.secret_key = os.getenv('FLASK_SECRET_KEY') 
TMDB_API_KEY = os.getenv('TMDB_API_KEY')
TMDB_BASE_URL = "https://api.themoviedb.org/3"

# Initialize the User model
from models.user import User # change to .models.user when running pytest
user_model = User()

@app.route('/')
def home():
    if 'username' not in session:
        return redirect('/login.html')
    return redirect('/index.html')

@app.route('/login.html')
def login_page():
    return render_template('login.html')

@app.route('/signup.html')
def signup_page():
    return render_template('signup.html')

@app.route('/profiles.html')
def profiles():
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('profiles.html')

@app.route('/index.html')
def index():
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('index.html')

@app.route('/search.html')
def search_page():
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('search.html')

@app.route('/details/<media_type>/<int:tmdb_id>')
def details_page(media_type, tmdb_id):
    if 'username' not in session:
        return redirect('/login.html')
    
    if media_type not in ['movie', 'tv']:
        abort(404, "Invalid media type")
        
    return render_template('details.html', media_type=media_type, tmdb_id=tmdb_id)

@app.route('/watchlist.html')
def watchlist_page():
    """Serve the watchlist page"""
    if 'username' not in session:
        return redirect('/login.html')
    return render_template('watchlist.html')

@app.route('/watch/movie/<int:tmdb_id>')
def watch_movie(tmdb_id):
    """
    Serves the video player page for MOVIES
    """
    if 'username' not in session:
        return redirect('/login.html')
    # Pass the ID and media_type to the template
    return render_template('watch.html', tmdb_id=tmdb_id, media_type='movie')

@app.route('/watch/tv/<int:tmdb_id>/s/<int:season_num>/e/<int:episode_num>')
def watch_tv(tmdb_id, season_num, episode_num):
    """
    Serves the video player page for a specific TV SHOW episode.
    """
    if 'username' not in session:
        return redirect('/login.html')
    
    # Pass all IDs to the template
    return render_template('watch.html', 
                           tmdb_id=tmdb_id, 
                           media_type='tv', 
                           season_num=season_num, 
                           episode_num=episode_num)

# --- Asset Serving Routes ---

@app.route('/js/<path:filename>')
def serve_js(filename):
    return send_from_directory(os.path.join(project_root, 'frontend', 'js'), filename)

@app.route('/css/<path:filename>')
def serve_css(filename):
    return send_from_directory(os.path.join(project_root, 'frontend', 'css'), filename)

@app.route('/assets/<path:filename>')
def serve_assets(filename):
    return send_from_directory(os.path.join(project_root, 'frontend', 'assets'), filename)

# --- Authentication API Routes ---

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({'message': 'Invalid JSON'}), 400
        
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({'message': 'Username and password are required'}), 400

        if user_model.validate_login(username, password):
            session['username'] = username
            return jsonify({'message': 'Login successful'}), 200
        return jsonify({'message': 'Invalid credentials'}), 401
    except Exception as e:
        print(f"Error in login: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'Invalid JSON'}), 400
            
        username = data.get('username')
        password = data.get('password')

        if not username or not password:
             return jsonify({'message': 'Username and password are required'}), 400
        
        success, message = user_model.create_user(username, password)
        if success:
            session['username'] = username
            return jsonify({'message': message}), 200
        return jsonify({'message': message}), 400
    except Exception as e:
        print(f"Error in signup: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/logout')
def logout():
    session.pop('username', None)
    return redirect('/login.html')

@app.route('/api/current-user')
def current_user():
    if 'username' in session:
        return jsonify({'username': session['username']}), 200
    return jsonify({'message': 'Not logged in'}), 401

# --- Profile API Routes ---

@app.route('/api/profiles', methods=['GET'])
def get_profiles():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        profiles = user_model.get_profiles(session['username'])
        return jsonify({'profiles': profiles}), 200
    except Exception as e:
        print(f"Error in get_profiles: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/profiles', methods=['POST'])
def save_profiles():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({'message': 'Invalid JSON'}), 400

        profiles = data.get('profiles', [])
        
        if user_model.save_profiles(session['username'], profiles):
            return jsonify({'message': 'Profiles saved successfully'}), 200
        return jsonify({'message': 'Error saving profiles'}), 400
    except Exception as e:
        print(f"Error in save_profiles: {e}")
        return jsonify({'message': 'Internal server error'}), 500

# --- TMDB API Helper Function ---

def fetch_tmdb(endpoint, extra_params={}):
    """
    Helper function to fetch data from TMDB API
    """
    if not TMDB_API_KEY:
        abort(500, "TMDB API key not configured")

    full_url = f"{TMDB_BASE_URL}{endpoint}"
    params = {'api_key': TMDB_API_KEY, 'language': 'en-US'}
    params.update(extra_params)

    try:
        response = requests.get(full_url, params=params)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as e:
        print(f"Error fetching data from TMDB: {str(e)}")
        raise Exception(f"Error fetching data from TMDB: {str(e)}")

# --- Movie API Routes ---

@app.route('/api/movies/popular')
def get_popular_movies():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/movie/popular')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_popular_movies: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/movies/trending')
def get_trending_movies():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/trending/movie/week')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_trending_movies: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/movies/top-rated')
def get_top_rated_movies():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/movie/top_rated')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_top_rated_movies: {e}")
        return jsonify({'message': 'Internal server error'}), 500

# --- TV Show API Routes ---

@app.route('/api/tv/popular')
def get_popular_tv():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/tv/popular')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_popular_tv: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/tv/trending')
def get_trending_tv():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/trending/tv/week')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_trending_tv: {e}")
        return jsonify({'message': 'Internal server error'}), 500
    
@app.route('/api/tv/top-rated')
def get_top_rated_tv():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        data = fetch_tmdb('/tv/top_rated')
        return jsonify(data.get('results', []))
    except Exception as e:
        print(f"Error in get_top_rated_tv: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/genres/<media_type>')
def get_genres(media_type):
    """
    Fetches the list of genres for either 'movie' or 'tv'.
    """
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        if media_type not in ['movie', 'tv']:
            return jsonify({'message': 'Invalid media type'}), 400
        
        data = fetch_tmdb(f'/genre/{media_type}/list')
        return jsonify(data.get('genres', []))
    except Exception as e:
        print(f"Error in get_genres: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/discover')
def discover_media():
    """
    Fetches media based on filters (type, genre, year, page).
    """
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401

    try:
        media_type = request.args.get('type', 'movie')
        genre = request.args.get('genre')
        year = request.args.get('year')
        sort_by = request.args.get('sort', 'popularity.desc')
        page = request.args.get('page', '1')

        endpoint = f'/discover/{media_type}'
        params = {
            'sort_by': sort_by,
            'include_adult': 'false',
            'page': page
        }

        if genre:
            params['with_genres'] = genre
        
        if media_type == 'movie' and year:
            params['primary_release_year'] = year
        elif media_type == 'tv' and year:
            params['first_air_date_year'] = year

        data = fetch_tmdb(endpoint, extra_params=params)
        return jsonify({
            'results': data.get('results', []),
            'page': data.get('page', 1),
            'total_pages': data.get('total_pages', 1)
        })
    except Exception as e:
        print(f"Error in discover_media: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/search')
def search_media():
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    try:
        query = request.args.get('q')
        
        if not query or len(query) < 2:
            return jsonify([])

        data = fetch_tmdb('/search/multi', {'query': query, 'include_adult': 'false'})
        
        filtered_results = [
            item for item in data.get('results', [])
            if item.get('media_type') in ['movie', 'tv'] and item.get('poster_path')
        ]
        return jsonify(filtered_results)
    except Exception as e:
        print(f"Error in search_media: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/details/<media_type>/<int:tmdb_id>')
def get_details(media_type, tmdb_id):
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    if media_type not in ['movie', 'tv']:
        return jsonify({'message': 'Invalid media type'}), 400

    try:
        details_data = fetch_tmdb(f'/{media_type}/{tmdb_id}')
        recommendations_data = fetch_tmdb(f'/{media_type}/{tmdb_id}/recommendations')

        combined_data = {
            'details': details_data,
            'recommendations': recommendations_data.get('results', [])
        }
        return jsonify(combined_data)
    except Exception as e:
        print(f"Error in get_details: {e}")
        return jsonify({'message': 'Error fetching details from provider.'}), 500

@app.route('/api/tv/<int:tv_id>/season/<int:season_number>')
def get_season_details(tv_id, season_number):
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        season_data = fetch_tmdb(f'/tv/{tv_id}/season/{season_number}')
        return jsonify(season_data)
    except Exception as e:
        print(f"Error in get_season_details: {e}")
        return jsonify({'message': 'Error fetching season details.'}), 500

@app.route('/api/watchlist', methods=['GET'])
def get_watchlist():
    """Get watchlist items for current user and profile"""
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        username = session['username']
        profile = request.args.get('profile', 'default')
        
        watchlist_data = load_watchlist()
        user_key = f"{username}:{profile}"
        
        return jsonify(watchlist_data.get(user_key, [])), 200
    except Exception as e:
        print(f"Error in get_watchlist: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/watchlist', methods=['POST'])
def add_to_watchlist():
    """Add an item to the watchlist"""
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        username = session['username']
        data = request.get_json()
        if not data:
            return jsonify({'message': 'Invalid JSON'}), 400

        profile = data.get('profile', 'default')
        item = data.get('item')
        
        if not item:
            return jsonify({'message': 'No item provided'}), 400
        
        watchlist_data = load_watchlist()
        user_key = f"{username}:{profile}"
        
        if user_key not in watchlist_data:
            watchlist_data[user_key] = []
        
        existing_ids = [i['id'] for i in watchlist_data[user_key]]
        if item['id'] not in existing_ids:
            watchlist_data[user_key].append(item)
            save_watchlist(watchlist_data)
            return jsonify({'message': 'Added to watchlist'}), 200
        
        return jsonify({'message': 'Already in watchlist'}), 200
    except Exception as e:
        print(f"Error in add_to_watchlist: {e}")
        return jsonify({'message': 'Internal server error'}), 500
    
@app.route('/api/watchlist/<int:item_id>', methods=['DELETE'])
def remove_from_watchlist(item_id):
    """Remove an item from the watchlist"""
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        username = session['username']
        profile = request.args.get('profile', 'default')
        
        watchlist_data = load_watchlist()
        user_key = f"{username}:{profile}"
        
        if user_key in watchlist_data:
            watchlist_data[user_key] = [
                item for item in watchlist_data[user_key] 
                if item['id'] != item_id
            ]
            save_watchlist(watchlist_data)
        
        return jsonify({'message': 'Removed from watchlist'}), 200
    except Exception as e:
        print(f"Error in remove_from_watchlist: {e}")
        return jsonify({'message': 'Internal server error'}), 500

@app.route('/api/watchlist/profile/<profile_name>', methods=['DELETE'])
def delete_profile_watchlist(profile_name):
    """Delete all watchlist data for a specific profile"""
    if 'username' not in session:
        return jsonify({'message': 'Not logged in'}), 401
    
    try:
        username = session['username']
        user_key = f"{username}:{profile_name}"
        
        watchlist_data = load_watchlist()
        
        if user_key in watchlist_data:
            del watchlist_data[user_key]
            save_watchlist(watchlist_data)
            return jsonify({'message': 'Profile watchlist deleted'}), 200
        
        return jsonify({'message': 'No watchlist data found'}), 200
    except Exception as e:
        print(f"Error in delete_profile_watchlist: {e}")
        return jsonify({'message': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8000, debug=True)