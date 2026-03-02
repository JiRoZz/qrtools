import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'uploads')
    ALLOWED_EXTENSIONS = {'txt', 'docx'}  # .doc not directly supported (requires extra tools)
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB upload limit