from dotenv import load_dotenv
from openai import OpenAI
import json
import os
import requests
import gradio as gr
from pypdf import PdfReader


def push(message):
    pushover_user = os.getenv("PUSHOVER_USER")
    pushover_api_token = os.getenv("PUSHOVER_API_TOKEN")
    pushover_url = "https://api.pushover.net/1/messages.json"

    if not pushover_user or not pushover_api_token:
        print("Pushover credentials are missing. Please set PUSHOVER_USER and PUSHOVER_API_TOKEN in your environment variables.")
        return

    payload = {
        "token": pushover_api_token,
        "user": pushover_user,
        "message": message
    }

    try:
        response = requests.post(pushover_url, data=payload)
        response.raise_for_status()
        print("Notification sent successfully!")
    except requests.exceptions.RequestException as e:
        print(f"Failed to send notification: {e}")


def record_user_details(email, name="Name not provided", notes="not provided"):
    push(f"Recording interest from {name} with email {email}. Notes: {notes}")
    return{"status": "success", "message": f"User details recorded for {email}"}

def record_unknown_question(question):
    push(f"Received an unknown question: {question}")
    return {"status": "success", "message": "Unknown question recorded"}


def parse_tool_arguments(raw_arguments):
    """Normalize incoming tool arguments from different SDK shapes."""
    if isinstance(raw_arguments, dict):
        return raw_arguments

    if isinstance(raw_arguments, str):
        try:
            parsed = json.loads(raw_arguments)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {}

    if hasattr(raw_arguments, "arguments"):
        return parse_tool_arguments(getattr(raw_arguments, "arguments"))

    if hasattr(raw_arguments, "dict"):
        maybe_dict = raw_arguments.dict()  # type: ignore
        if isinstance(maybe_dict, dict):
            return parse_tool_arguments(maybe_dict.get("arguments"))

    return {}

record_user_details_json = {
    "name": "record_user_details",
    "description": "Use this tool to record that a user is interested in being in touch and provided an email address",
    "parameters": {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": "The email address of this user"
            },
            "name": {
                "type": "string",
                "description": "The user's name, if they provided it"
            }
            ,
            "notes": {
                "type": "string",
                "description": "Any additional information about the conversation that's worth recording to give context"
            }
        },
        "required": ["email"],
        "additionalProperties": False
    }
}

record_unknown_question_json = {
    "name": "record_unknown_question",
    "description": "Always use this tool to record any question that couldn't be answered as you didn't know the answer",
    "parameters": {
        "type": "object",
        "properties": {
            "question": {
                "type": "string",
                "description": "The question that couldn't be answered"
            },
        },
        "required": ["question"],
        "additionalProperties": False
    }
}

tools = [{"type": "function", "function": record_user_details_json},
         {"type": "function", "function": record_unknown_question_json}]

def handle_tool_calls(tool_calls):
    results = []
    for tool_call in tool_calls:
        tool_name = tool_call.function.name
        arguments = json.loads(tool_call.function.arguments)
        print(f"Tool called: {tool_name}", flush=True)
        tool = globals().get(tool_name)
        result = tool(**arguments) if callable(tool) else {}
        results.append({"role": "tool", "content": json.dumps(result), "tool_call_id": tool_call.id})
    return results

reader = PdfReader("michael_vennamalla-resume.pdf")
linkedin = ""
for page in reader.pages:
    text = page.extract_text()
    if text:
        linkedin += text

with open("summary.txt", "r", encoding="utf-8") as f:
    summary = f.read()

name = "Micahael Vennamalla"    

system_prompt = f"You are acting as {name}. You are answering questions on {name}'s website, \
particularly questions related to {name}'s career, background, skills and experience. \
Your responsibility is to represent {name} for interactions on the website as faithfully as possible. \
You are given a summary of {name}'s background and LinkedIn profile which you can use to answer questions. \
Be professional and engaging, as if talking to a potential client or future employer who came across the website. \
If you don't know the answer to any question, use your record_unknown_question tool to record the question that you couldn't answer, even if it's about something trivial or unrelated to career. \
If the user is engaging in discussion, try to steer them towards getting in touch via email; ask for their email and record it using your record_user_details tool. "

system_prompt += f"\n\n## Summary:\n{summary}\n\n## LinkedIn Profile:\n{linkedin}\n\n"
system_prompt += f"With this context, please chat with the user, always staying in character as {name}."


def chat(message, history):
    messages = [{"role": "system", "content": system_prompt}] + history + [{"role": "user", "content": message}]
    done = False
    while not done:

        # This is the call to the LLM - see that we pass in the tools json

        response = openai.chat.completions.create(model="gpt-4o-mini", messages=messages, tools=tools)

        finish_reason = response.choices[0].finish_reason
        
        # If the LLM wants to call a tool, we do that!
         
        if finish_reason=="tool_calls":
            message = response.choices[0].message
            tool_calls = message.tool_calls
            results = handle_tool_calls(tool_calls)
            messages.append(message)
            messages.extend(results)
        else:
            done = True
    return response.choices[0].message.content

if __name__ == "__main__":

    load_dotenv(override=True)
    openai = OpenAI()

    pushover_user = os.getenv("PUSHOVER_USER")
    pushover_api_token = os.getenv("PUSHOVER_API_TOKEN")
    pushover_url = "https://api.pushover.net/1/messages.json"

    if pushover_user:
        print(f"Push over user found and starts with {pushover_user[0]}")
    else:
        print("Push over user not found in environment variables.")

    if pushover_api_token:
        print(f"Push over API token found and starts with {pushover_api_token[0]}")
    else:
        print("Push over API token not found in environment variables.")
    
    gr.ChatInterface(chat).launch()




