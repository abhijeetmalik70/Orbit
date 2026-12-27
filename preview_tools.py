"""CLI for previewing model decisions without accessing the workspace database."""
import argparse
import json
from assistant import models
from llm.tool_selector import select_tool
from tools import build_registry


def main():
    parser = argparse.ArgumentParser(description='Preview a local model tool decision; no tools are executed.')
    parser.add_argument('message', help='Natural-language request')
    parser.add_argument('--model', default='qwen2.5:1.5b')
    parser.add_argument('--timeout', type=float, default=60)
    args = parser.parse_args()
    if args.model not in models():
        parser.error('Model is not an available local Ollama model.')
    if args.timeout <= 0:
        parser.error('Timeout must be positive.')
    result = select_tool(args.message, build_registry(), model=args.model, timeout=args.timeout)
    print(json.dumps(result.model_dump(), indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
