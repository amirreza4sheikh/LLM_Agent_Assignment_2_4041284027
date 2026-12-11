from autogen_agentchat.agents import AssistantAgent
from .prompts import load_prompt
def build_editor(model_client):
    return AssistantAgent(name="Editor", model_client=model_client, system_message=load_prompt("editor"))
