import csv
import os

class User:
    def __init__(self):
        self.file_path = os.path.join(os.path.dirname(__file__), 'users.csv')
        self._ensure_csv_exists()

    def _ensure_csv_exists(self):
        if not os.path.exists(self.file_path):
            with open(self.file_path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['username', 'password'])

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
