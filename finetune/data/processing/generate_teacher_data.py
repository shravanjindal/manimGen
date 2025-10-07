import os
import json
import time
import datetime
import argparse
import google.generativeai as genai
from dotenv import load_dotenv

# --- Configuration ---
MODEL_NAME                = "gemini-1.5-flash-latest"
API_CALL_DELAY_SECONDS    = 2
MAX_API_KEYS              = 5

# --- Helper Functions ---
def load_api_keys():
    """Loads up to MAX_API_KEYS from .env (GEMINI_API_KEY_1…_n), or falls back to GEMINI_API_KEY."""
    load_dotenv()
    keys = []
    for i in range(1, MAX_API_KEYS + 1):
        key = os.getenv(f"GEMINI_API_KEY_{i}")
        if key:
            keys.append(key)
    if not keys:
        single = os.getenv("GEMINI_API_KEY")
        if single:
            keys.append(single)
            print("Loaded 1 API key (GEMINI_API_KEY).")
        else:
            print("Error: No GEMINI_API_KEY_n or GEMINI_API_KEY found. Please configure your .env.")
            return None
    else:
        print(f"Loaded {len(keys)} API key(s) (GEMINI_API_KEY_1…_{len(keys)}).")
    return keys

class ApiKeyManager:
    """Simple round-robin over a list of keys."""
    def __init__(self, keys):
        if not keys or not all(isinstance(k, str) for k in keys):
            raise ValueError("API keys list must be non-empty strings")
        self.keys = keys
        self.idx  = 0

    def get_next(self):
        k = self.keys[self.idx]
        self.idx = (self.idx + 1) % len(self.keys)
        return k

def call_gemini_api(api_key, prompt_text):
    """
    Calls Gemini and returns a dict with:
      - raw_response (string repr)
      - parsed_json (dict or None)
      - error (string or None)
    """
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(
        MODEL_NAME,
        generation_config={"response_mime_type": "application/json"}
    )

    try:
        resp = model.generate_content(prompt_text)
        # capture raw text parts
        raw = resp.text or "".join(getattr(p, "text", "") for p in resp.parts or [])
    except Exception as e:
        return {
            "raw_response": repr(e),
            "parsed_json": None,
            "error": f"API call failed: {e}"
        }

    # Attempt JSON parse
    try:
        parsed = json.loads(raw)
        return {"raw_response": raw, "parsed_json": parsed, "error": None}
    except json.JSONDecodeError as je:
        # try a simple heuristic extraction
        first, last = raw.find('{'), raw.rfind('}')
        if first != -1 and last != -1 and last > first:
            try:
                parsed = json.loads(raw[first:last+1])
                return {"raw_response": raw, "parsed_json": parsed, "error": f"Had to heuristic-extract JSON ({je})"}
            except Exception as e2:
                return {"raw_response": raw, "parsed_json": None, "error": f"Heuristic parse failed: {e2}"}
        else:
            return {"raw_response": raw, "parsed_json": None, "error": f"JSON decode failed: {je}"}

# --- Main Pipeline ---
def generate_all_teacher_data(prompts_file, output_file):
    keys = load_api_keys()
    if not keys:
        return

    key_mgr = ApiKeyManager(keys)

    # load prompts
    try:
        with open(prompts_file, 'r', encoding='utf-8') as f:
            prompts = [json.loads(line) for line in f]
    except Exception as e:
        print(f"Error reading prompts file '{prompts_file}': {e}")
        return

    if not prompts:
        print(f"No prompts found in '{prompts_file}'.")
        return

    print(f"Loaded {len(prompts)} prompts. Beginning…")

    # append to output file
    with open(output_file, 'a', encoding='utf-8') as outf:
        for idx, sample in enumerate(prompts, start=1):
            prompt_text = sample.get("prompt_for_teacher_model")
            question    = sample.get("bespoke_manim_question")
            ts          = datetime.datetime.utcnow().isoformat() + "Z"

            if not prompt_text or not question:
                # write a minimal error record
                record = {
                    "timestamp": ts,
                    "original_question": question,
                    "prompt_for_teacher_model": prompt_text,
                    "raw_response": None,
                    "parsed": False,
                    "parsed_data": None,
                    "error": "Missing prompt_for_teacher_model or bespoke_manim_question"
                }
                outf.write(json.dumps(record) + "\n")
                print(f"[{idx}/{len(prompts)}] Skipped empty sample.")
                continue

            print(f"\n[{idx}/{len(prompts)}] Generating for Q-ID {sample.get('id', 'N/A')}…")
            api_key = key_mgr.get_next()
            result  = call_gemini_api(api_key, prompt_text)
            parsed  = result["parsed_json"] is not None

            # build output record
            record = {
                "timestamp":               ts,
                "original_question":       question,
                "prompt_for_teacher_model": prompt_text,
                "raw_response":            result["raw_response"],
                "parsed":                  parsed,
                "parsed_data":             result["parsed_json"],
                "error":                   result["error"]
            }

            # if parsed, you can pull out reasoning_trace/manim_code in separate downstream processing
            # or leave parsed_data intact
            outf.write(json.dumps(record) + "\n")
            outf.flush()

            if parsed:
                print("  ✔ Parsed successfully.")
            else:
                print(f"  ✘ Parsing failed: {result['error']}")

            # delay between calls (but not after last)
            if idx < len(prompts):
                print(f"  Sleeping {API_CALL_DELAY_SECONDS}s…")
                time.sleep(API_CALL_DELAY_SECONDS)

    print(f"\nAll done. Output appended to '{output_file}'")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate teacher data using Gemini API.")
    parser.add_argument(
        '--prompts-file',
        type=str,
        default='teacher_model_prompts.jsonl',
        help='Path to the JSONL file containing the prompts.'
    )
    parser.add_argument(
        '--output-file',
        type=str,
        default='teacher_generated_data.jsonl',
        help='Path to the JSONL file to append the generated data.'
    )
    args = parser.parse_args()

    generate_all_teacher_data(args.prompts_file, args.output_file)
