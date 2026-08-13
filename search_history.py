import json
import os

transcript_path = r"C:\Users\ssank\.gemini\antigravity-ide\brain\523d14cf-2e8d-43a2-96ad-e4a973b1bf9d\.system_generated\logs\transcript.jsonl"

if not os.path.exists(transcript_path):
    print("Transcript file does not exist!")
    exit(1)

with open(transcript_path, 'r', encoding='utf-8') as f:
    for line in f:
        try:
            data = json.loads(line)
            if data.get('type') == 'USER_INPUT':
                content = data.get('content', '')
                # Print the step index and the first 500 chars of the content
                print(f"=== STEP {data.get('step_index')} ===")
                print(content[:600])
                print("-" * 40)
        except Exception as e:
            pass
