from flask import Blueprint, jsonify, abort

from app.extensions import db
from app.models.post import Post
from app.models.like import Like
from app.utils.anon import get_anon_id

likes_bp = Blueprint("likes", __name__, url_prefix="/api/posts")


@likes_bp.route("/<string:post_id>/like", methods=["POST"])
def toggle_like(post_id):
    """POST /api/posts/<post_id>/like — Toggle like on a post.

    If the user has already liked it, removes the like (unlike).
    If not, creates a new like.
    """
    anon_id = get_anon_id()

    # Verify post exists
    post = Post.query.get(post_id)
    if not post:
        abort(404, description="Post not found")

    # Check for existing like
    existing = Like.query.filter_by(post_id=post_id, anon_id=anon_id).first()

    if existing:
        # Unlike
        db.session.delete(existing)
        db.session.commit()
        liked = False
    else:
        # Like
        new_like = Like(post_id=post_id, anon_id=anon_id)
        db.session.add(new_like)
        db.session.commit()
        liked = True

    like_count = Like.query.filter_by(post_id=post_id).count()

    return jsonify(liked=liked, like_count=like_count), 200
