"""
Redis-based Chat Memory System with Vector Search.

Features:
- Short-term memory (TTL-based auto-expiry)
- Session memory (last N messages per user)
- Semantic vector search using sentence-transformers embeddings
"""

import logging
import time
import uuid
from typing import Optional

import numpy as np
import redis
from sentence_transformers import SentenceTransformer

# =========================
# CONFIG
# =========================
REDIS_URL = "redis://default:PASSWORD@HOST:6379"
TTL = 300  # 5 minutes short-term memory
VECTOR_DIM = 384
TOP_K = 3
SCORE_THRESHOLD = 0.85  # cosine distance threshold (lower = more similar)

logger = logging.getLogger(__name__)

# =========================
# REDIS CONNECTION
# =========================


def get_redis_client(url: str = REDIS_URL) -> redis.Redis:
    """Create a Redis client with connection validation."""
    client = redis.from_url(url, decode_responses=False)
    try:
        client.ping()
    except redis.ConnectionError as e:
        logger.error("Failed to connect to Redis: %s", e)
        raise
    return client


# =========================
# EMBEDDING MODEL
# =========================


def load_model(model_name: str = "all-MiniLM-L6-v2") -> SentenceTransformer:
    """Load the sentence transformer model."""
    return SentenceTransformer(model_name)


def embed(model: SentenceTransformer, text: str) -> np.ndarray:
    """Generate embedding vector for the given text."""
    return model.encode(text).astype(np.float32)


# =========================
# CREATE INDEX (RUN ONCE)
# =========================


def create_index(client: redis.Redis) -> None:
    """Create the RediSearch vector index if it doesn't exist."""
    try:
        client.execute_command("FT.INFO", "chat_memory")
        logger.info("Index 'chat_memory' already exists")
    except redis.ResponseError:
        client.execute_command(
            "FT.CREATE",
            "chat_memory",
            "ON",
            "HASH",
            "PREFIX",
            "1",
            "vec:",
            "SCHEMA",
            "content",
            "TEXT",
            "user",
            "TAG",
            "embedding",
            "VECTOR",
            "HNSW",
            "6",
            "TYPE",
            "FLOAT32",
            "DIM",
            str(VECTOR_DIM),
            "DISTANCE_METRIC",
            "COSINE",
        )
        logger.info("Index 'chat_memory' created successfully")


# =========================
# SHORT-TERM MEMORY (TTL)
# =========================


def store_short_term(
    client: redis.Redis,
    model: SentenceTransformer,
    user_id: str,
    question: str,
    answer: str,
) -> None:
    """Store a Q&A pair in short-term vector memory with TTL expiry."""
    key = f"vec:{uuid.uuid4()}"
    content = f"Q: {question} | A: {answer}"
    vector = embed(model, content)

    client.hset(
        key,
        mapping={
            "content": content.encode("utf-8"),
            "embedding": vector.tobytes(),
            "user": user_id.encode("utf-8"),
            "time": str(time.time()).encode("utf-8"),
        },
    )
    client.expire(key, TTL)


# =========================
# SESSION MEMORY
# =========================


def store_session(
    client: redis.Redis, user_id: str, question: str, answer: str
) -> None:
    """Append a Q&A pair to the user's session list."""
    key = f"session:{user_id}"
    content = f"Q: {question} | A: {answer}"
    client.rpush(key, content.encode("utf-8"))


def get_session(client: redis.Redis, user_id: str, count: int = 5) -> list[str]:
    """Retrieve the last N messages from the user's session."""
    key = f"session:{user_id}"
    raw = client.lrange(key, -count, -1)
    return [item.decode("utf-8") if isinstance(item, bytes) else item for item in raw]


# =========================
# VECTOR SEARCH
# =========================


def search_memory(
    client: redis.Redis,
    model: SentenceTransformer,
    query: str,
    top_k: int = TOP_K,
) -> Optional[str]:
    """
    Search vector memory for semantically similar content.

    Returns the best matching content if score is below threshold, else None.
    """
    vector = embed(model, query)

    try:
        res = client.execute_command(
            "FT.SEARCH",
            "chat_memory",
            f"*=>[KNN {top_k} @embedding $vec AS score]",
            "PARAMS",
            "2",
            "vec",
            vector.tobytes(),
            "SORTBY",
            "score",
            "ASC",
            "RETURN",
            "2",
            "content",
            "score",
            "DIALECT",
            "2",
        )
    except redis.ResponseError as e:
        logger.warning("Vector search failed: %s", e)
        return None

    return parse_search_result(res)


def parse_search_result(res) -> Optional[str]:
    """
    Parse FT.SEARCH result and return the best match if it meets the threshold.

    RediSearch result format:
        [total_count, doc_id_1, [field1, val1, field2, val2, ...], ...]
    """
    if not res or res[0] == 0:
        return None

    try:
        total = res[0]
        if total == 0:
            return None

        # First result fields are at index 2
        fields = res[2]
        field_dict = {}
        for i in range(0, len(fields), 2):
            key = (
                fields[i].decode("utf-8") if isinstance(fields[i], bytes) else fields[i]
            )
            val = (
                fields[i + 1].decode("utf-8")
                if isinstance(fields[i + 1], bytes)
                else fields[i + 1]
            )
            field_dict[key] = val

        score = float(field_dict.get("score", "1.0"))
        content = field_dict.get("content")

        if score < SCORE_THRESHOLD and content:
            return content

    except (IndexError, ValueError, TypeError) as e:
        logger.warning("Failed to parse search result: %s", e)

    return None


# =========================
# LLM PLACEHOLDER
# =========================


def generate_answer(query: str, session_context: list[str]) -> str:
    """
    Generate an answer using the query and session context.

    Replace this with an actual LLM call (OpenAI, Groq, etc.).
    """
    return f"AI Answer to '{query}' (context: {len(session_context)} prior messages)"


# =========================
# MAIN CHAT FUNCTION
# =========================


def chat(
    client: redis.Redis,
    model: SentenceTransformer,
    user_id: str,
    query: str,
) -> str:
    """
    Main chat function with layered memory:
    1. Check vector memory for similar past Q&A
    2. Use session memory as context
    3. Generate new answer and store in both memory layers
    """
    logger.info("Processing query from user '%s': %s", user_id, query[:50])

    # 1. Vector Memory Search
    memory_hit = search_memory(client, model, query)
    if memory_hit:
        logger.info("Found relevant answer in vector memory")
        return memory_hit

    # 2. Session Memory for context
    session_context = get_session(client, user_id)

    # 3. Generate Answer
    answer = generate_answer(query, session_context)

    # 4. Store in memory layers
    store_short_term(client, model, user_id, query, answer)
    store_session(client, user_id, query, answer)

    logger.info("Generated new answer for user '%s'", user_id)
    return answer


# =========================
# ENTRY POINT
# =========================


def main():
    """Initialize and run a test conversation."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    # Initialize components
    logger.info("Loading embedding model...")
    model = load_model()

    logger.info("Connecting to Redis...")
    client = get_redis_client()

    logger.info("Ensuring index exists...")
    create_index(client)

    # Test conversation
    user = "user_1"

    print(chat(client, model, user, "What is Python?"))
    print(chat(client, model, user, "What is Python?"))


if __name__ == "__main__":
    main()
