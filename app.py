from flask import Flask, render_template, request, redirect, url_for, flash
from markupsafe import escape
from config import APP_NAME, SECRET_KEY, DEBUG
from database import (
    init_db, get_all_games, add_game,
    delete_game, toggle_status, get_stats
)

app = Flask(__name__)
app.secret_key = SECRET_KEY


# ── Главная страница ──────────────────────────────────────────────────────────
@app.route('/', methods=['GET', 'POST'])
def index():
    """Главная: список игр + форма добавления."""
    if request.method == 'POST':
        title        = request.form.get('title', '').strip()
        genre        = request.form.get('genre', '').strip()
        platform     = request.form.get('platform', '').strip()
        status       = request.form.get('status', 'want')
        hours_played = request.form.get('hours_played', '0').strip()
        note         = request.form.get('note', '').strip()

        # Рейтинг — необязателен
        rating_raw = request.form.get('rating', '').strip()
        rating = int(rating_raw) if rating_raw.isdigit() else None

        errors = []
        if not title:
            errors.append('Поле «Название» обязательно.')
        if len(title) > 200:
            errors.append('Название не должно превышать 200 символов.')
        if status not in ('want', 'playing', 'completed'):
            errors.append('Недопустимый статус.')
        if rating is not None and not (1 <= rating <= 10):
            errors.append('Рейтинг должен быть от 1 до 10.')

        try:
            hours_played = int(hours_played)
            if hours_played < 0:
                raise ValueError
        except ValueError:
            hours_played = 0

        if errors:
            for err in errors:
                flash(err, 'error')
        else:
            add_game(title, genre, platform, status, rating, hours_played, note)
            flash(f'Игра «{title}» добавлена!', 'success')

        return redirect(url_for('index'))  # POST → Redirect → GET

    games = get_all_games()
    return render_template('index.html', games=games, app_name=APP_NAME)


# ── Статистика ────────────────────────────────────────────────────────────────
@app.route('/stats')
def stats():
    """Страница /stats: агрегированные данные из БД."""
    data = get_stats()
    return render_template('stats.html', data=data, app_name=APP_NAME)


# ── Удаление с подтверждением ─────────────────────────────────────────────────
@app.route('/delete/<int:game_id>', methods=['GET', 'POST'])
def delete(game_id):
    """GET: страница подтверждения. POST: выполнить удаление."""
    if request.method == 'POST':
        delete_game(game_id)
        flash('Игра удалена.', 'info')
        return redirect(url_for('index'))
    return render_template('confirm_delete.html',
                           game_id=game_id, app_name=APP_NAME)


# ── Переключение статуса ──────────────────────────────────────────────────────
@app.route('/toggle/<int:game_id>')
def toggle(game_id):
    """Переключить статус игры: want → playing → completed → want."""
    toggle_status(game_id)
    return redirect(url_for('index'))


# ── XSS-демонстрация ──────────────────────────────────────────────────────────
@app.route('/xss-demo')
def xss_demo():
    """Демонстрация работы escape() из markupsafe."""
    payload = "<script>alert('XSS!')</script>"
    unsafe = payload
    safe_escaped = escape(payload)
    print(f'Исходная строка: {payload}')
    print(f'После escape():  {safe_escaped}')
    return render_template('xss_demo.html',
                           unsafe=unsafe,
                           safe_escaped=safe_escaped,
                           app_name=APP_NAME)


if __name__ == '__main__':
    init_db()
    app.run(debug=DEBUG)
