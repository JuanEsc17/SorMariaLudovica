import os
from pathlib import Path
from dotenv import load_dotenv
from cachelib import FileSystemCache
from datetime import timedelta

_ADMIN_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _ADMIN_DIR.parent

load_dotenv(_ROOT_DIR / ".env")
load_dotenv(_ADMIN_DIR / ".env")
load_dotenv(_ADMIN_DIR / ".env.production")
load_dotenv(Path.cwd() / ".env")
load_dotenv(Path.cwd() / ".env.production")
load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY')
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    TESTING = False

    #Flask-Session la sesion se guarda en el servidor y la cookie del navegador solo lleva el id de la sesion

    #Backend donde se guardan las sesiones
    SESSION_TYPE ='cachelib'
    #Cada sesion es un archivo en flask_session/
    SESSION_CACHELIB = FileSystemCache(
        cache_dir='flask_session', threshold=500 
    )
    #La cookie tiene fecha de expiracion
    SESSION_PERMANENT = True
    #Duracion de la sesion: pasado ese tiempo tiene que volver a logearse
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)
    #JavaScript no puede leer la cookie (proteccion ante XSS)
    SESSION_COOKIE_HTTPONLY = True
    #No se envia la cookie desde formularios de otros sitios (anti CSRF)
    SESSION_COOKIE_SAMESITE = 'Lax'

    GOOGLE_CLIENT_ID = os.getenv("GOOGLE_CLIENT_ID")

class DevelopmentConfig(Config):
    TESTING = False
    DB_USER = os.environ.get('DB_USER', 'admin')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'admin')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    DB_NAME = os.environ.get('DB_NAME', 'ludovica')
    SQLALCHEMY_ENGINES = {
        'default': f'postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    }

class ProductionConfig(Config):
    SQLALCHEMY_ENGINES = {
        'default': os.environ.get('DATABASE_URL')
    }


class TestingConfig(Config):
    TESTING = True


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}