from autogen_agentchat.agents import AssistantAgent
from .prompts import load_prompt
def build_author(model_client):
    return AssistantAgent(name="Author", model_client=model_client, system_message=load_prompt("author"))
