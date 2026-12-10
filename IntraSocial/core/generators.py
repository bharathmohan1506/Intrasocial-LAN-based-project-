from typing import List, Generator
from core.oop_models import Post

def feed_batch_generator(posts: List[Post], batch_size: int = 5) -> Generator[List[Post], None, None]:
    """
    Lazily yields batches of Post objects in reverse chronological order.
    Optimizes memory usage and UI rendering speed as the LAN feed grows.
    """
    ordered_posts = list(reversed(posts))
    for i in range(0, len(ordered_posts), batch_size):
        yield ordered_posts[i : i + batch_size]

def filter_user_posts_generator(posts: List[Post], username: str) -> Generator[Post, None, None]:
    """Lazily yields posts authored by a specific LAN member."""
    for post in reversed(posts):
        if post.author.lower() == username.lower():
            yield post