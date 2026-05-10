from datetime import datetime

from cuid2 import cuid_wrapper

from app.extensions import db

cuid = cuid_wrapper()


class Post(db.Model):
    __tablename__ = "posts"

    id = db.Column(db.String, primary_key=True, default=cuid)
    content = db.Column(db.Text, nullable=False)
    image_url = db.Column(db.String, nullable=True)
    link_url = db.Column(db.String, nullable=True)
    anon_id = db.Column(db.String, nullable=False)
    parent_id = db.Column(
        db.String,
        db.ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    startup_name = db.Column(db.String, nullable=True)
    money_lost = db.Column(db.String, nullable=True)
    time_spent = db.Column(db.String, nullable=True)
    start_year = db.Column(db.Integer, nullable=True)
    end_year = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Self-referential: a post can have many replies
    replies = db.relationship(
        "Post",
        backref=db.backref("parent", remote_side="Post.id"),
        cascade="all, delete-orphan",
        lazy="dynamic",
        passive_deletes=True,
    )

    # Likes
    likes = db.relationship(
        "Like",
        backref="post",
        cascade="all, delete-orphan",
        lazy="dynamic",
        passive_deletes=True,
    )

    # Tags (many-to-many)
    tags = db.relationship(
        "Tag", secondary="post_tags", backref="posts", lazy="subquery"
    )

    def __repr__(self):
        return f"<Post {self.id}>"
