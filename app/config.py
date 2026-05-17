from dotenv import load_dotenv
import os
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
REDIS_URL = os.getenv("REDIS_URL")
QDRANT_URL = os.getenv("QDRANT_URL")
OPENSEARCH_URL = os.getenv("OPENSEARCH_URL")
