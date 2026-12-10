import time
import threading
import uvicorn
import streamlit as st

from api.rest_router import app as fastapi_app
from core.oop_models import Post
from core.decorators import login_required
from core.generators import feed_batch_generator
from core.crypto import CryptoManager
from core.async_io import (
    get_lan_ip,
    fetch_dashboard_snapshot,
    fetch_messages_async,
    post_json_async,
    run_async,
)

# --- Page Configuration & Clean Mobile-Friendly Styling ---
st.set_page_config(
    page_title="IntraSocial | LAN Network",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .block-container {
        max-width: 720px;
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    .post-card {
        border: 1px solid #d0d7de;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 1rem;
        background-color: #ffffff;
        color: #1f2328;
    }
    .post-meta {
        font-size: 0.85rem;
        color: #57606a;
        margin-bottom: 0.5rem;
    }
    .comment-box {
        border-left: 3px solid #0969da;
        padding-left: 0.75rem;
        margin-top: 0.5rem;
        margin-bottom: 0.5rem;
        font-size: 0.9rem;
    }
    .lan-banner {
        background-color: #f6f8fa;
        border: 1px solid #d0d7de;
        border-radius: 6px;
        padding: 0.65rem 1rem;
        font-size: 0.88rem;
        margin-bottom: 1rem;
        color: #24292f;
    }
    @media (prefers-color-scheme: dark) {
        .post-card {
            background-color: #161b22;
            border-color: #30363d;
            color: #c9d1d9;
        }
        .post-meta {
            color: #8b949e;
        }
        .lan-banner {
            background-color: #161b22;
            border-color: #30363d;
            color: #c9d1d9;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Background FastAPI Server Startup ---
@st.cache_resource
def start_api_server():
    def _run():
        uvicorn.run(fastapi_app, host="127.0.0.1", port=8000, log_level="error")

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    time.sleep(0.8)
    return True


start_api_server()

# --- Session State Initialization ---
if "current_user" not in st.session_state:
    st.session_state["current_user"] = None
if "feed_batches_shown" not in st.session_state:
    st.session_state["feed_batches_shown"] = 1

lan_ip = get_lan_ip()
lan_url = f"http://{lan_ip}:8501"


# --- Authentication Screen ---
def render_auth_view():
    st.title("IntraSocial")
    st.caption("Local Area Network Internal Social Platform")

    st.markdown(
        f"""
        <div class="lan-banner">
            <strong>Hotspot / LAN Access URL:</strong> <code>{lan_url}</code><br>
            Share this address with members connected to your Wi-Fi or mobile hotspot.
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

    with tab_login:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            if submitted:
                res = run_async(post_json_async("/api/login", {"username": username, "password": password}))
                if res["status_code"] == 200:
                    st.session_state["current_user"] = res["data"]["user"]
                    st.rerun()
                else:
                    st.error(res["data"].get("detail", "Authentication failed."))

    with tab_register:
        with st.form("register_form"):
            new_user = st.text_input("Choose Username")
            new_pass = st.text_input("Choose Password", type="password")
            bio = st.text_input("Role or Short Bio (Optional)")
            reg_submitted = st.form_submit_button("Register on Network", use_container_width=True)
            if reg_submitted:
                res = run_async(
                    post_json_async(
                        "/api/register",
                        {"username": new_user, "password": new_pass, "bio": bio},
                    )
                )
                if res["status_code"] == 200:
                    st.success("Account created. You may now sign in.")
                else:
                    st.error(res["data"].get("detail", "Registration failed."))


# --- Protected Application Views ---
@login_required
def render_main_app():
    user = st.session_state["current_user"]

    # Header Bar
    col_title, col_logout = st.columns([4, 1])
    with col_title:
        st.subheader(f"IntraSocial  |  {user['username']}")
    with col_logout:
        if st.button("Sign Out", use_container_width=True):
            st.session_state["current_user"] = None
            st.session_state["feed_batches_shown"] = 1
            st.rerun()

    st.markdown(
        f"""
        <div class="lan-banner">
            <strong>Active LAN Address:</strong> <code>{lan_url}</code> &nbsp;|&nbsp;
            <strong>Role:</strong> {user['role'].capitalize()}
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Concurrent Async Fetch of Users and Posts
    users_data, posts_data = run_async(fetch_dashboard_snapshot())
    all_users = users_data.get("users", [])
    post_objects = [Post.from_dict(p) for p in posts_data.get("posts", [])]

    tab_feed, tab_messages, tab_members = st.tabs(
        ["Network Feed", "Encrypted Messages", f"LAN Members ({len(all_users)})"]
    )

    # --- TAB 1: NETWORK FEED ---
    with tab_feed:
        with st.form("new_post_form", clear_on_submit=True):
            post_text = st.text_area(
                "Broadcast an update to your local network",
                placeholder="Write a message, announcement, or note for connected members...",
                height=90,
            )
            col_post_btn, col_refresh_btn = st.columns([3, 1])
            with col_post_btn:
                publish = st.form_submit_button("Publish Post", use_container_width=True)
            with col_refresh_btn:
                refresh = st.form_submit_button("Refresh", use_container_width=True)

            if publish and post_text.strip():
                run_async(
                    post_json_async(
                        "/api/posts",
                        {"author": user["username"], "content": post_text.strip()},
                    )
                )
                st.rerun()
            elif refresh:
                st.rerun()

        st.divider()

        if not post_objects:
            st.info("No posts on this network yet. Publish the first update above.")
        else:
            # Generator-based paginated feed loading
            batch_gen = feed_batch_generator(post_objects, batch_size=5)
            visible_posts = []
            for _ in range(st.session_state["feed_batches_shown"]):
                try:
                    visible_posts.extend(next(batch_gen))
                except StopIteration:
                    break

            for post in visible_posts:
                st.markdown(
                    f"""
                    <div class="post-card">
                        <div class="post-meta">
                            <strong>{post.author}</strong> &bull; {post.timestamp} &bull; ID: {post.post_id}
                        </div>
                        <div>{post.content}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                liked_by_me = user["username"] in post.likes
                like_label = f"Liked ({len(post.likes)})" if liked_by_me else f"Like ({len(post.likes)})"

                c1, c2 = st.columns([1, 3])
                with c1:
                    if st.button(like_label, key=f"like_{post.post_id}", use_container_width=True):
                        run_async(
                            post_json_async(
                                f"/api/posts/{post.post_id}/like",
                                {"username": user["username"]},
                            )
                        )
                        st.rerun()

                with c2:
                    with st.expander(f"Comments ({len(post.comments)})"):
                        for comment in post.comments:
                            st.markdown(
                                f"""
                                <div class="comment-box">
                                    <strong>{comment.author}</strong> <span style="color:#57606a;font-size:0.8rem;">({comment.timestamp})</span><br>
                                    {comment.content}
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                        with st.form(f"comment_form_{post.post_id}", clear_on_submit=True):
                            c_input = st.text_input(
                                "Add a comment",
                                key=f"c_text_{post.post_id}",
                                label_visibility="collapsed",
                                placeholder="Write a comment...",
                            )
                            if st.form_submit_button("Post Comment"):
                                if c_input.strip():
                                    run_async(
                                        post_json_async(
                                            f"/api/posts/{post.post_id}/comment",
                                            {"author": user["username"], "content": c_input.strip()},
                                        )
                                    )
                                    st.rerun()

            if len(visible_posts) < len(post_objects):
                if st.button("Load Older Posts", use_container_width=True):
                    st.session_state["feed_batches_shown"] += 1
                    st.rerun()

    # --- TAB 2: END-TO-END ENCRYPTED DIRECT MESSAGES ---
    with tab_messages:
        st.caption("Messages are encrypted client-side using AES-256 (Fernet) before transmission over the LAN.")
        other_users = [u["username"] for u in all_users if u["username"] != user["username"]]

        if not other_users:
            st.info("No other members have registered on this LAN yet.")
        else:
            recipient = st.selectbox("Select Recipient", other_users)

            if st.button("Refresh Conversation", key="refresh_dm"):
                st.rerun()

            msg_data = run_async(fetch_messages_async(user["username"]))
            raw_messages = msg_data.get("messages", [])

            thread = [
                m for m in raw_messages
                if (m["sender"] == user["username"] and m["recipient"] == recipient)
                or (m["sender"] == recipient and m["recipient"] == user["username"])
            ]

            if not thread:
                st.info(f"No encrypted messages exchanged with {recipient} yet.")
            else:
                for m in thread:
                    decrypted_text = CryptoManager.decrypt_message(
                        m["sender"], m["recipient"], m["encrypted_content"]
                    )
                    align_label = "You" if m["sender"] == user["username"] else m["sender"]
                    st.markdown(
                        f"""
                        <div class="post-card">
                            <div class="post-meta"><strong>{align_label}</strong> &bull; {m['timestamp']} &bull; E2EE Verified</div>
                            <div>{decrypted_text}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            with st.form("dm_form", clear_on_submit=True):
                dm_text = st.text_input("Message", placeholder=f"Send an encrypted message to {recipient}...")
                if st.form_submit_button("Encrypt & Send", use_container_width=True):
                    if dm_text.strip():
                        ciphertext = CryptoManager.encrypt_message(
                            user["username"], recipient, dm_text.strip()
                        )
                        run_async(
                            post_json_async(
                                "/api/messages",
                                {
                                    "sender": user["username"],
                                    "recipient": recipient,
                                    "encrypted_content": ciphertext,
                                },
                            )
                        )
                        st.rerun()

    # --- TAB 3: LAN MEMBERS DIRECTORY ---
    with tab_members:
        for member in all_users:
            bio_display = member["bio"] if member["bio"] else "LAN Network Member"
            st.markdown(
                f"""
                <div class="post-card">
                    <strong>{member['username']}</strong> ({member['role'].capitalize()})<br>
                    <span class="post-meta">{bio_display}</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


# --- Entry Point Router ---
if st.session_state["current_user"] is None:
    render_auth_view()
else:
    render_main_app()