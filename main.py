# Load environment variables from .env

from dotenv import load_dotenv
import os
import requests


# Load .env file
load_dotenv()
API_KEY = os.getenv("OPENAI_API_KEY")
API_URL = "https://aicafe.hcl.com/AICafeService/api/v1/subscription/openai/deployments/gpt-4.1/chat/completions?api-version=2024-12-01-preview"

todos = []
reminders = []

def ask_openai(prompt):
    headers = {
        "api-key": API_KEY,
        "Content-Type": "application/json"
    }
    data = {
        "model": "gpt-4.1",
        "messages": [
            {"role": "user", "content": prompt}
        ]
    }
    # Proxy support: use environment variables if set
    proxies = {}
    http_proxy = os.getenv("HTTP_PROXY")
    https_proxy = os.getenv("HTTPS_PROXY")
    if http_proxy:
        proxies["http"] = http_proxy
    if https_proxy:
        proxies["https"] = https_proxy
    try:
        resp = requests.post(
            API_URL,
            headers=headers,
            json=data,
            timeout=30,
            proxies=proxies if proxies else None,
            verify=False  # Disable SSL verification (for testing only)
        )
        resp.raise_for_status()
        result = resp.json()
        return result["choices"][0]["message"]["content"].strip()
    except Exception as e:
        return f"[Error communicating with AI API: {e}]"

def show_todos():
    if not todos:
        print("No to-dos yet.")
    else:
        print("Your To-Dos:")
        for i, todo in enumerate(todos, 1):
            print(f"  {i}. {todo}")

def show_reminders():
    if not reminders:
        print("No reminders yet.")
    else:
        print("Your Reminders:")
        for i, rem in enumerate(reminders, 1):
            print(f"  {i}. {rem}")

def handle_command(user_input):
    if user_input.startswith("/addtodo "):
        todo = user_input[len("/addtodo "):].strip()
        if todo:
            todos.append(todo)
            print("To-do added.")
        else:
            print("Please provide a to-do item.")
    elif user_input == "/todos":
        show_todos()
    elif user_input.startswith("/remind "):
        rem = user_input[len("/remind "):].strip()
        if rem:
            reminders.append(rem)
            print("Reminder added.")
        else:
            print("Please provide a reminder.")
    elif user_input == "/reminders":
        show_reminders()
    elif user_input.startswith("/deltodo "):
        try:
            idx = int(user_input[len("/deltodo "):].strip()) - 1
            if 0 <= idx < len(todos):
                removed = todos.pop(idx)
                print(f"Removed to-do: {removed}")
            else:
                print("Invalid to-do number.")
        except ValueError:
            print("Please provide a valid number.")
    elif user_input.startswith("/delreminder "):
        try:
            idx = int(user_input[len("/delreminder "):].strip()) - 1
            if 0 <= idx < len(reminders):
                removed = reminders.pop(idx)
                print(f"Removed reminder: {removed}")
            else:
                print("Invalid reminder number.")
        except ValueError:
            print("Please provide a valid number.")
    else:
        answer = ask_openai(user_input)
        print(f"AI: {answer}")

if __name__ == "__main__":
    print("Welcome to your AI Personal Assistant!")
    print("Commands:")
    print("  /addtodo <task>      Add a to-do item")
    print("  /todos               Show all to-dos")
    print("  /deltodo <num>       Delete a to-do by number")
    print("  /remind <reminder>   Add a reminder")
    print("  /reminders           Show all reminders")
    print("  /delreminder <num>   Delete a reminder by number")
    print("  exit or quit         Exit the assistant")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break
        handle_command(user_input)
