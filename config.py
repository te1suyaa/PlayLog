import os

# Название приложения
APP_NAME = 'PlayLog'

# База данных
DB_NAME = 'playlog.db'
DB_PATH = os.path.join(os.path.dirname(__file__), DB_NAME)

# Flask
SECRET_KEY = 'playlog-secret-key-замените-перед-деплоем'
DEBUG = True
