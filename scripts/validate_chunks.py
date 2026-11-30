import json
import re

def validate_schema(file_path):
    with open(file_path, 'r') as f:
        data = json.load(f)

    for i, chunk in enumerate(data['chunks']):
        # Rule 1: Validate SHA-256 ID length
        if len(chunk['chunk_id']) != 64:
            raise ValueError(f"Invalid chunk_id length at index {i}")

        # Rule 2: Non-empty text
        if not chunk['text'].strip():
            raise ValueError(f"Empty text chunk at index {i}")

        # Rule 3: Valid char offsets
        if chunk['char_start'] >= chunk['char_end']:
            raise ValueError(f"Invalid offsets at index {i}")

    print(f"Validation successful for {file_path}")

for filename in os.listdir('data/parsed_output'):
    if filename.endswith('.json'):
        validate_schema(os.path.join('data/parsed_output', filename))
