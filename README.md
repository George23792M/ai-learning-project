# AI Learning Project: Pushover + OpenAI Tools

## Project Overview

This project builds a simple Chatbot using OpenAI `gpt-4o-mini` with function calling, integrated with Pushover notifications.

It is designed for a personal website assistant persona (in this case, "Michael Vennamalla") and has two callable tools:
- `record_user_details(email, name, notes)`: logs interested visitor contact details and notifies via Pushover.
- `record_unknown_question(question)`: logs unanswered user questions and notifies via Pushover.

The code also loads resume text via `pypdf` and a summary text file to enrich the system prompt.

## Key files

- `push-overnotifications.py`: main app logic.
- `summary.txt`: background summary used to build context.
- `michael_vennamalla-resume.pdf`: parsed for LinkedIn-like profile text.

## Dependencies

- Python 3.9+
- `python-dotenv`
- `openai`
- `gradio`
- `pypdf`
- `requests`

## Setup

1. Create a virtual env and install dependencies:

```bash
python -m venv .venv
.venv/Scripts/activate    # on Windows
pip install -r requirements.txt
```

2. Create `.env` with keys:

```
PUSHOVER_USER=<your_pushover_user>
PUSHOVER_API_TOKEN=<your_pushover_token>
OPENAI_API_KEY=<your_openai_key>
```

## Run

```bash
python push-overnotifications.py
```

Then navigate to Gradio URL and chat.

## Behavior

- `chat()` sends user message + history + system prompt to OpenAI.
- If model returns a tool call, `handle_tool_calls()` executes it and appends tool result to conversation.
- `parse_tool_arguments()` handles SDK-variant shapes in `tool_call` argument data.

## Known issue fixed

- Original crash when `tool_call` did not have `.arguments` attribute.
- Updated code to support handles: `.arguments`, `.function_call.arguments`, and `tool_call.dict().get('arguments')`.

## Notes

- Pushover keys are optional; without them the notification prints status message but does not fail.
- `record_user_details` and `record_unknown_question` currently just push notifications and return status JSON.
- For persistence, replace with DB/save logic.
