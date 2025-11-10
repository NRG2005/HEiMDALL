import pytest
import os
import csv
import json
from unittest.mock import patch
from backend.models.user import User

@pytest.fixture
def temp_user_model(tmp_path):
    """
    Fixture to create a User model instance pointing to temporary
    files for users.csv and profiles.json.
    """
    users_csv_path = tmp_path / "test_users.csv"
    profiles_json_path = tmp_path / "test_profiles.json"

    # Create the User instance and set its file paths on the instance
    user = User()
    # assign instance attributes (ensure strings for file operations)
    user.file_path = str(users_csv_path)
    user.profiles_path = str(profiles_json_path)

    # Ensure storage files exist for the test
    user._ensure_files_exist()

    yield user

# --- Unit Tests for backend/models/user.py ---

def test_user_creation_and_get_user(temp_user_model):
    """
    Tests creating a user and then retrieving them.
    This also implicitly tests _ensure_files_exist.
    """
    # 1. Test creation
    success, message = temp_user_model.create_user("testuser", "password123")
    assert success is True
    assert message == "User created successfully"

    # 2. Test retrieval
    user_data = temp_user_model.get_user("testuser")
    assert user_data is not None
    assert user_data['username'] == "testuser"
    
    # 3. Check the CSV content directly
    with open(temp_user_model.file_path, 'r') as f:
        reader = csv.DictReader(f)
        users = list(reader)
        assert len(users) == 1
        assert users[0]['username'] == "testuser"

def test_create_duplicate_user(temp_user_model):
    """
    Tests that creating a user with a duplicate username fails.
    """
    # Create the first user
    temp_user_model.create_user("duplicate", "pass1")
    
    # Try to create the same user again
    success, message = temp_user_model.create_user("duplicate", "pass2")
    
    assert success is False
    assert message == "Username already exists"

def test_get_nonexistent_user(temp_user_model):
    """
    Tests that get_user returns None for a user that doesn't exist.
    """
    user_data = temp_user_model.get_user("nonexistent")
    assert user_data is None

def test_validate_login_success(temp_user_model):
    """
    Tests a successful login validation.
    """
    temp_user_model.create_user("login_user", "correct_password")
    
    # Test with correct password
    is_valid = temp_user_model.validate_login("login_user", "correct_password")
    assert is_valid is True

def test_validate_login_wrong_password(temp_user_model):
    """
    Tests a failed login validation due to an incorrect password.
    """
    temp_user_model.create_user("login_user", "correct_password")
    
    # Test with wrong password
    is_valid = temp_user_model.validate_login("login_user", "wrong_password")
    assert is_valid is False

def test_validate_login_nonexistent_user(temp_user_model):
    """
    Tests a failed login validation for a user that doesn't exist.
    """
    is_valid = temp_user_model.validate_login("no_such_user", "password")
    assert is_valid is False

def test_save_and_get_profiles(temp_user_model):
    """
    Tests saving profile data for a user and then retrieving it.
    """
    username = "profile_user"
    profile_data = [{"id": 1, "name": "Main"}, {"id": 2, "name": "Guest"}]
    
    # 1. Test get_profiles on a new user (should be empty)
    profiles = temp_user_model.get_profiles(username)
    assert profiles == []
    
    # 2. Test save_profiles
    save_success = temp_user_model.save_profiles(username, profile_data)
    assert save_success is True
    
    # 3. Test get_profiles after saving
    profiles = temp_user_model.get_profiles(username)
    assert profiles == profile_data
    assert profiles[0]['name'] == "Main"

def test_save_profiles_overwrites_existing(temp_user_model):
    """
    Tests that saving profiles overwrites any existing data for that user.
    """
    username = "profile_user"
    old_data = [{"id": 1, "name": "Old"}]
    new_data = [{"id": 2, "name": "New"}]

    # Save old data
    temp_user_model.save_profiles(username, old_data)
    profiles = temp_user_model.get_profiles(username)
    assert profiles == old_data
    
    # Save new data
    temp_user_model.save_profiles(username, new_data)
    profiles = temp_user_model.get_profiles(username)
    assert profiles == new_data # Should be overwritten
    assert profiles[0]['name'] == "New"