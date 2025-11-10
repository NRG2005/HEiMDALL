import pytest
import sys
import os
import json
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

# Now we can import the app
from backend.app import app, user_model

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SECRET_KEY'] = 'test_secret_key'  # Use a consistent key for testing

    with app.test_client() as client:
        yield client

# --- Unit Tests ---

def test_profiles_requires_login(client):
    """GET /api/profiles should require login when no session present."""
    resp = client.get('/api/profiles')
    assert resp.status_code == 401

def test_profiles_server_error_when_user_model_raises(client, mocker):
    """If user_model.get_profiles raises, endpoint should return 500."""
    mocker.patch.object(user_model, 'get_profiles', side_effect=Exception("db failure"))
    # set a valid session to pass auth
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'

    resp = client.get('/api/profiles')
    assert resp.status_code == 500

def test_signup_handles_create_user_exception(client, mocker):
    """If create_user throws, signup should return 500."""
    mocker.patch.object(user_model, 'create_user', side_effect=Exception("create failed"))

    resp = client.post('/api/signup',
                       data=json.dumps({'username': 'u', 'password': 'p'}),
                       content_type='application/json')
    assert resp.status_code == 500

def test_movies_popular_handles_fetch_exception(client, mocker):
    """If fetch_tmdb raises, movies/popular should return 500 (with valid session)."""
    mocker.patch('backend.app.fetch_tmdb', side_effect=Exception("tmdb down"))
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'

    resp = client.get('/api/movies/popular')
    assert resp.status_code == 500

def test_login_bad_json_returns_400(client):
    """Sending invalid JSON should result in 400 (bad request)."""
    # This test assumes you have `silent=True` in app.py's get_json() call
    resp = client.post('/api/login', data='{"username": "a", "password": }', content_type='application/json')
    assert resp.status_code in (400, 422)  # accept common handlers for bad JSON

def test_login_page_loads(client):
    """
    Test: GET /login.html
    Ensures the login page loads successfully.
    """
    response = client.get('/login.html')
    assert response.status_code == 200
    assert b"Login to HEiMDALL" in response.data

def test_signup_page_loads(client):
    """
    Test: GET /signup.html
    Ensures the signup page loads successfully.
    """
    response = client.get('/signup.html')
    assert response.status_code == 200
    assert b"Create Account" in response.data

def test_home_redirects_to_login(client):
    """
    Test: GET /
    Ensures the root URL redirects to /login.html when not logged in.
    """
    response = client.get('/')
    assert response.status_code == 302
    assert response.location == '/login.html'

# --- Integration Tests (Protected Routes & Logic) ---

def test_popular_movies_requires_login(client):
    """
    Test: GET /api/movies/popular (Protected)
    Ensures that a protected API route returns 401 Unauthorized when not logged in.
    """
    response = client.get('/api/movies/popular')
    assert response.status_code == 401
    assert b"Not logged in" in response.data

def test_login_success(client, mocker):
    """
    Test: POST /api/login (Success)
    Mocks a successful user validation and checks for a 200 OK and session creation.
    """
    # Mock the user_model.validate_login method to return True
    mocker.patch.object(user_model, 'validate_login', return_value=True)
    
    response = client.post('/api/login',
                           data=json.dumps({'username': 'testuser', 'password': 'password'}),
                           content_type='application/json')
    
    assert response.status_code == 200
    assert b"Login successful" in response.data
    
    # Check that the session was set
    with client.session_transaction() as session:
        assert session['username'] == 'testuser'

def test_login_failure(client, mocker):
    """
    Test: POST /api/login (Failure)
    Mocks a failed user validation and checks for a 401 Unauthorized.
    """
    # Mock the user_model.validate_login method to return False
    mocker.patch.object(user_model, 'validate_login', return_value=False)
    
    response = client.post('/api/login',
                           data=json.dumps({'username': 'testuser', 'password': 'wrongpassword'}),
                           content_type='application/json')
    
    assert response.status_code == 401
    assert b"Invalid credentials" in response.data

def test_signup_success(client, mocker):
    """
    Test: POST /api/signup (Success)
    Mocks a successful user creation and checks for 200 OK.
    """
    # Mock create_user to return success
    mocker.patch.object(user_model, 'create_user', return_value=(True, "User created successfully"))
    
    response = client.post('/api/signup',
                           data=json.dumps({'username': 'newuser', 'password': 'newpassword'}),
                           content_type='application/json')
    
    assert response.status_code == 200
    assert b"User created successfully" in response.data
    with client.session_transaction() as session:
        assert session['username'] == 'newuser'

def test_signup_failure_user_exists(client, mocker):
    """
    Test: POST /api/signup (Failure)
    Mocks a failed user creation (user exists) and checks for 400 Bad Request.
    """
    # Mock create_user to return failure
    mocker.patch.object(user_model, 'create_user', return_value=(False, "Username already exists"))
    
    response = client.post('/api/signup',
                           data=json.dumps({'username': 'existinguser', 'password': 'password'}),
                           content_type='application/json')
    
    assert response.status_code == 400
    assert b"Username already exists" in response.data

# --- System-like Test (Multi-step flow) ---

def test_login_and_get_profiles(client, mocker):
    """
    Test: (System Flow)
    1. Log in successfully (mocked).
    2. Use the session to fetch profiles (mocked).
    """
    # Mock validation
    mocker.patch.object(user_model, 'validate_login', return_value=True)
    
    # Mock profile data
    mock_profile_data = [{'id': 1, 'name': 'Test Profile', 'image': '...'}]
    mocker.patch.object(user_model, 'get_profiles', return_value=mock_profile_data)
    
    # Step 1: Log in
    client.post('/api/login',
                data=json.dumps({'username': 'testuser', 'password': 'password'}),
                content_type='application/json')
    
    # Step 2: Get profiles (now with a valid session)
    response = client.get('/api/profiles')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['profiles'] == mock_profile_data
    assert data['profiles'][0]['name'] == 'Test Profile'

def test_get_popular_movies_with_session(client, mocker):
    """
    Test: GET /api/movies/popular (Protected, with session)
    Mocks the TMDB API call (`fetch_tmdb`) and checks for valid data.
    """
    # Mock the internal fetch_tmdb function
    # We use 'backend.app.fetch_tmdb' because that's where it's defined
    mock_movie_data = [{'id': 123, 'title': 'Test Movie'}]
    mocker.patch('backend.app.fetch_tmdb', return_value={'results': mock_movie_data})
    
    # Log in first to establish a session
    with client.session_transaction() as session:
        session['username'] = 'testuser'
    
    # Now make the API call
    response = client.get('/api/movies/popular')
    
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data == mock_movie_data
    assert data[0]['title'] == 'Test Movie'

# --- Integration Tests for Untested API Routes ---

def test_logout(client):
    """
    Test: GET /api/logout
    Ensures the logout route clears the session and redirects.
    """
    # First, log in to create a session
    with client.session_transaction() as sess:
        sess['username'] = 'testuser_to_logout'
    
    # Check that the session was set
    with client.session_transaction() as sess:
        assert 'username' in sess

    # Now, call logout
    response = client.get('/api/logout')
    
    # Check for redirect to login page
    assert response.status_code == 302
    assert response.location == '/login.html'
    
    # Check that the session was cleared
    with client.session_transaction() as sess:
        assert 'username' not in sess

def test_current_user_api(client):
    """
    Test: GET /api/current-user
    Tests the current-user endpoint with and without a session.
    """
    # 1. Test when not logged in
    response = client.get('/api/current-user')
    assert response.status_code == 401
    
    # 2. Test when logged in
    with client.session_transaction() as sess:
        sess['username'] = 'current_user_test'
        
    response = client.get('/api/current-user')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['username'] == 'current_user_test'

def test_get_popular_tv_with_session(client, mocker):
    """
    Test: GET /api/tv/popular
    Tests a TV endpoint to improve coverage.
    """
    mock_tv_data = [{'id': 456, 'name': 'Test TV Show'}]
    mocker.patch('backend.app.fetch_tmdb', return_value={'results': mock_tv_data})
    
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
        
    response = client.get('/api/tv/popular')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data == mock_tv_data
    assert data[0]['name'] == 'Test TV Show'

def test_protected_page_loads_with_session(client):
    """
    Test: GET /index.html (Protected Page)
    Ensures a protected page loads when a session is present.
    """
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
        
    response = client.get('/index.html')
    assert response.status_code == 200
    assert b"HEiMDALL" in response.data # Check for a keyword from the page

def test_protected_page_redirects_without_session(client):
    """
    Test: GET /index.html (Protected Page)
    Ensures a protected page redirects to login when no session is present.
    """
    response = client.get('/index.html')
    assert response.status_code == 302
    assert response.location == '/login.html'

# --- System/Workflow Test for Watchlist ---

@patch('backend.app.save_watchlist')
@patch('backend.app.load_watchlist')
def test_system_watchlist_workflow(mock_load_watchlist, mock_save_watchlist, client):
    """
    Test: Full Watchlist Workflow (System Test)
    1. Log in.
    2. GET watchlist (should be empty).
    3. POST to add an item.
    4. GET watchlist (should have 1 item).
    5. DELETE the item.
    6. GET watchlist (should be empty again).
    """
    
    # This dictionary will act as our mock JSON file
    mock_db = {}

    # Configure mocks
    def load_watchlist():
        # Return a deep copy to prevent modification by reference
        return json.loads(json.dumps(mock_db))

    def save_watchlist(data):
        # Modify the mock_db in-place
        mock_db.clear()
        mock_db.update(data)
        return True

    mock_load_watchlist.side_effect = load_watchlist
    mock_save_watchlist.side_effect = save_watchlist

    # Step 1: Log in to create a session
    with client.session_transaction() as sess:
        sess['username'] = 'watchlist_user'
    
    user_key = "watchlist_user:default" # From app.py logic
    mock_movie_item = {
        'id': 550, 
        'title': 'Fight Club', 
        'media_type': 'movie', 
        'poster_path': '/pB8BM7pdSp6B6Ih7QZ4DrQ3PmJK.jpg'
    }

    # Step 2: GET watchlist (should be empty)
    response = client.get('/api/watchlist?profile=default')
    assert response.status_code == 200
    assert json.loads(response.data) == []
    assert mock_db.get(user_key) is None # Check that our mock DB is empty

    # Step 3: POST to add an item
    response = client.post('/api/watchlist',
                           data=json.dumps({'profile': 'default', 'item': mock_movie_item}),
                           content_type='application/json')
    assert response.status_code == 200
    assert b"Added to watchlist" in response.data
    
    # Check that save was called and our mock_db is updated
    mock_save_watchlist.assert_called_once()
    assert len(mock_db[user_key]) == 1
    assert mock_db[user_key][0]['id'] == 550

    # Step 4: GET watchlist (should have 1 item)
    response = client.get('/api/watchlist?profile=default')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert len(data) == 1
    assert data[0]['title'] == 'Fight Club'

    # Step 5: DELETE the item
    response = client.delete('/api/watchlist/550?profile=default')
    assert response.status_code == 200
    assert b"Removed from watchlist" in response.data
    
    # Check that save was called again and our mock_db is updated
    assert mock_save_watchlist.call_count == 2
    assert len(mock_db[user_key]) == 0
    
    # Step 6: GET watchlist (should be empty again)
    response = client.get('/api/watchlist?profile=default')
    assert response.status_code == 200
    assert json.loads(response.data) == []


# ========================================================
# ===== NEW TESTS TO PUSH COVERAGE > 75% =====
# ========================================================

def test_get_trending_movies_api(client, mocker):
    """Test: GET /api/movies/trending"""
    mock_data = [{'id': 789, 'title': 'Trending Movie'}]
    mocker.patch('backend.app.fetch_tmdb', return_value={'results': mock_data})
    
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
        
    response = client.get('/api/movies/trending')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data == mock_data

def test_get_top_rated_tv_api(client, mocker):
    """Test: GET /api/tv/top-rated"""
    mock_data = [{'id': 101, 'name': 'Top Rated TV'}]
    mocker.patch('backend.app.fetch_tmdb', return_value={'results': mock_data})
    
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
        
    response = client.get('/api/tv/top-rated')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data == mock_data

def test_search_media_api(client, mocker):
    """Test: GET /api/search"""
    mock_data = [{'id': 111, 'name': 'Search Result', 'media_type': 'movie', 'poster_path': '/img.jpg'}]
    mocker.patch('backend.app.fetch_tmdb', return_value={'results': mock_data})

    with client.session_transaction() as sess:
        sess['username'] = 'testuser'

    # 1. Test with a valid query
    response = client.get('/api/search?q=validquery')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data[0]['name'] == 'Search Result'

    # 2. Test with a short query (should return empty)
    response = client.get('/api/search?q=a')
    assert response.status_code == 200
    assert json.loads(response.data) == []
    
    # 3. Test with no query (should return empty)
    response = client.get('/api/search')
    assert response.status_code == 200
    assert json.loads(response.data) == []

def test_get_details_api(client, mocker):
    """Test: GET /api/details/<media_type>/<id>"""
    mock_details = {'id': 550, 'title': 'Fight Club'}
    mock_recs = {'results': [{'id': 551, 'title': 'Se7en'}]}
    
    # Mock fetch_tmdb to return different data based on call
    def fetch_side_effect(endpoint, extra_params={}):
        if 'recommendations' in endpoint:
            return mock_recs
        return mock_details

    mocker.patch('backend.app.fetch_tmdb', side_effect=fetch_side_effect)

    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
    
    response = client.get('/api/details/movie/550')
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['details']['title'] == 'Fight Club'
    assert data['recommendations'][0]['title'] == 'Se7en'

    # Test invalid media type
    response = client.get('/api/details/person/550')
    assert response.status_code == 400

def test_get_season_details_api(client, mocker):
    """Test: GET /api/tv/<id>/season/<num>"""
    mock_season = {'id': 12345, 'season_number': 1, 'episodes': []}
    mocker.patch('backend.app.fetch_tmdb', return_value=mock_season)

    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
    
    response = client.get('/api/tv/1399/season/1') # 1399 is Game of Thrones
    assert response.status_code == 200
    data = json.loads(response.data)
    assert data['season_number'] == 1

@patch('backend.app.requests.get')
def test_fetch_tmdb_helper_error(mock_requests_get, client):
    """Tests that the fetch_tmdb helper raises an exception on request error."""
    mock_requests_get.side_effect = Exception("TMDB is down")
    
    with client.session_transaction() as sess:
        sess['username'] = 'testuser'

    resp = client.get('/api/movies/popular')
    assert resp.status_code == 500

def test_save_profiles_api(client, mocker):
    """Test: POST /api/profiles"""
    # Mock the model method to just return True
    mocker.patch.object(user_model, 'save_profiles', return_value=True)

    with client.session_transaction() as sess:
        sess['username'] = 'testuser'
    
    profiles_to_save = [{'id': 1, 'name': 'New Profile'}]
    
    response = client.post('/api/profiles',
                           data=json.dumps({'profiles': profiles_to_save}),
                           content_type='application/json')
    
    assert response.status_code == 200
    assert b"Profiles saved successfully" in response.data
    # Verify the model was called correctly
    user_model.save_profiles.assert_called_with('testuser', profiles_to_save)