import sqlite3
from config import DB_PATH


def get_connection():
    """Вернуть соединение с БД. Row factory даёт доступ к полям по имени."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Создать таблицу если её нет. Вызывается при первом запуске."""
    conn = get_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS games (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            title        TEXT    NOT NULL,
            genre        TEXT,
            platform     TEXT,
            status       TEXT    DEFAULT 'want',
            rating       INTEGER,
            hours_played INTEGER DEFAULT 0,
            note         TEXT,
            created_at   TEXT    DEFAULT (datetime('now', 'localtime'))
        )
    ''')
    conn.commit()
    conn.close()


# ── CRUD-функции ──────────────────────────────────────────────────────────────

def get_all_games():
    """Получить все игры, сортировка по дате добавления (новые первые)."""
    conn = get_connection()
    games = conn.execute(
        'SELECT * FROM games ORDER BY created_at DESC'
    ).fetchall()
    conn.close()
    return games


def add_game(title, genre, platform, status, rating, hours_played, note):
    """Добавить новую игру. Параметризованный запрос — защита от SQL-инъекций."""
    conn = get_connection()
    conn.execute(
        '''INSERT INTO games (title, genre, platform, status, rating, hours_played, note)
           VALUES (?, ?, ?, ?, ?, ?, ?)''',
        (title, genre, platform, status, rating, hours_played, note)
    )
    conn.commit()
    conn.close()


def delete_game(game_id):
    """Удалить игру по ID."""
    conn = get_connection()
    conn.execute('DELETE FROM games WHERE id = ?', (game_id,))
    conn.commit()
    conn.close()


def toggle_status(game_id):
    """Переключить статус игры по циклу: want → playing → completed → want."""
    conn = get_connection()
    current = conn.execute(
        'SELECT status FROM games WHERE id = ?', (game_id,)
    ).fetchone()
    if current:
        cycle = {'want': 'playing', 'playing': 'completed', 'completed': 'want'}
        new_status = cycle.get(current['status'], 'want')
        conn.execute(
            'UPDATE games SET status = ? WHERE id = ?', (new_status, game_id)
        )
        conn.commit()
    conn.close()


def get_stats():
    """Вернуть агрегированную статистику для страницы /stats."""
    conn = get_connection()

    total = conn.execute('SELECT COUNT(*) FROM games').fetchone()[0]
    completed = conn.execute(
        "SELECT COUNT(*) FROM games WHERE status = 'completed'"
    ).fetchone()[0]
    playing = conn.execute(
        "SELECT COUNT(*) FROM games WHERE status = 'playing'"
    ).fetchone()[0]
    want = conn.execute(
        "SELECT COUNT(*) FROM games WHERE status = 'want'"
    ).fetchone()[0]

    avg_rating = conn.execute(
        'SELECT ROUND(AVG(rating), 1) FROM games WHERE rating IS NOT NULL'
    ).fetchone()[0]

    total_hours = conn.execute(
        'SELECT COALESCE(SUM(hours_played), 0) FROM games'
    ).fetchone()[0]

    # Разбивка по жанрам
    by_genre = conn.execute('''
        SELECT COALESCE(genre, 'Не указан') as genre, COUNT(*) as cnt
        FROM games
        GROUP BY genre
        ORDER BY cnt DESC
    ''').fetchall()

    # Разбивка по платформам
    by_platform = conn.execute('''
        SELECT COALESCE(platform, 'Не указана') as platform, COUNT(*) as cnt
        FROM games
        GROUP BY platform
        ORDER BY cnt DESC
    ''').fetchall()

    conn.close()
    return {
        'total': total,
        'completed': completed,
        'playing': playing,
        'want': want,
        'avg_rating': avg_rating or '—',
        'total_hours': total_hours,
        'by_genre': by_genre,
        'by_platform': by_platform,
    }
