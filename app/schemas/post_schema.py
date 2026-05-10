from marshmallow import Schema, fields, validate, validates_schema, ValidationError

from app.schemas.tag_schema import TagSchema


class PostBaseSchema(Schema):
    """Base output schema for a Post — never includes anon_id."""

    id = fields.String(dump_only=True)
    content = fields.String(dump_only=True)
    image_url = fields.String(dump_only=True, allow_none=True)
    link_url = fields.String(dump_only=True, allow_none=True)
    startup_name = fields.String(dump_only=True, allow_none=True)
    money_lost = fields.String(dump_only=True, allow_none=True)
    time_spent = fields.String(dump_only=True, allow_none=True)
    start_year = fields.Integer(dump_only=True, allow_none=True)
    end_year = fields.Integer(dump_only=True, allow_none=True)
    tags = fields.List(fields.Nested(TagSchema), dump_only=True)
    like_count = fields.Integer(dump_only=True)
    reply_count = fields.Integer(dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class PostListSchema(PostBaseSchema):
    """Schema for listing top-level posts (no nested replies)."""

    pass


class PostDetailSchema(PostBaseSchema):
    """Schema for a single post with its recursive reply tree."""

    replies = fields.List(fields.Dict(), dump_only=True)


# ── Input Schemas ───────────────────────────────────────────


class PostCreateSchema(Schema):
    """Validation schema for creating a post or reply."""

    content = fields.String(
        required=True,
        validate=validate.Length(min=1, max=10000),
    )
    parent_id = fields.String(load_default=None)
    startup_name = fields.String(load_default=None, validate=validate.Length(max=200))
    money_lost = fields.String(load_default=None, validate=validate.Length(max=50))
    time_spent = fields.String(load_default=None, validate=validate.Length(max=50))
    start_year = fields.Integer(load_default=None)
    end_year = fields.Integer(load_default=None)
    link_url = fields.String(load_default=None, validate=validate.Length(max=2000))


class PostUpdateSchema(Schema):
    """Validation schema for editing a post."""

    content = fields.String(validate=validate.Length(min=1, max=10000))
    money_lost = fields.String(validate=validate.Length(max=50), allow_none=True)
    time_spent = fields.String(validate=validate.Length(max=50), allow_none=True)
    link_url = fields.String(validate=validate.Length(max=2000), allow_none=True)


# ── Singleton instances ─────────────────────────────────────

post_list_schema = PostListSchema(many=True)
post_detail_schema = PostDetailSchema()
post_create_schema = PostCreateSchema()
post_update_schema = PostUpdateSchema()
