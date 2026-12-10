from flask import Blueprint, flash, g, redirect, render_template, request, url_for
from werkzeug.exceptions import abort

from flaskr.auth import login_required
from flaskr.db import get_db

bp = Blueprint('blog', __name__)


@bp.route('/')
def index():
    db = get_db()

    q = request.args.get('q', '').strip()
    sort = request.args.get('sort', 'new')
    order = 'DESC' if sort == 'new' else 'ASC'

    if q:
        posts = db.execute(
            'SELECT p.id, title, body, created, author_id, username'
            ' FROM post p JOIN user u ON p.author_id = u.id'
            f' WHERE p.title LIKE ?'
            f' ORDER BY created {order}',
            ('%' + q + '%',)
        ).fetchall()
    else:
        posts = db.execute(
            'SELECT p.id, title, body, created, author_id, username'
            ' FROM post p JOIN user u ON p.author_id = u.id'
            f' ORDER BY created {order}'
        ).fetchall()

    posts_tags = {}
    for post in posts:
        rows = db.execute(
            'SELECT t.title FROM tags t'
            ' JOIN post_tags pt ON pt.tag_id = t.id'
            ' WHERE pt.post_id = ?',
            (post['id'],)
        ).fetchall()
        posts_tags[post['id']] = [r['title'] for r in rows]

    likes = {}
    for post in posts:
        row = db.execute(
            'SELECT COUNT(*) AS c FROM likes WHERE post_id = ?',
            (post['id'],)
        ).fetchone()
        likes[post['id']] = row['c']

    return render_template(
        'blog/index.html',
        posts=posts,
        posts_tags=posts_tags,
        likes=likes,
        q=q,
        sort=sort,
    )


@bp.route('/create', methods=('GET', 'POST'))
@login_required
def create():
    if request.method == 'POST':
        title = request.form['title'].strip()
        body = request.form['body'].strip()
        tags_titles = request.form.get('tags', '').strip()
        valid_tags = [t.strip() for t in tags_titles.split(',') if t.strip()]

        error = None
        if not title:
            error = 'Title is required.'

        if error is not None:
            flash(error, 'error')
        else:
            db = get_db()
            try:
                new_post = db.execute(
                    'INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)',
                    (title, body, g.user['id'])
                )
                post_id = new_post.lastrowid

                for tag_title in valid_tags:
                    tag = db.execute(
                        'SELECT id FROM tags WHERE title = ?', (tag_title,)
                    ).fetchone()
                    if tag is None:
                        db.execute('INSERT INTO tags (title) VALUES (?)', (tag_title,))
                        tag = db.execute(
                            'SELECT id FROM tags WHERE title = ?', (tag_title,)
                        ).fetchone()
                    db.execute(
                        'INSERT OR IGNORE INTO post_tags (post_id, tag_id) VALUES (?, ?)',
                        (post_id, tag['id'])
                    )
                db.commit()
            except Exception as e:
                print('Ошибка сохранения:', e)
                flash('Не удалось сохранить пост', 'error')
                return redirect(url_for('blog.create'))

            return redirect(url_for('blog.index'))

    return render_template('blog/create.html')


def get_post(id, check_author=True):
    post = get_db().execute(
        'SELECT p.id, title, body, created, author_id, username'
        ' FROM post p JOIN user u ON p.author_id = u.id'
        ' WHERE p.id = ?',
        (id,)
    ).fetchone()

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post['author_id'] != g.user['id']:
        abort(403)

    return post


@bp.route('/<int:id>/update', methods=('GET', 'POST'))
@login_required
def update(id):
    post = get_post(id)

    if request.method == 'POST':
        title = request.form['title']
        body = request.form['body']
        error = None

        if not title:
            error = 'Title is required.'

        if error is not None:
            flash(error, 'error')
        else:
            db = get_db()
            db.execute(
                'UPDATE post SET title = ?, body = ? WHERE id = ?',
                (title, body, id)
            )
            db.commit()
            return redirect(url_for('blog.index'))

    return render_template('blog/update.html', post=post)


@bp.route('/<int:id>/delete', methods=('POST',))
@login_required
def delete(id):
    get_post(id)
    db = get_db()
    db.execute('DELETE FROM post WHERE id = ?', (id,))
    db.execute('DELETE FROM post_tags WHERE post_id = ?', (id,))
    db.execute('DELETE FROM likes WHERE post_id = ?', (id,))
    db.commit()
    return redirect(url_for('blog.index'))


@bp.route('/<int:id>/like')
def like(id):
    if g.user is None:
        return redirect(url_for('auth.login'))

    db = get_db()
    db.execute(
        'INSERT OR IGNORE INTO likes (post_id, user_id) VALUES (?, ?)',
        (id, g.user['id'])
    )
    db.commit()
    return redirect(request.referrer or url_for('blog.index'))


@bp.route('/user/<username>')
def profile(username):
    db = get_db()
    user = db.execute(
        'SELECT * FROM user WHERE username = ?', (username,)
    ).fetchone()
    if user is None:
        abort(404)

    posts = db.execute(
        'SELECT p.id, title, body, created, author_id, username'
        ' FROM post p JOIN user u ON p.author_id = u.id'
        ' WHERE p.author_id = ?'
        ' ORDER BY created DESC',
        (user['id'],)
    ).fetchall()

    return render_template('blog/profile.html', user=user, posts=posts)