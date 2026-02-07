"""
LoCoMo Data Loader
"""
import json
import os

DATA_PATH = os.path.join(os.path.dirname(__file__), "../../../data/locomo10.json")


def load_locomo_data() -> list:
    """Load LoCoMo dataset from JSON file"""
    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_conversation_summary(conversation: dict) -> dict:
    """Extract summary stats from a conversation"""
    sessions = {}
    for key, value in conversation.items():
        if key.startswith('session_') and not key.endswith('_date_time') and not key.endswith('_observation') and not key.endswith('_summary'):
            session_num = key.replace('session_', '')
            if session_num.isdigit():
                sessions[int(session_num)] = value
    
    total_turns = sum(len(turns) for turns in sessions.values() if isinstance(turns, list))
    
    return {
        "session_count": len(sessions),
        "turn_count": total_turns
    }
