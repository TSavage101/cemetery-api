from marshmallow import Schema, fields


class LikeResponseSchema(Schema):
    """Response schema for like toggle endpoint."""

    liked = fields.Boolean(required=True)
    like_count = fields.Integer(required=True)


like_response_schema = LikeResponseSchema()
