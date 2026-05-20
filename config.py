import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# Environment variables
TOKEN = os.getenv("TOKEN")
LAVALINK_URI = os.getenv("LAVALINK_URI", "http://127.0.0.1:2333")
LAVALINK_PASSWORD = os.getenv("LAVALINK_PASSWORD", "youshallnotpass")