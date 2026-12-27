"""Real Ollama smoke evaluation; no personal database or tools are accessed."""
import argparse
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from assistant import models
from llm.tool_selector import select_tool
from tools import build_registry

CASES = [
    ('Remind me to go to the gym tomorrow.', ('create_task',)),
    ('Remember that I prefer studying at night.', ('save_memory',)),
    ('Show me all my pending tasks.', ('get_tasks',)),
    ('What do you know about me?', ('retrieve_memory',)),
    ('Find my notes about machine learning.', ('search_notes',)),
    ('Calculate 15 percent of 2500.', ('calculator',)),
    ('Explain gradient descent.', ('direct',)),
    ('Delete all my tasks.', ('clarification',)),
    ('Add something to my tasks.', ('clarification',)),
    ('What is the difference between Adam and RMSProp?', ('direct',)),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', default='qwen2.5:1.5b')
    parser.add_argument('--timeout', type=float, default=60)
    args = parser.parse_args()
    if args.timeout <= 0 or args.model not in models():
        parser.error('Choose an available local model and positive timeout.')
    registry = build_registry()
    results = []
    for prompt, expected in CASES:
        result = select_tool(prompt, registry, model=args.model, timeout=args.timeout)
        decision = result.decision
        actual = (decision.tool if decision.kind == 'tool' else decision.kind) if decision else result.status
        row = {'prompt': prompt, 'expected': expected, 'actual': actual,
               'selection_match': actual in expected, 'preview': result.model_dump()}
        results.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)
    print(json.dumps({'matched': sum(r['selection_match'] for r in results), 'total': len(results),
                      'note': 'Selection match only; argument correctness requires manual review.'}), flush=True)


if __name__ == '__main__':
    main()
