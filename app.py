import os
from agent_framework import Agent
from agent_framework import WorkflowBuilder
from agent_framework import WorkflowContext
from agent_framework import executor
from agent_framework.devui import serve
from agent_framework.openai import OpenAIChatClient
from dotenv import load_dotenv
from typing_extensions import Never

load_dotenv("environment.env")

# This reads your .env configuration automatically 


# 1. Define a standard Python tool for your agent
def calculate_square(number: int) -> str:
    """Calculates the mathematical square of an integer."""
    result = number ** 2
    return f"The square of {number} is {result}."

# 2. Configure the LLM Backend client 
# (This reads your OPENAI_API_KEY environment variable automatically)
ai_client = OpenAIChatClient(env_file_path="environment.env")

# 3. Create your agent and attach the tool
math_agent = Agent(
    name="MathHelperAgent",
    instructions="You are a friendly math assistant. Use your tools when asked to square a number.",
    client=ai_client,
    tools=[calculate_square]
)


@executor(id="normalize_idea")
async def normalize_idea(idea: str, ctx: WorkflowContext[str]) -> None:
    """Normalize user input and pass it to the next executor."""
    cleaned = idea.strip().rstrip(".")
    await ctx.send_message(cleaned)


@executor(id="create_pitch")
async def create_pitch(idea: str, ctx: WorkflowContext[Never, str]) -> None:
    """Turn an idea into a tiny, structured pitch and emit workflow output."""
    title = idea.title()
    pitch = (
        f"Title: {title}\n"
        f"Audience: Busy professionals\n"
        f"Value: Saves time and reduces repetitive work\n"
        f"Next Step: Build a one-page demo for '{title}'."
    )
    await ctx.yield_output(pitch)


idea_to_pitch_workflow = (
    WorkflowBuilder(
        name="IdeaToPitchWorkflow",
        description="Convert a raw idea into a short startup pitch.",
        start_executor=normalize_idea,
        output_from=[create_pitch],
    )
    .add_edge(normalize_idea, create_pitch)
    .build()
)

# 4. Spin up the DevUI server
if __name__ == "__main__":
    print("Launching DevUI local server...")
    # This registers the agent in-memory and launches http://localhost:8080
    os.environ["DEVUI_AUTH_TOKEN"] = "my-secure-agent-token-123"
    serve(entities=[math_agent, idea_to_pitch_workflow], port=8080, auto_open=True)
