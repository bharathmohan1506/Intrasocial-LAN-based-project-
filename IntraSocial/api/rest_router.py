import os
import json
import threading
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from core.oop_models import User, Post, Comment, Message
from core.crypto import CryptoManager

app = FastAPI(title="IntraSocial LAN REST API", version="1.0.0")

DATA_FILE = "intrasocial_data.json"
_lock = threading.Lock()

def _load_db() -> dict:
    if not os.path.exists(DATA_FILE):
        default_data = {"users": {}, "posts": [], "messages": []}
        _save_db(default_data)
        return default_data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def _save_db(data: dict) -> None:
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

# --- Pydantic Schemas ---
class AuthPayload(BaseModel):
    username: str
    password: str
    bio: str = ""

class PostPayload(BaseModel):
    author: str
    content: str

class LikePayload(BaseModel):
    username: str

class CommentPayload(BaseModel):
    author: str
    content: str

class MessagePayload(BaseModel):
    sender: str
    recipient: str
    encrypted_content: str

# --- REST Endpoints ---
@app.get("/api/health")
def health_check():
    return {"status": "online", "service": "IntraSocial REST API"}

@app.post("/api/register")
def register_user(payload: AuthPayload):
    username = payload.username.strip()
    if not username or not payload.password:
        raise HTTPException(status_code=400, detail="Username and password are required.")
    with _lock:
        db = _load_db()
        if username.lower() in (u.lower() for u in db["users"].keys()):
            raise HTTPException(status_code=409, detail="Username already exists on this LAN.")
        role = "admin" if len(db["users"]) == 0 else "member"
        pwd_hash, salt = CryptoManager.hash_password(payload.password)
        new_user = User(username=username, password_hash=pwd_hash, salt=salt, role=role, bio=payload.bio)
        db["users"][username] = new_user.to_dict()
        _save_db(db)
        return {"message": "Account created.", "user": {"username": username, "role": role, "bio": payload.bio}}

@app.post("/api/login")
def login_user(payload: AuthPayload):
    with _lock:
        db = _load_db()
        matched_key = next((k for k in db["users"] if k.lower() == payload.username.strip().lower()), None)
        if not matched_key:
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        user_data = db["users"][matched_key]
        if not CryptoManager.verify_password(payload.password, user_data["password_hash"], user_data["salt"]):
            raise HTTPException(status_code=401, detail="Invalid username or password.")
        return {
            "message": "Login successful.",
            "user": {
                "username": user_data["username"],
                "role": user_data.get("role", "member"),
                "bio": user_data.get("bio", ""),
            },
        }

@app.get("/api/users")
def get_users():
    with _lock:
        db = _load_db()
        public_users = [
            {"username": u["username"], "role": u.get("role", "member"), "bio": u.get("bio", "")}
            for u in db["users"].values()
        ]
        return {"users": public_users}

@app.get("/api/posts")
def get_posts():
    with _lock:
        db = _load_db()
        return {"posts": db["posts"]}

@app.post("/api/posts")
def create_post(payload: PostPayload):
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Post content cannot be empty.")
    with _lock:
        db = _load_db()
        post = Post(author=payload.author, content=payload.content.strip())
        db["posts"].append(post.to_dict())
        _save_db(db)
        return {"message": "Post published.", "post": post.to_dict()}

@app.post("/api/posts/{post_id}/like")
def toggle_like(post_id: str, payload: LikePayload):
    with _lock:
        db = _load_db()
        for idx, p_data in enumerate(db["posts"]):
            if p_data["post_id"] == post_id:
                post = Post.from_dict(p_data)
                post.toggle_like(payload.username)
                db["posts"][idx] = post.to_dict()
                _save_db(db)
                return {"message": "Like updated.", "likes": post.likes}
        raise HTTPException(status_code=404, detail="Post not found.")

@app.post("/api/posts/{post_id}/comment")
def add_comment(post_id: str, payload: CommentPayload):
    if not payload.content.strip():
        raise HTTPException(status_code=400, detail="Comment cannot be empty.")
    with _lock:
        db = _load_db()
        for idx, p_data in enumerate(db["posts"]):
            if p_data["post_id"] == post_id:
                post = Post.from_dict(p_data)
                comment = Comment(author=payload.author, content=payload.content.strip())
                post.add_comment(comment)
                db["posts"][idx] = post.to_dict()
                _save_db(db)
                return {"message": "Comment added.", "comment": comment.to_dict()}
        raise HTTPException(status_code=404, detail="Post not found.")

@app.get("/api/messages/{username}")
def get_messages(username: str):
    with _lock:
        db = _load_db()
        user_msgs = [
            m for m in db["messages"]
            if m["sender"].lower() == username.lower() or m["recipient"].lower() == username.lower()
        ]
        return {"messages": user_msgs}

@app.post("/api/messages")
def send_message(payload: MessagePayload):
    if not payload.encrypted_content.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
    with _lock:
        db = _load_db()
        msg = Message(
            sender=payload.sender,
            recipient=payload.recipient,
            encrypted_content=payload.encrypted_content,
        )
        db["messages"].append(msg.to_dict())
        _save_db(db)
        return {"message": "Encrypted message sent.", "data": msg.to_dict()}