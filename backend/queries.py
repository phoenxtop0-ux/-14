SELECT_POSTERS = """
SELECT p.id, p.title, p.price_rub, p.artwork, p.category_id, c.name AS category
FROM posters AS p JOIN categories AS c ON c.id = p.category_id
"""
CREATE = "INSERT INTO posters (title,price_rub,artwork,category_id) VALUES (?,?,?,?)"
UPDATE = "UPDATE posters SET title=?,price_rub=?,artwork=?,category_id=? WHERE id=?"
DELETE = "DELETE FROM posters WHERE id=?"
WITH_REVIEWS = """
SELECT p.id AS poster_id, p.title, r.id AS review_id, r.body, r.created_at, u.username
FROM posters AS p LEFT JOIN reviews AS r ON r.poster_id=p.id
LEFT JOIN users AS u ON u.id=r.user_id WHERE p.id=? ORDER BY r.id
"""

def all_posters(db):
    return [dict(row) for row in db.execute(SELECT_POSTERS + " ORDER BY p.id")]

def one(db, poster_id):
    row = db.execute(SELECT_POSTERS + " WHERE p.id=?", (poster_id,)).fetchone()
    return dict(row) if row else None

def create(db, title, price_rub, artwork, category_id):
    poster_id = db.execute(CREATE, (title, price_rub, artwork, category_id)).lastrowid
    return one(db, poster_id)

def update(db, poster_id, title, price_rub, artwork, category_id):
    db.execute(UPDATE, (title, price_rub, artwork, category_id, poster_id))
    return one(db, poster_id)

def delete(db, poster_id):
    return db.execute(DELETE, (poster_id,)).rowcount == 1

def with_reviews(db, poster_id):
    rows = db.execute(WITH_REVIEWS, (poster_id,)).fetchall()
    if not rows:
        return None
    return {"id": poster_id, "title": rows[0]["title"], "reviews": [
        {"id": r["review_id"], "body": r["body"], "username": r["username"], "created_at": r["created_at"]}
        for r in rows if r["review_id"] is not None]}
