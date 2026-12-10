import uuid
from datetime import datetime
from typing import List, Dict, Any

class User:
    def __init__(self, username: str, password_hash: str, salt: str, role: str = "member", bio: str = ""):
        self.username = username
        self.password_hash = password_hash
        self.salt = salt
        self.role = role
        self.bio = bio
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "salt": self.salt,
            "role": self.role,
            "bio": self.bio,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        user = cls(
            username=data["username"],
            password_hash=data["password_hash"],
            salt=data["salt"],
            role=data.get("role", "member"),
            bio=data.get("bio", ""),
        )
        user.created_at = data.get("created_at", user.created_at)
        return user


class Comment:
    def __init__(self, author: str, content: str, comment_id: str = None, timestamp: str = None):
        self.comment_id = comment_id or str(uuid.uuid4())[:8]
        self.author = author
        self.content = content
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "comment_id": self.comment_id,
            "author": self.author,
            "content": self.content,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Comment":
        return cls(
            author=data["author"],
            content=data["content"],
            comment_id=data.get("comment_id"),
            timestamp=data.get("timestamp"),
        )


class Post:
    def __init__(
        self,
        author: str,
        content: str,
        post_id: str = None,
        timestamp: str = None,
        likes: List[str] = None,
        comments: List[Comment] = None,
    ):
        self.post_id = post_id or str(uuid.uuid4())[:8]
        self.author = author
        self.content = content
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.likes = likes if likes is not None else []
        self.comments = comments if comments is not None else []

    def toggle_like(self, username: str) -> None:
        if username in self.likes:
            self.likes.remove(username)
        else:
            self.likes.append(username)

    def add_comment(self, comment: Comment) -> None:
        self.comments.append(comment)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "post_id": self.post_id,
            "author": self.author,
            "content": self.content,
            "timestamp": self.timestamp,
            "likes": self.likes,
            "comments": [c.to_dict() for c in self.comments],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Post":
        comments = [Comment.from_dict(c) for c in data.get("comments", [])]
        return cls(
            author=data["author"],
            content=data["content"],
            post_id=data.get("post_id"),
            timestamp=data.get("timestamp"),
            likes=data.get("likes", []),
            comments=comments,
        )


class Message:
    def __init__(
        self,
        sender: str,
        recipient: str,
        encrypted_content: str,
        msg_id: str = None,
        timestamp: str = None,
    ):
        self.msg_id = msg_id or str(uuid.uuid4())[:8]
        self.sender = sender
        self.recipient = recipient
        self.encrypted_content = encrypted_content
        self.timestamp = timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "msg_id": self.msg_id,
            "sender": self.sender,
            "recipient": self.recipient,
            "encrypted_content": self.encrypted_content,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        return cls(
            sender=data["sender"],
            recipient=data["recipient"],
            encrypted_content=data["encrypted_content"],
            msg_id=data.get("msg_id"),
            timestamp=data.get("timestamp"),
        )