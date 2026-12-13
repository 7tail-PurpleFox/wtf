#!/bin/sh
'''':
if command -v uv >/dev/null 2>&1; then
    exec uv run --script "$0" "$@"
elif command -v python3 >/dev/null 2>&1; then
    exec python3 "$0" "$@"
else
    echo "Error: Neither 'uv' nor 'python3' was found in PATH." >&2
    exit 1
fi
'''
# /// script
# requires-python = ">=3.13"
# dependencies = [
#     "google-genai" ,
# ]
# ///
import argparse
import re
import sys
import time
from pathlib import Path

from google import genai
from google.genai import errors, types

MAX_503_RETRIES = 3


def read_input_file(value: str) -> str:
    return Path(value).expanduser().read_text(encoding="utf-8")


def write_output_file(value: str, text: str) -> bool:
    try:
        Path(value).expanduser().write_text(text, encoding="utf-8")
    except (OSError, UnicodeError) as e:
        print(f"Error writing output file '{value}': {e}", file=sys.stderr)
        return False
    return True


def enforce_word_limit(text: str, word_limit: int) -> str:
    if word_limit <= 0:
        return text

    words = list(re.finditer(r"\S+", text))
    if len(words) <= word_limit:
        return text
    return text[:words[word_limit - 1].end()].rstrip()


def continue_contents(prompt: str, previous_text: str) -> list[types.Content]:
    return [
        types.Content(role="user", parts=[types.Part.from_text(text=prompt)]),
        types.Content(role="model", parts=[types.Part.from_text(text=previous_text)]),
        types.Content(
            role="user",
            parts=[
                types.Part.from_text(
                    text=(
                        "The response was interrupted. Continue directly from its final character, "
                        "complete any unfinished sentence, and do not repeat or summarize text already "
                        "provided. Keep the same language, style, and level of detail."
                    )
                )
            ],
        ),
    ]


def remove_repeated_prefix(previous_text: str, next_text: str) -> str:
    max_overlap = min(len(previous_text), len(next_text), 2048)
    for overlap in range(max_overlap, 0, -1):
        overlap_text = next_text[:overlap]
        start = len(previous_text) - overlap
        has_word_boundaries = (
            (
                start == 0
                or not (
                    previous_text[start - 1].isalnum()
                    or previous_text[start - 1] == "_"
                )
            )
            and (
                overlap == len(next_text)
                or not (
                    next_text[overlap].isalnum()
                    or next_text[overlap] == "_"
                )
            )
        )
        if (
            overlap >= 12
            and len(overlap_text.split()) >= 2
            and previous_text.endswith(overlap_text)
            and has_word_boundaries
        ):
            return next_text[overlap:]
    return next_text


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    args = list(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "is":
        args.pop(0)

    parser = argparse.ArgumentParser(
        prog="wtf",
        usage="%(prog)s [is] [options] [word]",
        description=(
            "wtf is a command-line tool inspired by the BSD 'wtf' utility, "
            "which explains word meanings, error messages, and terminal commands using Google Gemini. "
            "It can read input from a file, standard input, or directly from the command line. "
            "for more information, visit https://github.com/7tail-PurpleFox/wtf"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
        epilog=(
            "example:\n"
            "\twtf is \"ls -l\" -o result.txt\n"
            "\twtf -f notes.txt\n"
            "\tcat notes.txt | wtf\n"
            "\twtf is wtf\n"
            "\twtf apple"
        ),
    )

    parser.add_argument(
        "word",
        nargs="?",
        type=str,
        help="the word or phrase to explain; omit to read from a pipe or use -f",
    )

    parser.add_argument(
        "-f",
        "--file",
        type=str,
        metavar="PATH",
        help="read input from a UTF-8 text file",
    )

    parser.add_argument(
        "-o",
        "--output",
        type=str,
        help="write the explanation to this file (disabled unless specified)",
    )
    
    parser.add_argument(
        "-l",
        "--language",
        type=str,
        choices=["en", "es", "fr", "de", "zh", "zh-TW", "ko", "ja", "ru"],
        default="en",
        help="language code for the explanation (default: %(default)s)",
    )
    
    parser.add_argument(
        "-w",
        "--word-limit",
        type=int,
        default=0,
        help=(
            "maximum whitespace-separated words (default: %(default)s)\n"
            "0 means no limit"
        ),
    )
    
    parser.add_argument(
        "-m",
        "--model",
        type=str,
        choices=["gemini-4-hydrogen", "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"],
        default="gemini-3.5-flash-lite",
        help="model to use for generating explanations (default: %(default)s)",
    )
    
    parser.add_argument(
        "-t",
        "--thinking-level",
        type=str,
        choices=["minimal", "low", "medium", "high", "xhigh"],
        default="minimal",
        help=(
            "thinking level for the AI model (default: %(default)s)\n"
            "some models may not support all levels. \n"
            "higher levels may result in more detailed explanations but could take longer to generate."
        ),
    )
    
    parser.add_argument(
        "-e",
        "--explain-level",
        type=int,
        choices=[1, 2, 3, 4, 5],
        default=1,
        help=(
            "explanation level for the AI model (default: %(default)s)\n"
            "1: quick summary with the core meaning and key point\n"
            "2: beginner explanation with defined terms and a simple example\n"
            "3: thorough explanation of context, how it works, examples, and limitations\n"
            "4: encyclopedic entry with relevant names, dates, history, and background\n"
            "5: line-by-line or step-by-step explanation of code, commands, or logs"
        ),
    )

    parser.add_argument(
        "-s",
        "--show-input",
        action="store_true",
        help="display the input text before generating the explanation, useful for piping input through stdin",
    )

    parser.add_argument(
        "--silence",
        action="store_true",
        help="suppress stdout output; errors are still written to stderr",
    )

    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="activate verbose output for debugging purposes",
    )
    
    parsed_args = parser.parse_args(args)
    if parsed_args.word is not None and parsed_args.file is not None:
        parser.error("provide a word/phrase or -f PATH, not both")
    if parsed_args.word_limit < 0:
        parser.error("word limit must be a non-negative integer")
    return parsed_args


def main() -> int:
    args = parse_args()

    if args.file is not None:
        try:
            input_text = read_input_file(args.file)
        except (OSError, UnicodeError) as e:
            print(f"Error reading input file '{args.file}': {e}", file=sys.stderr)
            return 1
    elif args.word is not None:
        input_text = args.word
    elif sys.stdin.isatty():
        print("Error: provide a word/phrase, use -f PATH, or pipe input through stdin.", file=sys.stderr)
        return 2
    else:
        try:
            input_text = sys.stdin.read()
        except (OSError, UnicodeError) as e:
            print(f"Error reading standard input: {e}", file=sys.stderr)
            return 1
        if not input_text.strip():
            print("Error: standard input is empty.", file=sys.stderr)
            return 1

    word_limit = args.word_limit if args.word_limit > 0 else "no limit"
    
    explanation_levels = {
        1: (
            "quick summary",
            (
                "Give the core meaning in one or two sentences. State the single most important point "
                "and include a caveat only if it is essential. Skip examples, history, and side details."
            )
        ),
        2: (
            "beginner-friendly explanation",
            (
                "Assume the reader is new to the subject. Define unfamiliar terms, explain the basic "
                "how and why in a clear order, and include one short example or analogy when helpful."
            )
        ),
        3: (
            "thorough, focused explanation",
            (
                "Start with an overview, then explain relevant context, parts or causes, how it works, "
                "effects, and useful examples. Define technical terms and note important distinctions "
                "or limitations without adding unrelated detail."
            )
        ),
        4: (
            "encyclopedic, Wikipedia-style entry",
            (
                "Write a concise lead followed by clearly labeled plain-text sections and paragraphs. "
                "Select facts that fit the subject: for organisms, give common and scientific names, "
                "taxonomy, first discovery or formal description, habitat, and notable traits; for people, "
                "give birth and death dates when known, background, and a concise life chronology; for "
                "events, explain when and where they occurred and their significance; for inventions or "
                "concepts, explain their origin, creator where known, development, and influence. Use "
                "specific dates only when relevant, distinguish discovery from formal description or "
                "invention from introduction, and clearly mark uncertain or disputed facts. Never invent "
                "names, dates, or biographical details."
            )
        ),
        5: (
            "line-by-line or step-by-step explanation",
            (
                "For code, commands, configuration, or logs, explain each meaningful line or step in "
                "its original order, then summarize the overall purpose and flow. Explain relevant syntax, "
                "inputs, outputs, and errors; preserve the distinction between what the input says and "
                "what can only be inferred. For prose or other input, explain it sentence by sentence. "
                "Do not claim to have executed code or commands."
            )
        ),
    }

    explain_level, level_instruction = explanation_levels[args.explain_level]
    word_limit_instruction = (
        f"Keep the explanation to at most {args.word_limit} whitespace-separated words."
        if args.word_limit > 0
        else "Do not impose a word limit."
    )
    prompt = (
        f"Explain the following: {input_text}\n"
        f"Write in {args.language}. {word_limit_instruction} "
        f"Use explanation level {args.explain_level} ({explain_level}). {level_instruction}"
    )

    output_parts: list[str] = []

    def emit(text: str = "", end: str = "\n", flush: bool = False) -> None:
        if args.output is not None:
            output_parts.append(text + end)
        if not args.silence:
            print(text, end=end, flush=flush)

    def save_output_file() -> bool:
        if args.output is None:
            return True
        return write_output_file(args.output, "".join(output_parts))

    if args.verbose:
        start_time = time.time()
        emit(f"[INFO]Language: {args.language}")
        emit(f"[INFO]Word limit: {word_limit}")
        emit(f"[INFO]Using model: {args.model}")
        emit(f"[INFO]Using thinking level: {args.thinking_level}")
        emit(f"[INFO]Using explanation level: {args.explain_level}")
        emit(f"[INFO]Prompt:\n{prompt}")
        emit("-" * 40)
    
    if args.show_input:
        emit(f"Input:\n{input_text}")
        emit("-" * 40)
    generated_text = ""
    printed_length = 0
    retries = 0
    stream_output = args.word_limit == 0
    try:
        client = genai.Client()
        config = types.GenerateContentConfig(
            system_instruction="Respond in plain text only. Never use Markdown formatting such as asterisks (**), bold, italics, bullet points, or headers.",
            thinking_config=types.ThinkingConfig(thinking_level=args.thinking_level)
        )

        while True:
            is_continuation = bool(generated_text)
            contents = (
                continue_contents(prompt, generated_text)
                if is_continuation
                else prompt
            )
            continuation_parts = []
            try:
                response = client.models.generate_content_stream(
                    model=args.model,
                    contents=contents,
                    config=config,
                )

                for chunk in response:
                    chunk_text = chunk.text or ""
                    if not chunk_text:
                        continue
                    if is_continuation:
                        continuation_parts.append(chunk_text)
                    else:
                        generated_text += chunk_text
                        if stream_output:
                            emit(chunk_text, end="", flush=True)
                            printed_length = len(generated_text)

                if is_continuation:
                    continuation_text = "".join(continuation_parts)
                    generated_text += remove_repeated_prefix(
                        generated_text, continuation_text
                    )
                    if stream_output:
                        pending_text = generated_text[printed_length:]
                        if pending_text:
                            emit(pending_text, end="", flush=True)
                            printed_length = len(generated_text)

                final_text = enforce_word_limit(generated_text, args.word_limit)
                if stream_output:
                    emit()
                else:
                    emit(final_text)
                if args.verbose:
                    end_time = time.time()
                    emit(f"[INFO]Execution time: {end_time - start_time:.2f} seconds")
                output_saved = save_output_file()
                return 0 if output_saved else 1
            except errors.APIError as e:
                if is_continuation:
                    continuation_text = "".join(continuation_parts)
                    generated_text += remove_repeated_prefix(
                        generated_text, continuation_text
                    )

                if e.code != 503 or retries >= MAX_503_RETRIES:
                    final_text = enforce_word_limit(generated_text, args.word_limit)
                    if stream_output:
                        pending_text = generated_text[printed_length:]
                        if pending_text:
                            emit(pending_text, end="", flush=True)
                        if generated_text:
                            emit()
                    elif final_text:
                        emit(final_text)
                    save_output_file()
                    print(f"Error: {e}", file=sys.stderr)
                    return 1

                retries += 1
                delay = 2 ** (retries - 1)
                if args.verbose:
                    if stream_output:
                        emit()
                    retry_message = (
                        f"[INFO]Gemini returned 503; retrying in {delay}s "
                        f"({retries}/{MAX_503_RETRIES})..."
                    )
                    if args.output is not None:
                        output_parts.append(retry_message + "\n")
                    if not args.silence:
                        print(retry_message, file=sys.stderr)
                time.sleep(delay)
    except errors.APIError as e:
        save_output_file()
        print(f"Error: {e}", file=sys.stderr)
        return 1


def run() -> int:
    try:
        return main()
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0


if __name__ == "__main__":
    sys.exit(run())

