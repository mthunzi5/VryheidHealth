import os

basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'change-this-to-a-strong-secret'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'sqlite:///' + os.path.join(basedir, 'mycare.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    ADMIN_DELETE_CODE = os.environ.get('ADMIN_DELETE_CODE') or 'SECRET-DELETE-CODE-2026'
