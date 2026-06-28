import sys
import os
import asyncio

# Adjust path to project root and subdirectories to support execution as a root script
root_dir = os.path.dirname(os.path.abspath(__file__))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)
for folder in ['engine', 'shared', 'database', 'desktop', 'tests', 'scripts']:
    f_path = os.path.join(root_dir, folder)
    if f_path not in sys.path:
        sys.path.insert(0, f_path)

from engine.agent import JobAppAgent

if __name__ == "__main__":
    agent = JobAppAgent()
    asyncio.run(agent.run())
