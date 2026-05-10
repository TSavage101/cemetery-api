from marshmallow import Schema, fields, validate


class TagSchema(Schema):
    """Serialization schema for Tag objects."""

    id = fields.String(dump_only=True)
    name = fields.String(dump_only=True)


class TagWithCountSchema(Schema):
    """Tag with its associated post count — used in GET /api/tags."""

    id = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    post_count = fields.Integer(dump_only=True)


tag_schema = TagSchema()
tags_schema = TagSchema(many=True)
tags_with_count_schema = TagWithCountSchema(many=True)
