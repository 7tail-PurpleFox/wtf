# WTF - What The F***

A command-line tool inspired by the BSD `wtf` utility, powered by **Google Gemini**.

`wtf` helps you understand unfamiliar words, technical terms, error messages, terminal commands, and code snippets through AI-generated explanations.

You can provide input directly through the command line, read from a text file, or pipe content through standard input (`stdin`).

## Features

- **AI-Powered Explanations** – Uses Google Gemini to explain words, commands, error messages, and code.
- **Multiple Input Methods** – Supports command-line arguments, text files, and standard input (stdin).
- **Multiple Languages** – Supports English, Traditional Chinese, Simplified Chinese, Japanese, Korean, and more.
- **Adjustable Explanation Levels** – Choose from quick summaries to detailed step-by-step explanations.
- **Configurable AI Models** – Select different Gemini models and thinking levels.
- **Output to File** – Save generated explanations to a file.
- **Word Limit** – Control the maximum length of generated explanations.

## Requirements

- Python >= 3.13
- Google Gemini API Key
- [uv](https://docs.astral.sh/uv/) (optional, recommended)

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/7tail-PurpleFox/wtf.git
cd wtf
```

### 2. Install Dependencies

**Using uv (Recommended)**

The script includes PEP 723 inline metadata, allowing `uv` to automatically manage Python dependencies.

```bash
uv run --script wtf.py --help
```

**Using pip**

Install the dependencies from `requirements.txt`:

```bash
pip install -r requirements.txt
```

### 3. Configure Gemini API Key

Set your Google Gemini API Key as an environment variable:

```bash
export GEMINI_API_KEY="your_gemini_api_key"
```

To make the environment variable persistent, add the command to your shell configuration file, such as `~/.bashrc` or `~/.zshrc`.

### 4. Install the Command

Move the script to a directory in your system's PATH:

```bash
sudo mv wtf.py /usr/local/bin/wtf
sudo chmod +x /usr/local/bin/wtf
```

If you use `uv`, it will automatically manage the script's dependencies when executed.

If you use `pip`, make sure the dependencies are installed in the Python environment used to execute the script.

## Usage

```bash
wtf [is] [options] [word]
```

### Basic Examples

**Explain a word or phrase:**

```bash
wtf apple
```

**Explain a terminal command:**

```bash
wtf is "ls -l"
```

**Explain an error message:**

```bash
wtf "Permission denied"
```

**Read input from a file:**

```bash
wtf -f notes.txt
```

**Read input through a pipe:**

```bash
cat notes.txt | wtf
```

**Save the explanation to a file:**

```bash
wtf is "ls -l" -o result.txt
```

## Options

| Option | Description | Default |
|---|---|---|
| `-h`, `--help` | Show help message | |
| `-f`, `--file PATH` | Read input from a UTF-8 text file | |
| `-o`, `--output OUTPUT` | Write the explanation to a file | Disabled |
| `-l`, `--language` | Set the explanation language | `en` |
| `-w`, `--word-limit` | Maximum number of whitespace-separated words (`0` = unlimited) | `0` |
| `-m`, `--model` | Select the Gemini model | `gemini-3.5-flash-lite` |
| `-t`, `--thinking-level` | Set the AI thinking level | `minimal` |
| `-e`, `--explain-level` | Set the explanation detail level (1–5) | `1` |
| `-s`, `--show-input` | Display input before generating the explanation | Disabled |
| `--silence` | Suppress standard output; errors are still written to stderr | Disabled |
| `-v`, `--verbose` | Enable verbose output for debugging | Disabled |

### Supported Languages

The `--language` option supports:

| Code | Language |
|---|---|
| `en` | English |
| `es` | Spanish |
| `fr` | French |
| `de` | German |
| `zh` | Simplified Chinese |
| `zh-TW` | Traditional Chinese |
| `ko` | Korean |
| `ja` | Japanese |
| `ru` | Russian |

### Available Models

The `--model` option supports:

- `gemini-4-hydrogen`
- `gemini-3.8-flash`
- `gemini-3.5-flash-lite`
- `gemini-3.1-flash-lite`

### Thinking Levels

The `--thinking-level` option controls how much reasoning the model performs.

| Level | Description |
|---|---|
| `minimal` | Minimal thinking |
| `low` | Low thinking effort |
| `medium` | Balanced thinking |
| `high` | High thinking effort |
| `xhigh` | Extra-high thinking effort |

Some models may not support all thinking levels.

### Explanation Levels

The `--explain-level` option controls the depth and style of explanations.

| Level | Description |
|---|---|
| `1` | Quick summary with the core meaning and key point |
| `2` | Beginner-friendly explanation with defined terms and simple examples |
| `3` | Thorough explanation covering context, mechanisms, examples, and limitations |
| `4` | Encyclopedic entry with relevant names, dates, history, and background |
| `5` | Line-by-line or step-by-step explanation of code, commands, or logs |

## Advanced Examples

**Explain a command in Traditional Chinese:**

```bash
wtf is "docker compose up -d" -l zh-TW
```

**Generate a detailed explanation:**

```bash
wtf "TCP three-way handshake" -e 3
```

**Explain an error message with a specific model:**

```bash
wtf "Connection refused" -m gemini-3.8-flash
```

**Limit the explanation to 200 words:**

```bash
wtf "What is Docker?" -w 200
```

**Display the original input before the explanation:**

```bash
cat error.log | wtf -s
```

**Generate a step-by-step explanation and save it:**

```bash
wtf -f script.sh -e 5 -l zh-TW -o explanation.txt
```

**Generate a explanation file without output:**

```bash
wtf -f script.sh -e 5  -o explanation.txt --silence
```

## Command output example
```bash
~ $ wtf is wtf
Wtf is an acronym for the vulgar phrase what the fuck, used in informal communication to express intense surprise, confusion, or disbelief. The single most important point is that it serves as an emotional intensifier for rhetorical questions about unexpected situations. A key caveat is that because the phrase contains profanity, it is widely considered unprofessional and should be avoided in polite or formal settings.
```

## License

This project is licensed under the [MIT License](LICENSE).

## Author

**7tail-PurpleFox**

GitHub: https://github.com/7tail-PurpleFox
