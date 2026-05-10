from flask import Blueprint, jsonify
from sqlalchemy import func, desc

from app.extensions import db
from app.models.tag import Tag, post_tags

tags_bp = Blueprint("tags", __name__, url_prefix="/api/tags")


@tags_bp.route("", methods=["GET"])
def list_tags():
    """GET /api/tags — List all tags with post counts, ordered by count desc."""
    results = (
        db.session.query(
            Tag.id,
            Tag.name,
            func.count(post_tags.c.post_id).label("post_count"),
        )
        .outerjoin(post_tags, Tag.id == post_tags.c.tag_id)
        .group_by(Tag.id, Tag.name)
        .order_by(desc("post_count"))
        .all()
    )

    tags = [
        {"id": r.id, "name": r.name, "post_count": r.post_count}
        for r in results
    ]

    return jsonify(tags), 200
