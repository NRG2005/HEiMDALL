import csv
import os
import json

class User:
    def __init__(self):
        self.file_path = os.path.join(os.path.dirname(__file__), 'users.csv')
        self.profiles_path = os.path.join(os.path.dirname(__file__), 'profiles.json')
        self._ensure_files_exist()

    def _ensure_files_exist(self):
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['username', 'password'])

        if not os.path.exists(self.profiles_path):
            with open(self.profiles_path, 'w') as f:
                json.dump({}, f)

    def create_user(self, username, password):
        if self.get_user(username):
            return False, "Username already exists"
        
        with open(self.file_path, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([username, password])
        return True, "User created successfully"

    def get_user(self, username):
        with open(self.file_path, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row['username'] == username:
                    return row
        return None

    def validate_login(self, username, password):
        user = self.get_user(username)
        if user and user['password'] == password:
            return True
        return False
    
    def get_profiles(self, username):
        with open(self.profiles_path, 'r') as f:
            profiles = json.load(f)
            return profiles.get(username, [])

    def save_profiles(self, username, profiles):
        with open(self.profiles_path, 'r') as f:
            all_profiles = json.load(f)
        
        all_profiles[username] = profiles
        
        with open(self.profiles_path, 'w') as f:
            json.dump(all_profiles, f)
        return True
