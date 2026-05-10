import logging

from flask import Blueprint, request, jsonify, abort
from marshmallow import ValidationError
from sqlalchemy import func, desc

from app.extensions import db
from app.models.post import Post
from app.models.like import Like
from app.models.tag import Tag, post_tags
from app.schemas.post_schema import (
    post_list_schema,
    post_detail_schema,
    post_create_schema,
    post_update_schema,
    PostBaseSchema,
)
from app.schemas.tag_schema import TagSchema
from app.services import gemini_service
from app.services import cloudinary_service
from app.services import roast_service
from app.utils.anon import get_anon_id, assert_ownership, AI_ANON_ID

logger = logging.getLogger(__name__)

posts_bp = Blueprint("posts", __name__, url_prefix="/api/posts")

# ── Helpers ─────────────────────────────────────────────────


def _serialize_post(post: Post, include_replies: bool = False, depth: int = 0, max_depth: int = 5) -> dict:
    """Serialize a Post into a dict, optionally including recursive replies."""
    tag_schema = TagSchema(many=True)

    data = {
        "id": post.id,
        "content": post.content,
        "image_url": post.image_url,
        "link_url": post.link_url,
        "startup_name": post.startup_name,
        "money_lost": post.money_lost,
        "time_spent": post.time_spent,
        "start_year": post.start_year,
        "end_year": post.end_year,
        "tags": tag_schema.dump(post.tags),
        "like_count": post.likes.count(),
        "reply_count": post.replies.count(),
        "is_ai": post.anon_id == AI_ANON_ID,
        "created_at": post.created_at.isoformat() if post.created_at else None,
        "updated_at": post.updated_at.isoformat() if post.updated_at else None,
    }

    if include_replies and depth < max_depth:
        replies = post.replies.order_by(Post.created_at.asc()).all()
        data["replies"] = [
            _serialize_post(r, include_replies=True, depth=depth + 1, max_depth=max_depth)
            for r in replies
        ]
    elif include_replies:
        data["replies"] = []

    return data


def _extract_form_or_json():
    """Extract input data from either multipart/form-data or application/json."""
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form.to_dict()
        # Convert year strings to ints if present
        for field in ("start_year", "end_year"):
            if field in data and data[field]:
                try:
                    data[field] = int(data[field])
                except (ValueError, TypeError):
                    data[field] = None
        return data
    else:
        return request.get_json(silent=True) or {}


# ── Routes ──────────────────────────────────────────────────


@posts_bp.route("", methods=["GET"])
def list_posts():
    """GET /api/posts — List all top-level stories with search, tag filter, sort, and pagination."""
    # ── Pagination params ───────────────────────────────────
    try:
        page = int(request.args.get("page", 1))
        per_page = int(request.args.get("per_page", 20))
    except (ValueError, TypeError):
        page, per_page = 1, 20

    page = max(1, page)
    per_page = max(1, min(per_page, 100))  # Cap at 100

    # ── Base query: top-level posts only ────────────────────
    query = Post.query.filter(Post.parent_id.is_(None))

    # ── Search filter ───────────────────────────────────────
    search = request.args.get("search", "").strip()
    if search:
        pattern = f"%{search}%"
        query = query.filter(
            db.or_(
                Post.content.ilike(pattern),
                Post.startup_name.ilike(pattern),
            )
        )

    # ── Tag filter (OR logic) ──────────────────────────────
    tags_param = request.args.get("tags", "").strip()
    if tags_param:
        tag_names = [t.strip() for t in tags_param.split(",") if t.strip()]
        if tag_names:
            query = query.filter(
                Post.tags.any(Tag.name.in_(tag_names))
            )

    # ── Sorting ─────────────────────────────────────────────
    sort = request.args.get("sort", "latest").strip().lower()
    if sort == "popular":
        # Sub-query for like count ordering
        like_count_sub = (
            db.session.query(
                Like.post_id,
                func.count(Like.id).label("lc"),
            )
            .group_by(Like.post_id)
            .subquery()
        )
        query = (
            query
            .outerjoin(like_count_sub, Post.id == like_count_sub.c.post_id)
            .order_by(desc(func.coalesce(like_count_sub.c.lc, 0)), desc(Post.created_at))
        )
    else:
        query = query.order_by(desc(Post.created_at))

    # ── Paginate ────────────────────────────────────────────
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    posts = pagination.items

    result = [_serialize_post(p) for p in posts]

    return jsonify(
        posts=result,
        page=pagination.page,
        per_page=pagination.per_page,
        total=pagination.total,
        pages=pagination.pages,
    ), 200


@posts_bp.route("/<string:post_id>", methods=["GET"])
def get_post(post_id):
    """GET /api/posts/<post_id> — Get a single post with full nested reply thread."""
    post = Post.query.get(post_id)
    if not post:
        abort(404, description="Post not found")

    result = _serialize_post(post, include_replies=True)
    return jsonify(result), 200


@posts_bp.route("", methods=["POST"])
def create_post():
    """POST /api/posts — Create a new post or reply."""
    anon_id = get_anon_id()

    data = _extract_form_or_json()

    # ── Validate ────────────────────────────────────────────
    try:
        validated = post_create_schema.load(data)
    except ValidationError as err:
        abort(400, description=str(err.messages))

    # ── If reply, verify parent exists ──────────────────────
    parent_id = validated.get("parent_id")
    if parent_id:
        parent = Post.query.get(parent_id)
        if not parent:
            abort(404, description="Parent post not found")

    # ── Image upload ────────────────────────────────────────
    image_url = None
    image_file = request.files.get("image")
    if image_file and image_file.filename:
        try:
            image_url = cloudinary_service.upload_image(image_file)
        except RuntimeError:
            abort(500, description="Image upload failed")

    # ── Create post ─────────────────────────────────────────
    post = Post(
        content=validated["content"],
        anon_id=anon_id,
        parent_id=parent_id,
        image_url=image_url,
        link_url=validated.get("link_url"),
        # Top-level metadata (ignored if reply, but stored either way — harmless)
        startup_name=validated.get("startup_name") if not parent_id else None,
        money_lost=validated.get("money_lost") if not parent_id else None,
        time_spent=validated.get("time_spent") if not parent_id else None,
        start_year=validated.get("start_year") if not parent_id else None,
        end_year=validated.get("end_year") if not parent_id else None,
    )

    db.session.add(post)
    db.session.commit()

    # ── AI Tagging (silent failure) ─────────────────────────
    try:
        tag_names = gemini_service.generate_tags(
            post.content, post.startup_name
        )
        if tag_names:
            gemini_service.upsert_and_link_tags(post, tag_names)
    except Exception as e:
        logger.error("Tag generation failed for post %s: %s", post.id, e)

    # ── AI Roast (top-level posts only, silent failure) ─────
    if not post.parent_id:
        try:
            roast_text = roast_service.generate_roast(
                post.content, post.startup_name
            )
            roast_comment = Post(
                content=roast_text,
                anon_id=AI_ANON_ID,
                parent_id=post.id,
            )
            db.session.add(roast_comment)
            db.session.commit()
        except Exception as e:
            logger.error("Roast generation failed for post %s: %s", post.id, e)

    # ── Refresh and return ──────────────────────────────────
    db.session.refresh(post)
    result = _serialize_post(post)
    return jsonify(result), 201


@posts_bp.route("/<string:post_id>", methods=["PATCH"])
def update_post(post_id):
    """PATCH /api/posts/<post_id> — Edit a post (ownership required)."""
    post = Post.query.get(post_id)
    if not post:
        abort(404, description="Post not found")

    assert_ownership(post.anon_id)

    data = _extract_form_or_json()

    # ── Validate ────────────────────────────────────────────
    try:
        validated = post_update_schema.load(data)
    except ValidationError as err:
        abort(400, description=str(err.messages))

    # ── Update fields ───────────────────────────────────────
    content_changed = False

    if "content" in validated:
        post.content = validated["content"]
        content_changed = True

    if "money_lost" in validated:
        post.money_lost = validated["money_lost"]

    if "time_spent" in validated:
        post.time_spent = validated["time_spent"]

    if "link_url" in validated:
        post.link_url = validated["link_url"]

    # ── Re-upload image if new file provided ────────────────
    image_file = request.files.get("image")
    if image_file and image_file.filename:
        try:
            post.image_url = cloudinary_service.upload_image(image_file)
        except RuntimeError:
            abort(500, description="Image upload failed")

    db.session.commit()

    # ── Re-run tagging if content changed ───────────────────
    if content_changed:
        try:
            tag_names = gemini_service.generate_tags(
                post.content, post.startup_name
            )
            gemini_service.upsert_and_link_tags(post, tag_names)
        except Exception as e:
            logger.error("Tag re-generation failed for post %s: %s", post.id, e)

    db.session.refresh(post)
    result = _serialize_post(post)
    return jsonify(result), 200


@posts_bp.route("/<string:post_id>", methods=["DELETE"])
def delete_post(post_id):
    """DELETE /api/posts/<post_id> — Delete a post and cascade to replies/likes."""
    post = Post.query.get(post_id)
    if not post:
        abort(404, description="Post not found")

    assert_ownership(post.anon_id)

    db.session.delete(post)
    db.session.commit()

    return "", 204
