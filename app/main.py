import argparse
import os
import json
import sys
import subprocess

from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "Read",
            "description": "Read and return the contents of a file",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_path": {
                        "type": "string",
                        "description": "The path to the file to read"
                    }
                },
                "required": ["file_path"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "Write",
            "description": "Write content to a file",
            "parameters": {
            "type": "object",
            "required": ["file_path", "content"],
            "properties": {
                "file_path": {
                "type": "string",
                "description": "The path of the file to write to"
                },
                "content": {
                "type": "string",
                "description": "The content to write to the file"
                }
            }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "Bash",
            "description": "Execute a shell command",
            "parameters": {
            "type": "object",
            "required": ["command"],
            "properties": {
                "command": {
                "type": "string",
                "description": "The command to execute"
                }
            }
        }
    }
    }
]

def execute_tool(tool_call):
    tool_name = tool_call.function.name
    arguments = json.loads(tool_call.function.arguments)

    if tool_name == "Read":
        file_path = arguments["file_path"]
        with open(file_path, "r") as f:
            return f.read()
        
    if tool_name == "Write":
        file_path = arguments["file_path"]
        content = arguments["content"]
        with open(file_path, "w") as f:
            f.write(content)
        return f"Succesfully wrote to {file_path}"
    
    if tool_name == "Bash":
        command = arguments["command"]
        result = subprocess.run(
            command,
            shell=True,
            text=True,
            capture_output=True
        )
        output = result.stdout
        if result.stderr:
            output += result.stderr
        return output if output else "Command executed successfully"

    raise RuntimeError(f"Unknown tool: {tool_name}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    # 1. Inicializar historial con el mensaje del usuario
    messages = [{"role": "user", "content": args.p}]

    # 2. El loop
    while True:
        # 3. Llamar a la API con el historial completo
        chat = client.chat.completions.create(
            model="anthropic/claude-haiku-4-5",
            messages=messages,
            tools=TOOLS,
        )

        response_message = chat.choices[0].message

        # 4. Agregar la respuesta del modelo al historial
        messages.append(response_message)

        # 5. ¿El modelo terminó? (no hay tool calls)
        if not response_message.tool_calls:
            print(response_message.content)
            break

        # 6. Ejecutar cada tool call y agregar resultado al historial
        for tool_call in response_message.tool_calls:
            print(f"Executing tool: {tool_call.function.name}", file=sys.stderr)
            result = execute_tool(tool_call)

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": result
            })
        # El loop vuelve a empezar, mandando el historial actualizado

if __name__ == "__main__":
    main()
