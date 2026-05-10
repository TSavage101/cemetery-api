from cuid2 import cuid_wrapper

from app.extensions import db

cuid = cuid_wrapper()

# ── Association table ───────────────────────────────────────
post_tags = db.Table(
    "post_tags",
    db.Column(
        "post_id",
        db.String,
        db.ForeignKey("posts.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    db.Column(
        "tag_id",
        db.String,
        db.ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Tag(db.Model):
    __tablename__ = "tags"

    id = db.Column(db.String, primary_key=True, default=cuid)
    name = db.Column(db.String, unique=True, nullable=False)

    def __repr__(self):
        return f"<Tag {self.name}>"
